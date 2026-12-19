"""Automatic 4-month retention, expiration, cleanup & teacher notification worker for Tanx StudyHub.

Guarantees:
- Pure UTC calendar-month math (month-end & leap-year safe, zero extra deps).
- Never relies solely on MongoDB TTL (deletes Supabase Storage objects FIRST,
  retains MongoDB metadata on failure so failed deletions are safely retried).
- Strictly scoped to `study_materials` documents and `sem-*` storage paths only.
- Idempotent & lock-guarded against duplicate overlapping runs.
- Reuses SkillRock's existing `Notification` model for approaching-expiry alerts.
"""
import calendar
import logging
import os
import threading
from datetime import datetime, timedelta, timezone

from flask import current_app

from models.mongo import Notification, get_db
from models.study_hub import StudyMaterial, format_file_size
from services.supabase_storage import delete_file

logger = logging.getLogger(__name__)

_CLEANUP_LOCK = threading.Lock()
_SCHEDULER_STARTED = False
_STUDYHUB_PATH_PREFIX = "sem-"


def get_retention_months():
    try:
        return max(1, int(current_app.config.get("STUDYHUB_RETENTION_MONTHS") or 4))
    except RuntimeError:
        return max(1, int(os.getenv("STUDYHUB_RETENTION_MONTHS", "4") or 4))


