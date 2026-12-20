"""Tanx Smart Storage Manager — Intelligent Dynamic Shared-Pool Allocation Engine.

Core Principles:
- Academic Year is the primary allocation group (dynamic, never hardcoded to 4 years).
- One central logical shared pool across configured providers with a strict safety reserve.
- Transparent, deterministic weighted demand algorithm (NO external AI API calls).
- Never allocates more than actual usable physical storage; never moves files when borrowing.
- Concurrency-safe atomic upload reservations + scheduled reconciliation.
"""
import logging
import os
import threading
from datetime import datetime, timedelta, timezone

from bson import ObjectId
from flask import current_app

from models.mongo import get_db
from models.study_hub import format_file_size

logger = logging.getLogger(__name__)

_QUOTA_LOCK = threading.Lock()
_RESERVATION_TTL_MINUTES = 15
QUOTA_FULL_MESSAGE = "Your StudyHub storage is full. Please delete an existing material or contact your administrator."

DEFAULT_ACADEMIC_YEARS = [
    {"year_id": "year_1", "name": "First Year", "year_number": 1},
    {"year_id": "year_2", "name": "Second Year", "year_number": 2},
    {"year_id": "year_3", "name": "Third Year", "year_number": 3},
    {"year_id": "year_4", "name": "Fourth Year", "year_number": 4},
]

DEFAULT_WEIGHTS = {
    "usage": 0.45,
    "teachers": 0.20,
    "materials": 0.15,
    "students": 0.10,
    "growth": 0.10,
}


def _env_int(cfg_key, env_key, default):
    try:
        return int(current_app.config.get(cfg_key) or default)
    except RuntimeError:
        return int(os.getenv(env_key, str(default)) or default)


def _log_audit(event_type, reason, year_id="", actor_id="system", details=None):
    try:
        get_db().storage_audit_logs.insert_one({
            "event_type": str(event_type),
            "year_id": str(year_id or ""),
            "actor_id": str(actor_id or "system"),
            "reason": str(reason or ""),
            "details": details or {},
            "created_at": datetime.now(timezone.utc),
        })
    except Exception as exc:
        logger.warning("storage_audit_logs write failed: %s", exc)


def get_storage_policy():
    """Returns global storage policy doc (creating safe defaults if absent)."""
    db = get_db()
    doc = db.storage_policies.find_one({"_id": "global"})
    if doc:
        weights = dict(DEFAULT_WEIGHTS)
        weights.update(doc.get("weights") or {})
        doc["weights"] = weights
        return doc

    total_mb = max(10, _env_int("STUDYHUB_POOL_TOTAL_MB", "STUDYHUB_POOL_TOTAL_MB", 500))
    reserve_pct = max(0, min(50, _env_int("STUDYHUB_SAFETY_RESERVE_PCT", "STUDYHUB_SAFETY_RESERVE_PCT", 15)))
    t_mb = max(1, _env_int("STUDYHUB_DEFAULT_TEACHER_QUOTA_MB", "STUDYHUB_DEFAULT_TEACHER_QUOTA_MB", 40))
    t_files = max(1, _env_int("STUDYHUB_DEFAULT_TEACHER_MAX_FILES", "STUDYHUB_DEFAULT_TEACHER_MAX_FILES", 10))
    policy = {
        "_id": "global",
        "total_pool_bytes": total_mb * 1024 * 1024,
        "safety_reserve_pct": reserve_pct,
        "shared_unallocated_target_pct": 15,
        "min_year_alloc_pct": 8,
        "max_year_alloc_pct": 45,
        "default_teacher_quota_bytes": t_mb * 1024 * 1024,
        "default_teacher_max_files": t_files,
        "auto_rebalance_enabled": True,
        "weights": dict(DEFAULT_WEIGHTS),
        "updated_at": datetime.now(timezone.utc),
    }
    try:
        db.storage_policies.insert_one(policy)
    except Exception:
        pass
    return policy


def update_storage_policy(updates, actor_id="admin"):
    """Updates global policy safely with bounds checks and audit logging."""
    db = get_db()
    pol = get_storage_policy()
    allowed = {}
    if "total_pool_mb" in updates:
        allowed["total_pool_bytes"] = max(10, int(updates["total_pool_mb"])) * 1024 * 1024
    if "safety_reserve_pct" in updates:
        allowed["safety_reserve_pct"] = max(0, min(50, int(updates["safety_reserve_pct"])))
    if "shared_unallocated_target_pct" in updates:
        allowed["shared_unallocated_target_pct"] = max(0, min(40, int(updates["shared_unallocated_target_pct"])))
    if "min_year_alloc_pct" in updates:
        allowed["min_year_alloc_pct"] = max(1, min(30, int(updates["min_year_alloc_pct"])))
    if "max_year_alloc_pct" in updates:
        allowed["max_year_alloc_pct"] = max(20, min(90, int(updates["max_year_alloc_pct"])))
    if "default_teacher_quota_mb" in updates:
        allowed["default_teacher_quota_bytes"] = max(1, int(updates["default_teacher_quota_mb"])) * 1024 * 1024
    if "default_teacher_max_files" in updates:
        allowed["default_teacher_max_files"] = max(1, int(updates["default_teacher_max_files"]))
    if "auto_rebalance_enabled" in updates:
        allowed["auto_rebalance_enabled"] = bool(updates["auto_rebalance_enabled"])
    if isinstance(updates.get("weights"), dict):
        w = dict(pol.get("weights") or DEFAULT_WEIGHTS)
        for k in DEFAULT_WEIGHTS:
            if k in updates["weights"]:
                try:
                    w[k] = max(0.0, float(updates["weights"][k]))
                except (TypeError, ValueError):
                    pass
        total_w = sum(w.values())
        if total_w > 0:
            allowed["weights"] = {k: round(v / total_w, 4) for k, v in w.items()}
    allowed["updated_at"] = datetime.now(timezone.utc)
    db.storage_policies.update_one({"_id": "global"}, {"$set": allowed}, upsert=True)
    _log_audit("policy_update", "Admin updated global storage policy", actor_id=actor_id, details=allowed)
    return get_storage_policy()


def ensure_default_years():
    """Seeds default First–Fourth Year groups if collection is empty (never overwrites Admin edits)."""
    db = get_db()
    if db.storage_academic_years.count_documents({}, limit=1) > 0:
        return
    pol = get_storage_policy()
    usable = _usable_bytes(pol)
    initial_share = int((usable * (1 - pol.get("shared_unallocated_target_pct", 15) / 100.0)) / len(DEFAULT_ACADEMIC_YEARS))
    now = datetime.now(timezone.utc)
    for y in DEFAULT_ACADEMIC_YEARS:
        try:
            db.storage_academic_years.insert_one({
                "year_id": y["year_id"],
                "name": y["name"],
                "year_number": y["year_number"],
                "is_active": True,
                "is_archived": False,
                "allocated_bytes": max(0, initial_share),
                "borrowed_bytes": 0,
                "lent_bytes": 0,
                "manual_override_bytes": None,
                "assigned_teacher_ids": [],
                "created_at": now,
                "updated_at": now,
            })
        except Exception:
            pass