def add_calendar_months(dt_utc, months=4):
    """Adds exact calendar months in UTC, clamping day on shorter/leap months.

    Examples:
        2026-12-19 + 4 months -> 2027-04-19
        2025-10-31 + 4 months -> 2026-02-28
        2023-10-31 + 4 months -> 2024-02-29
    """
    if dt_utc.tzinfo is None:
        dt_utc = dt_utc.replace(tzinfo=timezone.utc)
    else:
        dt_utc = dt_utc.astimezone(timezone.utc)

    total_month = (dt_utc.month - 1) + int(months)
    year = dt_utc.year + (total_month // 12)
    month = (total_month % 12) + 1
    max_day = calendar.monthrange(year, month)[1]
    day = min(dt_utc.day, max_day)
    return dt_utc.replace(year=year, month=month, day=day)


def compute_expiration_date(upload_dt=None, months=None):
    base = upload_dt or datetime.now(timezone.utc)
    m = get_retention_months() if months is None else max(1, int(months))
    return add_calendar_months(base, m)


def _is_studyhub_storage_path(path):
    """Hard safety fence: cleanup may ONLY delete dedicated StudyHub storage paths."""
    p = str(path or "").lstrip("/")
    return bool(p) and p.startswith(_STUDYHUB_PATH_PREFIX) and ".." not in p


def _collect_material_paths(mat):
    fobj = mat.file or {}
    paths = []
    for key in ("storage_path", "optimized_storage_path"):
        p = str(fobj.get(key) or "").strip()
        if p and _is_studyhub_storage_path(p) and p not in paths:
            paths.append(p)
    return paths


def _collect_material_bytes(mat):
    fobj = mat.file or {}
    return int(fobj.get("file_size") or 0) + int(fobj.get("optimized_file_size") or 0)


def _is_missing_file_error(err_msg):
    s = str(err_msg or "").lower()
    return ("404" in s) or ("not found" in s) or ("does not exist" in s)


def notify_expiring_materials(days_ahead=7, now=None):
    """Notifies teachers once when their uploaded material expires within `days_ahead` days."""
    db = get_db()
    ref_now = now or datetime.now(timezone.utc)
    horizon = ref_now + timedelta(days=int(days_ahead))
    docs = list(db.study_materials.find({
        "expires_at": {"$gt": ref_now, "$lte": horizon},
        "expiry_notified_at": None,
    }).limit(200))

    notified = 0
    for d in docs:
        mat = StudyMaterial(d)
        if not mat.uploaded_by:
            continue
        days_left = max(1, (mat.expires_at_utc - ref_now).days)
        try:
            Notification({
                "recipient_id": mat.uploaded_by,
                "sender_id": "",
                "type": "system",
                "title": "Study Material Expiring Soon",
                "message": (
                    f"'{mat.title}' ({mat.subject_code or mat.subject_name}) will automatically "
                    f"expire and be deleted on {mat.expires_at_label} (~{days_left} day(s) left)."
                ),
                "link": "/studyhub/teacher",
            }).save()
            db.study_materials.update_one(
                {"_id": mat._id},
                {"$set": {"expiry_notified_at": ref_now}},
            )
            notified += 1
        except Exception as exc:
            logger.warning("Failed to send expiry notification for %s: %s", mat.id, exc)
    return notified


def run_expired_materials_cleanup(now=None, dry_run=False):
    """Idempotent cleanup job: deletes expired original + optimized files from Supabase FIRST,
    then logs the deletion and removes the MongoDB record. Retains metadata on failure for retry.
    """
    if not _CLEANUP_LOCK.acquire(blocking=False):
        return {"skipped": True, "reason": "cleanup_already_running", "deleted": 0, "failed": 0, "recovered_bytes": 0}

    try:
        db = get_db()
        ref_now = now or datetime.now(timezone.utc)
        expired_docs = list(db.study_materials.find({"expires_at": {"$lte": ref_now}}).limit(500))

        deleted = 0
        failed = 0
        recovered_bytes = 0
        errors = []

        for d in expired_docs:
            mat = StudyMaterial(d)
            paths = _collect_material_paths(mat)
            if dry_run:
                deleted += 1
                recovered_bytes += _collect_material_bytes(mat)
                continue

            # Delete every associated version (original + optimized) from its original storage provider
            failed_paths = []
            last_err = ""
            for sp in paths:
                ok, err = delete_file(sp)
                if not ok and not _is_missing_file_error(err):
                    failed_paths.append(sp)
                    last_err = err or "Unknown storage deletion error"

            if failed_paths:
                # Retain MongoDB metadata for safe retry & Admin review
                failed += 1
                errors.append({"material_id": mat.id, "title": mat.title, "error": last_err})
                db.study_materials.update_one(
                    {"_id": mat._id},
                    {
                        "$inc": {"cleanup_attempts": 1},
                        "$set": {
                            "cleanup_last_error": last_err,
                            "cleanup_last_attempt_at": ref_now,
                        },
                    },
                )
                logger.error("StudyHub cleanup failed for %s (%s): %s", mat.id, mat.title, last_err)
                continue

            # Storage cleanup succeeded (or files already missing) -> audit log + delete DB record
            bytes_freed = _collect_material_bytes(mat)
            db.studyhub_retention_logs.insert_one({
                "material_id": mat.id,
                "title": mat.title,
                "subject_code": mat.subject_code,
                "uploaded_by": mat.uploaded_by,
                "deleted_paths": paths,
                "recovered_bytes": bytes_freed,
                "expired_at": mat.expires_at_utc,
                "deleted_at": ref_now,
            })
            db.study_materials.delete_one({"_id": mat._id})
            deleted += 1
            recovered_bytes += bytes_freed
            logger.info("StudyHub expired material deleted: %s (%s), freed %s bytes", mat.id, mat.title, bytes_freed)

        if deleted > 0:
            try:
                from services.smart_storage import return_borrowed_capacity_if_safe
                return_borrowed_capacity_if_safe()
            except Exception as exc:
                logger.warning("Borrowed capacity return warning: %s", exc)

        notified = 0 if dry_run else notify_expiring_materials(days_ahead=7, now=ref_now)
        return {
            "skipped": False,
            "checked": len(expired_docs),
            "deleted": deleted,
            "failed": failed,
            "recovered_bytes": recovered_bytes,
            "recovered_label": format_file_size(recovered_bytes),
            "notified_teachers": notified,
            "errors": errors,
        }
    finally:
        _CLEANUP_LOCK.release()


def get_retention_dashboard_stats(now=None):
    """Returns summary metrics & lists for the Admin Expiring Materials panel."""
    db = get_db()
    ref_now = now or datetime.now(timezone.utc)
    in_7 = ref_now + timedelta(days=7)
    in_30 = ref_now + timedelta(days=30)

    expiring_7_docs = list(db.study_materials.find(
        {"expires_at": {"$gt": ref_now, "$lte": in_7}}
    ).sort("expires_at", 1).limit(50))
    expiring_30_docs = list(db.study_materials.find(
        {"expires_at": {"$gt": ref_now, "$lte": in_30}}
    ).sort("expires_at", 1).limit(50))
    expired_docs = list(db.study_materials.find(
        {"expires_at": {"$lte": ref_now}}
    ).sort("expires_at", 1).limit(50))
    failed_docs = list(db.study_materials.find(
        {"cleanup_last_error": {"$exists": True, "$ne": ""}}
    ).sort("cleanup_last_attempt_at", -1).limit(50))

    total_deleted = db.studyhub_retention_logs.count_documents({})
    total_recovered = 0
    for lg in db.studyhub_retention_logs.find({}, {"recovered_bytes": 1}):
        total_recovered += int(lg.get("recovered_bytes") or 0)

    return {
        "retention_months": get_retention_months(),
        "expiring_7": [StudyMaterial(d) for d in expiring_7_docs],
        "expiring_30": [StudyMaterial(d) for d in expiring_30_docs],
        "expired_awaiting": [StudyMaterial(d) for d in expired_docs],
        "failed_deletions": [StudyMaterial(d) for d in failed_docs],
        "expiring_7_count": db.study_materials.count_documents({"expires_at": {"$gt": ref_now, "$lte": in_7}}),
        "expiring_30_count": db.study_materials.count_documents({"expires_at": {"$gt": ref_now, "$lte": in_30}}),
        "expired_awaiting_count": db.study_materials.count_documents({"expires_at": {"$lte": ref_now}}),
        "failed_count": db.study_materials.count_documents({"cleanup_last_error": {"$exists": True, "$ne": ""}}),
        "total_deleted": total_deleted,
        "recovered_bytes": total_recovered,
        "recovered_label": format_file_size(total_recovered),
    }


def start_retention_scheduler(app, interval_seconds=86400):
    """Starts a single daemon thread running cleanup every 24 hours (skipped in TESTING)."""
    global _SCHEDULER_STARTED
    if _SCHEDULER_STARTED or app.config.get("TESTING"):
        return
    _SCHEDULER_STARTED = True

    def _loop():
        import time
        # Short initial delay so app startup stays instantaneous
        time.sleep(30)
        while True:
            try:
                with app.app_context():
                    run_expired_materials_cleanup()
            except Exception as exc:
                logger.warning("StudyHub retention scheduler iteration error: %s", exc)
            time.sleep(max(3600, int(interval_seconds)))

    threading.Thread(target=_loop, daemon=True, name="studyhub-retention-worker").start()