def semester_to_year_id(semester):
    """Maps a semester integer (1–8+) to its dynamic academic year_id (e.g. sem 3 -> year_2)."""
    try:
        sem = int(semester or 1)
    except (TypeError, ValueError):
        sem = 1
    yr_num = max(1, (sem + 1) // 2)
    return f"year_{yr_num}"


def _usable_bytes(policy):
    total = int(policy.get("total_pool_bytes") or 0)
    reserve = int(total * (float(policy.get("safety_reserve_pct") or 0) / 100.0))
    return max(0, total - reserve)


def _material_bytes(doc):
    fobj = doc.get("file") or {}
    return int(fobj.get("file_size") or 0) + int(fobj.get("optimized_file_size") or 0)


def _cleanup_expired_reservations(db=None, now=None):
    if db is None:
        db = get_db()
    ref = now or datetime.now(timezone.utc)
    res = db.storage_reservations.update_many(
        {"status": "reserved", "expires_at": {"$lte": ref}},
        {"$set": {"status": "released", "released_at": ref, "release_reason": "expired_ttl"}},
    )
    return getattr(res, "modified_count", 0)


def _compute_year_metrics(db, year_doc, now=None):
    ref = now or datetime.now(timezone.utc)
    cutoff_30 = ref - timedelta(days=30)
    yr_id = year_doc["year_id"]
    yr_num = int(year_doc.get("year_number") or 0)

    used_bytes = 0
    orig_bytes = 0
    opt_bytes = 0
    material_count = 0
    growth_30d_bytes = 0
    uploads_30d = 0
    max_file_bytes = 0
    active_uploaders = set()

    for d in db.study_materials.find({}, {"semester": 1, "year_id": 1, "file": 1, "uploaded_by": 1, "created_at": 1}):
        m_yr = d.get("year_id") or semester_to_year_id(d.get("semester"))
        if m_yr != yr_id:
            continue
        f = d.get("file") or {}
        fsz = int(f.get("file_size") or 0)
        osz = int(f.get("optimized_file_size") or 0)
        tot = fsz + osz
        used_bytes += tot
        orig_bytes += fsz
        opt_bytes += osz
        material_count += 1
        max_file_bytes = max(max_file_bytes, tot)
        if d.get("uploaded_by"):
            active_uploaders.add(str(d["uploaded_by"]))
        cat = d.get("created_at")
        if cat:
            if isinstance(cat, str):
                try:
                    cat = datetime.fromisoformat(cat.replace("Z", "+00:00"))
                except ValueError:
                    cat = None
            if cat:
                if cat.tzinfo is None:
                    cat = cat.replace(tzinfo=timezone.utc)
                if cat >= cutoff_30:
                    growth_30d_bytes += tot
                    uploads_30d += 1

    # Active unexpired reservations for this year
    reserved_bytes = 0
    for r in db.storage_reservations.find({"year_id": yr_id, "status": "reserved", "expires_at": {"$gt": ref}}, {"expected_bytes": 1}):
        reserved_bytes += int(r.get("expected_bytes") or 0)

    # Assigned teachers + active uploaders
    assigned = set(str(t) for t in (year_doc.get("assigned_teacher_ids") or []))
    teacher_count = len(assigned | active_uploaders)

    # Count students matched to this year number if available
    student_count = 0
    if yr_num > 0:
        for u in db.users.find({"role": "student"}, {"year": 1}):
            y_str = str(u.get("year") or "")
            if str(yr_num) in y_str:
                student_count += 1

    allocated = int(year_doc.get("allocated_bytes") or 0)
    borrowed = int(year_doc.get("borrowed_bytes") or 0)
    lent = int(year_doc.get("lent_bytes") or 0)
    effective_alloc = max(0, allocated + borrowed - lent)
    available = max(0, effective_alloc - used_bytes - reserved_bytes)
    avg_file = int(used_bytes / material_count) if material_count else 0
    predicted_next_30d = int(growth_30d_bytes * 1.15)  # 15% trend buffer (never allocates beyond physical pool)
    util_pct = round((used_bytes / effective_alloc) * 100.0, 1) if effective_alloc > 0 else (100.0 if used_bytes > 0 else 0.0)
    warning_status = "critical" if util_pct >= 90 else ("warning" if util_pct >= 75 else "healthy")

    return {
        "year_id": yr_id,
        "name": year_doc.get("name") or yr_id,
        "year_number": yr_num,
        "is_active": bool(year_doc.get("is_active", True)),
        "is_archived": bool(year_doc.get("is_archived", False)),
        "allocated_bytes": allocated,
        "allocated_label": format_file_size(allocated),
        "borrowed_bytes": borrowed,
        "borrowed_label": format_file_size(borrowed),
        "lent_bytes": lent,
        "lent_label": format_file_size(lent),
        "effective_alloc_bytes": effective_alloc,
        "effective_alloc_label": format_file_size(effective_alloc),
        "used_bytes": used_bytes,
        "used_label": format_file_size(used_bytes),
        "orig_bytes": orig_bytes,
        "opt_bytes": opt_bytes,
        "reserved_bytes": reserved_bytes,
        "available_bytes": available,
        "available_label": format_file_size(available),
        "material_count": material_count,
        "teacher_count": teacher_count,
        "assigned_teacher_ids": sorted(assigned),
        "student_count": student_count,
        "uploads_30d": uploads_30d,
        "growth_30d_bytes": growth_30d_bytes,
        "growth_30d_label": format_file_size(growth_30d_bytes),
        "avg_file_bytes": avg_file,
        "max_file_bytes": max_file_bytes,
        "predicted_demand_bytes": predicted_next_30d,
        "predicted_demand_label": format_file_size(predicted_next_30d),
        "utilization_pct": util_pct,
        "warning_status": warning_status,
        "manual_override_bytes": year_doc.get("manual_override_bytes"),
    }


def get_pool_summary(now=None):
    """Returns global shared-pool metrics plus all academic-year breakdowns."""
    ensure_default_years()
    db = get_db()
    ref = now or datetime.now(timezone.utc)
    _cleanup_expired_reservations(db, ref)
    pol = get_storage_policy()

    total_physical = int(pol.get("total_pool_bytes") or 0)
    safety_reserve = total_physical - _usable_bytes(pol)
    usable = _usable_bytes(pol)

    year_docs = list(db.storage_academic_years.find({}).sort("year_number", 1))
    years = [_compute_year_metrics(db, y, ref) for y in year_docs]
    active_years = [y for y in years if y["is_active"] and not y["is_archived"]]

    actual_used = sum(y["used_bytes"] for y in years)
    total_reserved = sum(y["reserved_bytes"] for y in years)
    total_allocated = sum(y["allocated_bytes"] for y in active_years)
    unallocated = max(0, usable - total_allocated)
    total_borrowed = sum(y["borrowed_bytes"] for y in active_years)
    growth_30d = sum(y["growth_30d_bytes"] for y in years)

    return {
        "policy": pol,
        "total_physical_bytes": total_physical,
        "total_physical_label": format_file_size(total_physical),
        "safety_reserve_bytes": safety_reserve,
        "safety_reserve_label": format_file_size(safety_reserve),
        "usable_bytes": usable,
        "usable_label": format_file_size(usable),
        "actual_used_bytes": actual_used,
        "actual_used_label": format_file_size(actual_used),
        "reserved_bytes": total_reserved,
        "reserved_label": format_file_size(total_reserved),
        "total_allocated_bytes": total_allocated,
        "total_allocated_label": format_file_size(total_allocated),
        "unallocated_bytes": unallocated,
        "unallocated_label": format_file_size(unallocated),
        "free_usable_bytes": max(0, usable - actual_used - total_reserved),
        "free_usable_label": format_file_size(max(0, usable - actual_used - total_reserved)),
        "total_borrowed_bytes": total_borrowed,
        "total_borrowed_label": format_file_size(total_borrowed),
        "growth_30d_bytes": growth_30d,
        "growth_30d_label": format_file_size(growth_30d),
        "years": years,
    }


def rebalance_year_allocations(reason="scheduled", actor_id="system", force=False):
    """Transparent, explainable demand-weighted year-wise allocation rebalancer.

    Guarantees:
    - Never reduces any year below its actual `used_bytes + reserved_bytes`.
    - Never allocates more than `usable_bytes` (safety reserve stays protected).
    - Preserves `shared_unallocated_target_pct` when physical usage allows.
    - Respects Admin `manual_override_bytes` if set and feasible.
    - Skips churn unless delta exceeds threshold (unless force=True).
    """
    ensure_default_years()
    db = get_db()
    pol = get_storage_policy()
    if not force and not pol.get("auto_rebalance_enabled", True):
        return {"skipped": True, "reason": "auto_rebalance_disabled", "changes": []}

    now = datetime.now(timezone.utc)
    _cleanup_expired_reservations(db, now)
    usable = _usable_bytes(pol)
    target_unalloc = int(usable * (float(pol.get("shared_unallocated_target_pct") or 15) / 100.0))
    distributable = max(0, usable - target_unalloc)

    year_docs = list(db.storage_academic_years.find({"is_active": True, "is_archived": False}).sort("year_number", 1))
    if not year_docs:
        return {"skipped": True, "reason": "no_active_years", "changes": []}

    metrics = [_compute_year_metrics(db, y, now) for y in year_docs]
    total_floors = sum(m["used_bytes"] + m["reserved_bytes"] for m in metrics)
    # If real usage already eats into the target unallocated buffer, expand distributable up to usable
    if total_floors > distributable:
        distributable = min(usable, max(total_floors, distributable))

    w = pol.get("weights") or DEFAULT_WEIGHTS
    min_b = int(usable * (float(pol.get("min_year_alloc_pct") or 8) / 100.0))
    max_b = int(usable * (float(pol.get("max_year_alloc_pct") or 45) / 100.0))

    sum_usage = max(1, sum(m["used_bytes"] for m in metrics))
    sum_teach = max(1, sum(m["teacher_count"] for m in metrics))
    sum_mats = max(1, sum(m["material_count"] for m in metrics))
    sum_studs = max(1, sum(m["student_count"] for m in metrics))
    sum_growth = max(1, sum(m["growth_30d_bytes"] for m in metrics))

    scores = []
    for m in metrics:
        raw_score = (
            w.get("usage", 0.45) * (m["used_bytes"] / sum_usage if m["used_bytes"] else 0.25 / len(metrics))
            + w.get("teachers", 0.20) * (m["teacher_count"] / sum_teach if m["teacher_count"] else 0.25 / len(metrics))
            + w.get("materials", 0.15) * (m["material_count"] / sum_mats if m["material_count"] else 0.25 / len(metrics))
            + w.get("students", 0.10) * (m["student_count"] / sum_studs if m["student_count"] else 0.25 / len(metrics))
            + w.get("growth", 0.10) * (m["growth_30d_bytes"] / sum_growth if m["growth_30d_bytes"] else 0.25 / len(metrics))
        )
        scores.append(max(0.01, raw_score))
    score_total = sum(scores)

    proposed = {}
    for m, sc in zip(metrics, scores):
        floor_req = m["used_bytes"] + m["reserved_bytes"]
        if m.get("manual_override_bytes") is not None:
            target = max(floor_req, int(m["manual_override_bytes"]))
        else:
            raw_target = int(distributable * (sc / score_total))
            target = max(min_b, min(max_b, raw_target))
            target = max(floor_req, target)
        proposed[m["year_id"]] = target

    # Enforce hard invariant: sum(proposed) <= usable_bytes without ever violating floors
    prop_sum = sum(proposed.values())
    if prop_sum > usable:
        excess = prop_sum - usable
        reducible = {
            m["year_id"]: proposed[m["year_id"]] - (m["used_bytes"] + m["reserved_bytes"])
            for m in metrics
            if proposed[m["year_id"]] > (m["used_bytes"] + m["reserved_bytes"])
        }
        tot_red = sum(reducible.values())
        if tot_red > 0:
            for yid, slack in reducible.items():
                cut = min(slack, int(excess * (slack / tot_red)) + 1)
                proposed[yid] = max(0, proposed[yid] - cut)

    churn_threshold = max(2 * 1024 * 1024, int(usable * 0.03))
    changes = []
    for m in metrics:
        yid = m["year_id"]
        old_alloc = m["allocated_bytes"]
        new_alloc = proposed[yid]
        if not force and abs(new_alloc - old_alloc) < churn_threshold:
            continue
        db.storage_academic_years.update_one(
            {"year_id": yid},
            {"$set": {"allocated_bytes": new_alloc, "updated_at": now}},
        )
        change = {
            "year_id": yid,
            "old_bytes": old_alloc,
            "new_bytes": new_alloc,
            "delta_bytes": new_alloc - old_alloc,
            "used_bytes": m["used_bytes"],
        }
        changes.append(change)
        _log_audit(
            "rebalance",
            f"{reason}: {m['name']} allocation {format_file_size(old_alloc)} -> {format_file_size(new_alloc)}",
            year_id=yid,
            actor_id=actor_id,
            details=change,
        )

    return {"skipped": False, "changes": changes, "usable_bytes": usable, "total_allocated": sum(proposed.values())}


def get_teacher_quota_status(user_obj, now=None):
    """Returns teacher's combined original + optimized usage, file count, and remaining quota."""
    db = get_db()
    ref = now or datetime.now(timezone.utc)
    _cleanup_expired_reservations(db, ref)
    pol = get_storage_policy()

    tid = str(getattr(user_obj, "id", user_obj))
    override = db.storage_teacher_quotas.find_one({"teacher_id": tid}) or {}
    max_bytes = int(override.get("max_bytes") or pol.get("default_teacher_quota_bytes") or 40 * 1024 * 1024)
    max_files = int(override.get("max_files") or pol.get("default_teacher_max_files") or 10)

    orig_bytes = 0
    opt_bytes = 0
    active_files = 0
    for d in db.study_materials.find({"uploaded_by": tid}, {"file": 1}):
        f = d.get("file") or {}
        orig_bytes += int(f.get("file_size") or 0)
        opt_bytes += int(f.get("optimized_file_size") or 0)
        active_files += 1

    reserved_bytes = 0
    reserved_files = 0
    for r in db.storage_reservations.find({"teacher_id": tid, "status": "reserved", "expires_at": {"$gt": ref}}, {"expected_bytes": 1}):
        reserved_bytes += int(r.get("expected_bytes") or 0)
        reserved_files += 1

    used_bytes = orig_bytes + opt_bytes
    return {
        "teacher_id": tid,
        "max_bytes": max_bytes,
        "max_label": format_file_size(max_bytes),
        "max_files": max_files,
        "orig_bytes": orig_bytes,
        "orig_label": format_file_size(orig_bytes),
        "opt_bytes": opt_bytes,
        "opt_label": format_file_size(opt_bytes),
        "used_bytes": used_bytes,
        "used_label": format_file_size(used_bytes),
        "reserved_bytes": reserved_bytes,
        "reserved_files": reserved_files,
        "remaining_bytes": max(0, max_bytes - used_bytes - reserved_bytes),
        "remaining_label": format_file_size(max(0, max_bytes - used_bytes - reserved_bytes)),
        "active_files": active_files,
        "remaining_files": max(0, max_files - active_files - reserved_files),
        "has_override": bool(override),
    }


def _try_borrow_capacity(db, borrower_year_id, needed_bytes, actor_id="system", now=None):
    """Satisfies a year shortfall from (1) shared unallocated pool, then (2) unused capacity of other years."""
    ref = now or datetime.now(timezone.utc)
    pol = get_storage_policy()
    usable = _usable_bytes(pol)

    year_docs = list(db.storage_academic_years.find({"is_active": True, "is_archived": False}))
    metrics_by_id = {y["year_id"]: _compute_year_metrics(db, y, ref) for y in year_docs}
    if borrower_year_id not in metrics_by_id:
        return False, "Target academic year is inactive or missing."

    b_m = metrics_by_id[borrower_year_id]
    shortfall = (b_m["used_bytes"] + b_m["reserved_bytes"] + needed_bytes) - b_m["effective_alloc_bytes"]
    if shortfall <= 0:
        return True, ""

    # 1. Try shared unallocated capacity first (never touch safety reserve)
    total_allocated = sum(m["allocated_bytes"] for m in metrics_by_id.values())
    unalloc_pool = max(0, usable - total_allocated)
    if unalloc_pool > 0:
        take = min(shortfall, unalloc_pool)
        db.storage_academic_years.update_one(
            {"year_id": borrower_year_id},
            {"$inc": {"allocated_bytes": take}, "$set": {"updated_at": ref}},
        )
        shortfall -= take
        _log_audit(
            "pool_allocate",
            f"Expanded {b_m['name']} by {format_file_size(take)} from shared unallocated pool",
            year_id=borrower_year_id,
            actor_id=actor_id,
            details={"bytes": take},
        )
        if shortfall <= 0:
            return True, ""

    # 2. Borrow strictly unused capacity from other active years (never drop lender below usage!)
    for lyd, l_m in sorted(metrics_by_id.items(), key=lambda kv: kv[1]["available_bytes"], reverse=True):
        if lyd == borrower_year_id:
            continue
        lendable = l_m["available_bytes"]
        if lendable <= 0:
            continue
        borrow = min(shortfall, lendable)
        db.storage_academic_years.update_one(
            {"year_id": lyd},
            {"$inc": {"lent_bytes": borrow}, "$set": {"updated_at": ref}},
        )
        db.storage_academic_years.update_one(
            {"year_id": borrower_year_id},
            {"$inc": {"borrowed_bytes": borrow}, "$set": {"updated_at": ref}},
        )
        shortfall -= borrow
        _log_audit(
            "capacity_borrow",
            f"{b_m['name']} borrowed {format_file_size(borrow)} of unused capacity from {l_m['name']}",
            year_id=borrower_year_id,
            actor_id=actor_id,
            details={"lender_year_id": lyd, "borrower_year_id": borrower_year_id, "bytes": borrow},
        )
        if shortfall <= 0:
            return True, ""

    return False, "Insufficient storage capacity across the shared academic pool."


def reserve_upload_quota(user_obj, semester, expected_bytes, provider_id="supabase_primary", file_delta=1):
    """Concurrency-safe atomic reservation checking Teacher -> Year (with borrowing) -> Global pool.

    Returns (ok: bool, reservation_id_or_error: str).
    """
    expected_bytes = max(0, int(expected_bytes or 0))
    year_id = semester_to_year_id(semester)

    with _QUOTA_LOCK:
        ensure_default_years()
        db = get_db()
        now = datetime.now(timezone.utc)
        _cleanup_expired_reservations(db, now)

        # 1. Global usable capacity guard (safety reserve is untouchable)
        summary = get_pool_summary(now)
        if summary["actual_used_bytes"] + summary["reserved_bytes"] + expected_bytes > summary["usable_bytes"]:
            _log_audit("quota_reject", "Global usable storage capacity exhausted (safety reserve protected)", year_id=year_id, actor_id=str(user_obj.id), details={"expected_bytes": expected_bytes})
            return False, QUOTA_FULL_MESSAGE

        # 2. Teacher quota check (Admins exempt only if desired? No — enforce policy consistently unless Admin overrides!)
        if not getattr(user_obj, "is_admin", False):
            tq = get_teacher_quota_status(user_obj, now)
            if tq["used_bytes"] + tq["reserved_bytes"] + expected_bytes > tq["max_bytes"]:
                _log_audit("quota_reject", f"Teacher byte quota reached ({tq['used_label']} / {tq['max_label']})", year_id=year_id, actor_id=str(user_obj.id), details={"expected_bytes": expected_bytes})
                return False, QUOTA_FULL_MESSAGE
            if tq["active_files"] + tq["reserved_files"] + int(file_delta) > tq["max_files"]:
                _log_audit("quota_reject", f"Teacher file count limit reached ({tq['active_files']} / {tq['max_files']})", year_id=year_id, actor_id=str(user_obj.id))
                return False, QUOTA_FULL_MESSAGE

        # 3. Year capacity check (with dynamic unallocated/borrowing fallback)
        ok_yr, yr_err = _try_borrow_capacity(db, year_id, expected_bytes, actor_id=str(user_obj.id), now=now)
        if not ok_yr:
            _log_audit("quota_reject", yr_err, year_id=year_id, actor_id=str(user_obj.id), details={"expected_bytes": expected_bytes})
            return False, QUOTA_FULL_MESSAGE

        res = db.storage_reservations.insert_one({
            "teacher_id": str(user_obj.id),
            "year_id": year_id,
            "provider_id": str(provider_id or "supabase_primary"),
            "expected_bytes": expected_bytes,
            "status": "reserved",
            "expires_at": now + timedelta(minutes=_RESERVATION_TTL_MINUTES),
            "created_at": now,
        })
        return True, str(res.inserted_id)


def commit_reservation(reservation_id, actual_bytes=None):
    if not reservation_id:
        return
    try:
        oid = ObjectId(str(reservation_id))
    except Exception:
        return
    now = datetime.now(timezone.utc)
    upd = {"status": "committed", "committed_at": now}
    if actual_bytes is not None:
        upd["actual_bytes"] = int(actual_bytes)
    get_db().storage_reservations.update_one({"_id": oid}, {"$set": upd})


def release_reservation(reservation_id, reason="upload_failed"):
    if not reservation_id:
        return
    try:
        oid = ObjectId(str(reservation_id))
    except Exception:
        return
    get_db().storage_reservations.update_one(
        {"_id": oid},
        {"$set": {"status": "released", "released_at": datetime.now(timezone.utc), "release_reason": str(reason)}},
    )


def return_borrowed_capacity_if_safe(year_id=None):
    """Returns unused borrowed capacity back to lenders after deletions / expirations."""
    db = get_db()
    now = datetime.now(timezone.utc)
    borrowers = list(db.storage_academic_years.find({"borrowed_bytes": {"$gt": 0}}))
    if year_id:
        borrowers = [b for b in borrowers if b["year_id"] == year_id]
    lenders = list(db.storage_academic_years.find({"lent_bytes": {"$gt": 0}}))
    if not borrowers or not lenders:
        return 0
    returned_total = 0
    for b in borrowers:
        bm = _compute_year_metrics(db, b, now)
        reclaimable = min(bm["borrowed_bytes"], bm["available_bytes"])
        if reclaimable <= 0:
            continue
        for l in lenders:
            if reclaimable <= 0:
                break
            give_back = min(reclaimable, int(l.get("lent_bytes") or 0))
            if give_back <= 0:
                continue
            db.storage_academic_years.update_one({"year_id": b["year_id"]}, {"$inc": {"borrowed_bytes": -give_back}})
            db.storage_academic_years.update_one({"year_id": l["year_id"]}, {"$inc": {"lent_bytes": -give_back}})
            reclaimable -= give_back
            returned_total += give_back
            _log_audit(
                "capacity_return",
                f"Returned {format_file_size(give_back)} from {b['name']} to {l['name']}",
                year_id=l["year_id"],
                details={"from_year": b["year_id"], "to_year": l["year_id"], "bytes": give_back},
            )
    return returned_total


def get_all_teachers_storage_overview():
    """Returns teacher-wise storage consumption, file counts, and remaining quotas."""
    db = get_db()
    docs = list(db.users.find({"$or": [{"role": {"$in": ["teacher", "hod", "director"]}}, {"is_teacher": True}, {"is_hod": True}]}))
    rows = []
    for d in docs:
        from models.mongo import User
        u = User(d)
        q = get_teacher_quota_status(u)
        rows.append({
            "name": u.name or u.email,
            "email": u.email,
            "role": u.role,
            **q,
        })
    rows.sort(key=lambda r: r["used_bytes"], reverse=True)
    return rows


def reconcile_storage(provider_objects=None, actor_id="system"):
    """Compares MongoDB `study_materials` records against actual storage provider objects.

    NEVER auto-deletes unidentified orphaned objects — logs discrepancies for Admin review.
    """
    db = get_db()
    now = datetime.now(timezone.utc)
    released_stale = _cleanup_expired_reservations(db, now)

    expected_paths = {}
    for d in db.study_materials.find({}, {"title": 1, "file": 1}):
        f = d.get("file") or {}
        if f.get("storage_path"):
            expected_paths[f["storage_path"]] = {"id": str(d["_id"]), "title": d.get("title", ""), "size": int(f.get("file_size") or 0)}
        if f.get("optimized_storage_path"):
            expected_paths[f["optimized_storage_path"]] = {"id": str(d["_id"]), "title": d.get("title", ""), "size": int(f.get("optimized_file_size") or 0)}

    actual_map = {}
    if provider_objects is not None:
        # Dict of {path: size_bytes} passed by tests or provider scan
        actual_map = dict(provider_objects)
    else:
        from services.storage_providers import get_all_providers
        for p in get_all_providers():
            ok, items = p.list_objects("sem-", limit=1000)
            if ok:
                for it in items:
                    name = it.get("name") or ""
                    meta = it.get("metadata") or {}
                    if name:
                        actual_map[name] = int(meta.get("size") or 0)

    missing_in_storage = [
        {"path": p, "material_id": meta["id"], "title": meta["title"]}
        for p, meta in expected_paths.items()
        if actual_map and p not in actual_map
    ]
    orphaned_in_storage = [
        {"path": p, "size_bytes": sz}
        for p, sz in actual_map.items()
        if p not in expected_paths
    ]
    size_mismatches = [
        {"path": p, "db_size": meta["size"], "storage_size": actual_map[p]}
        for p, meta in expected_paths.items()
        if p in actual_map and actual_map[p] > 0 and meta["size"] > 0 and actual_map[p] != meta["size"]
    ]

    report = {
        "checked_materials": len(expected_paths),
        "provider_objects_seen": len(actual_map),
        "released_abandoned_reservations": released_stale,
        "missing_in_storage": missing_in_storage,
        "orphaned_in_storage": orphaned_in_storage,
        "size_mismatches": size_mismatches,
        "checked_at": now.isoformat(),
    }
    _log_audit(
        "reconciliation",
        f"Reconciled {len(expected_paths)} paths: {len(missing_in_storage)} missing, {len(orphaned_in_storage)} orphaned, {released_stale} stale reservations released",
        actor_id=actor_id,
        details=report,
    )
    return report
