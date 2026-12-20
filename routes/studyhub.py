"""Tanx StudyHub Blueprint — Student Library, Teacher Upload/Management, and Admin Control.

Metadata lives in MongoDB (`study_materials`, reusing `academic_subjects`).
Files live in a PRIVATE Supabase Storage bucket (`skillrock-study-materials`).
"""
import os
import re
import time
from collections import defaultdict, deque
from datetime import datetime, timezone

from flask import (
    Blueprint,
    abort,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import current_user, login_required

from models.academic_assessment import AcademicSubject
from models.mongo import User, get_db
from models.study_hub import (
    MATERIAL_TYPES,
    VISIBILITY_MODES,
    StudyMaterial,
    can_student_access_material,
)
from services.supabase_storage import (
    build_storage_path,
    create_signed_url,
    delete_file,
    get_supabase_config,
    upload_file,
    validate_upload_file,
)
from services.file_compressor import compress_study_file
from services.studyhub_retention import (
    compute_expiration_date,
    get_retention_dashboard_stats,
    get_retention_months,
    run_expired_materials_cleanup,
)
from services.smart_storage import (
    commit_reservation,
    ensure_default_years,
    get_all_teachers_storage_overview,
    get_pool_summary,
    get_storage_policy,
    get_teacher_quota_status,
    rebalance_year_allocations,
    reconcile_storage,
    release_reservation,
    reserve_upload_quota,
    return_borrowed_capacity_if_safe,
    semester_to_year_id,
    update_storage_policy,
)
from services.storage_providers import get_all_providers, get_provider_by_id, select_provider_for_upload

studyhub_bp = Blueprint("studyhub", __name__)

# Lightweight in-memory sliding-window rate limiter per user
_RATE_BUCKETS = defaultdict(deque)


def _check_rate_limit(key, max_calls, window_sec=60):
    now = time.monotonic()
    q = _RATE_BUCKETS[key]
    while q and (now - q[0]) > window_sec:
        q.popleft()
    if len(q) >= max_calls:
        return False
    q.append(now)
    return True


def _is_faculty(user):
    return bool(
        user
        and getattr(user, "is_authenticated", False)
        and (
            getattr(user, "is_admin", False)
            or getattr(user, "is_director", False)
            or getattr(user, "is_hod", False)
            or getattr(user, "is_teacher", False)
        )
    )


def _wants_json():
    return (
        request.is_json
        or request.headers.get("X-Requested-With") == "XMLHttpRequest"
        or "application/json" in (request.headers.get("Accept") or "")
        or request.args.get("json") == "1"
    )


def _can_manage_material(user, material):
    if not user or not material:
        return False
    if getattr(user, "is_admin", False):
        return True
    return _is_faculty(user) and str(material.uploaded_by) == str(user.id)


def _parse_due_date(raw):
    s = str(raw or "").strip()
    if not s:
        return None
    try:
        return datetime.strptime(s[:10], "%Y-%m-%d").replace(tzinfo=timezone.utc)
    except ValueError:
        return None


_subjects_cache = {}


def _invalidate_subjects_cache():
    _subjects_cache.clear()


def _get_subjects(active_only=True):
    is_testing = os.getenv("TESTING", "").strip().lower() in ("1", "true", "yes")
    key = "active" if active_only else "all"
    now = time.time()
    if not is_testing:
        cached = _subjects_cache.get(key)
        if cached and (now - cached[0] < 30.0):
            return cached[1]
    db = get_db()
    query = {"is_active": {"$ne": False}} if active_only else {}
    docs = list(db.academic_subjects.find(query))
    items = []
    for d in docs:
        try:
            items.append(AcademicSubject(d))
        except Exception:
            continue
    items.sort(key=lambda s: (int(s.semester or 1), str(s.name or "").lower()))
    if not is_testing:
        _subjects_cache[key] = (now, items)
    return items


def _get_accessible_materials_for_student(user, semester="", subject_id="", unit="", category="", q="", limit=300):
    if not user:
        return []
    is_priv = getattr(user, "is_admin", False) or getattr(user, "is_teacher", False) or getattr(user, "is_hod", False)
    if not is_priv and getattr(user, "hod_approval_status", "not_submitted") != "approved":
        return []
    db = get_db()
    query = {"is_published": True}
    if semester and str(semester).isdigit():
        query["semester"] = int(semester)
    if subject_id:
        query["subject_id"] = str(subject_id)
    if category and category != "All":
        query["material_type"] = category

    docs = list(db.study_materials.find(query).sort("created_at", -1).limit(limit))
    items = []
    q_low = (q or "").strip().lower()
    u_low = (unit or "").strip().lower()
    for d in docs:
        m = StudyMaterial(d)
        if not can_student_access_material(user, m):
            continue
        if u_low and m.unit.strip().lower() != u_low:
            continue
        if q_low:
            hay = " ".join([m.title, m.description, m.subject_name, m.subject_code, m.unit, m.material_type]).lower()
            if q_low not in hay:
                continue
        items.append(m)
    return items


# ---------------------------------------------------------------------------
# 1. STUDENT LIBRARY & SECURE DOWNLOAD
# ---------------------------------------------------------------------------

@studyhub_bp.route("/studyhub")
@login_required
def library():
    semester = request.args.get("semester", "").strip()
    subject_id = request.args.get("subject_id", "").strip()
    unit = request.args.get("unit", "").strip()
    category = request.args.get("category", "All").strip() or "All"
    search_q = request.args.get("q", "").strip()

    subjects = _get_subjects(active_only=True)
    if semester and semester.isdigit():
        filtered_subjects = [s for s in subjects if int(s.semester) == int(semester)]
    else:
        filtered_subjects = subjects

    is_fac = _is_faculty(current_user)
    hod_gate_status = None if is_fac else (getattr(current_user, "hod_approval_status", "not_submitted") or "not_submitted")

    materials = _get_accessible_materials_for_student(
        current_user,
        semester=semester,
        subject_id=subject_id,
        unit=unit,
        category=category,
        q=search_q,
    )
    if not semester and not subject_id and not unit and category == "All" and not search_q:
        recently_uploaded = materials[:6]
    else:
        recently_uploaded = _get_accessible_materials_for_student(current_user, limit=24)[:6]

    # Collect distinct units for the current selection
    units = sorted({m.unit for m in materials if m.unit}, key=lambda x: x.lower())

    # Group materials by Semester -> Subject -> Unit for structured library view
    grouped = {}
    for m in materials:
        grouped.setdefault(m.semester, {}).setdefault(
            (m.subject_code or "GEN", m.subject_name or "General"), []
        ).append(m)

    return render_template(
        "studyhub/library.html",
        materials=materials,
        recently_uploaded=recently_uploaded,
        subjects=filtered_subjects,
        all_subjects=subjects,
        units=units,
        grouped=grouped,
        material_types=MATERIAL_TYPES,
        selected_semester=semester,
        selected_subject=subject_id,
        selected_unit=unit,
        selected_category=category,
        search_q=search_q,
        is_faculty=is_fac,
        hod_gate_status=hod_gate_status,
    )


@studyhub_bp.route("/studyhub/api/materials")
@login_required
def api_materials():
    materials = _get_accessible_materials_for_student(
        current_user,
        semester=request.args.get("semester", "").strip(),
        subject_id=request.args.get("subject_id", "").strip(),
        unit=request.args.get("unit", "").strip(),
        category=request.args.get("category", "All").strip(),
        q=request.args.get("q", "").strip(),
    )
    return jsonify({"ok": True, "materials": [m.to_public_dict() for m in materials]})


@studyhub_bp.route("/studyhub/download/<material_id>")
@login_required
def download_material(material_id):
    if not _check_rate_limit(f"dl:{current_user.id}", max_calls=60, window_sec=60):
        if _wants_json():
            return jsonify({"ok": False, "error": "Too many download requests. Please wait a moment."}), 429
        flash("Too many download requests. Please wait a moment.", "warning")
        return redirect(url_for("studyhub.library"))

    mat = StudyMaterial.get_by_id(material_id)
    if not mat:
        if _wants_json():
            return jsonify({"ok": False, "error": "Material not found."}), 404
        abort(404)

    if mat.is_expired and not getattr(current_user, "is_admin", False):
        msg = "This study material has expired and is no longer available."
        if _wants_json():
            return jsonify({"ok": False, "expired": True, "error": msg}), 410
        flash(msg, "warning")
        return redirect(url_for("studyhub.library"))

    if not can_student_access_material(current_user, mat):
        if _wants_json():
            return jsonify({"ok": False, "error": "Access denied to this study material."}), 403
        flash("Access denied: this study material is unpublished or outside your academic scope.", "danger")
        return redirect(url_for("studyhub.library"))

    view_inline = request.args.get("mode", "").strip().lower() == "view"
    ok, signed_or_err = create_signed_url(
        mat.file.get("storage_path", ""),
        expires_in=120,
        download_name=None if view_inline else mat.file.get("original_name", "document"),
    )
    if not ok:
        if _wants_json():
            return jsonify({"ok": False, "error": signed_or_err}), 502
        flash(signed_or_err, "danger")
        return redirect(url_for("studyhub.library"))

    mat.increment_downloads()
    if _wants_json():
        return jsonify({"ok": True, "download_url": signed_or_err, "expires_in": 120})
    return redirect(signed_or_err)


# ---------------------------------------------------------------------------
# 2. TEACHER WORKSPACE — UPLOAD, EDIT, REPLACE, PUBLISH, DELETE
# ---------------------------------------------------------------------------

@studyhub_bp.route("/studyhub/teacher")
@login_required
def teacher_dashboard():
    if not _is_faculty(current_user):
        flash("Access Denied: Faculty or Administrator privileges required for Teacher StudyHub.", "danger")
        abort(403)

    db = get_db()
    query = {} if getattr(current_user, "is_admin", False) else {"uploaded_by": str(current_user.id)}
    docs = list(db.study_materials.find(query).sort("created_at", -1).limit(200))
    materials = [StudyMaterial(d) for d in docs]
    subjects = _get_subjects(active_only=True)
    sb_cfg = get_supabase_config()
    try:
        teacher_quota = get_teacher_quota_status(current_user)
    except Exception as exc:
        from flask import current_app
        current_app.logger.exception("StudyHub get_teacher_quota_status failed: %s", exc)
        teacher_quota = None

    return render_template(
        "studyhub/teacher.html",
        materials=materials,
        subjects=subjects,
        material_types=MATERIAL_TYPES,
        visibility_modes=VISIBILITY_MODES,
        max_upload_mb=sb_cfg["max_mb"],
        supabase_configured=sb_cfg["is_configured"],
        supabase_has_service_role=sb_cfg["has_service_role"],
        supabase_bucket=sb_cfg["bucket"],
        retention_months=get_retention_months(),
        teacher_quota=teacher_quota,
    )


@studyhub_bp.route("/studyhub/teacher/upload", methods=["POST"])
@login_required
def teacher_upload():
    reservation_id = None
    try:
        return _handle_teacher_upload_inner()
    except Exception as exc:
        from flask import current_app
        current_app.logger.exception("StudyHub teacher_upload crashed: %s", exc)
        err_msg = f"Upload failed on server ({type(exc).__name__}): {str(exc)[:180]}"
        if _wants_json():
            return jsonify({"ok": False, "error": err_msg}), 500
        flash(err_msg, "danger")
        return redirect(url_for("studyhub.teacher_dashboard"))


def _handle_teacher_upload_inner():
    if not _is_faculty(current_user):
        if _wants_json():
            return jsonify({"ok": False, "error": "Faculty privileges required."}), 403
        abort(403)

    if not _check_rate_limit(f"up:{current_user.id}", max_calls=20, window_sec=60):
        msg = "Upload rate limit reached. Please wait a minute before uploading again."
        if _wants_json():
            return jsonify({"ok": False, "error": msg}), 429
        flash(msg, "warning")
        return redirect(url_for("studyhub.teacher_dashboard"))

    title = (request.form.get("title") or "").strip()
    description = (request.form.get("description") or "").strip()
    subject_id = (request.form.get("subject_id") or "").strip()
    unit = (request.form.get("unit") or "").strip()
    material_type = (request.form.get("material_type") or "Notes").strip()
    visibility = (request.form.get("visibility") or "college_wide").strip()
    action = (request.form.get("publish_action") or "publish").strip().lower()
    is_published = (action != "draft") and (request.form.get("is_published", "1") != "0")
    due_date = _parse_due_date(request.form.get("due_date")) if material_type == "Assignments" else None

    try:
        semester = int(request.form.get("semester") or 0)
    except (TypeError, ValueError):
        semester = 0

    if not title or not subject_id or semester < 1 or semester > 8:
        msg = "Title, Subject, and Semester (1–8) are required."
        if _wants_json():
            return jsonify({"ok": False, "error": msg}), 400
        flash(msg, "warning")
        return redirect(url_for("studyhub.teacher_dashboard"))

    if material_type not in MATERIAL_TYPES:
        material_type = "Other Study Materials"
    if visibility not in ("college_wide", "batch_specific"):
        visibility = "college_wide"

    subj = AcademicSubject.get_by_id(subject_id)
    if not subj:
        msg = "Selected subject was not found."
        if _wants_json():
            return jsonify({"ok": False, "error": msg}), 400
        flash(msg, "danger")
        return redirect(url_for("studyhub.teacher_dashboard"))

    ok_file, file_info = validate_upload_file(request.files.get("file"))
    if not ok_file:
        if _wants_json():
            return jsonify({"ok": False, "error": file_info}), 400
        flash(file_info, "danger")
        return redirect(url_for("studyhub.teacher_dashboard"))

    # Compress PDF / Image / DOCX before quota reservation & cloud upload to save storage
    comp_bytes, was_compressed, orig_sz, final_sz = compress_study_file(file_info["data"], file_info["ext"])
    file_info["data"] = comp_bytes
    file_info["file_size"] = final_sz
    file_info["original_uncompressed_size"] = orig_sz

    # Select healthy storage provider & atomically reserve Teacher -> Year -> Global quota
    provider = select_provider_for_upload(year_id=semester_to_year_id(semester), required_bytes=file_info["file_size"], check_health=False)
    if not provider:
        msg = "No healthy storage provider with available capacity is currently available."
        if _wants_json():
            return jsonify({"ok": False, "error": msg}), 503
        flash(msg, "danger")
        return redirect(url_for("studyhub.teacher_dashboard"))

    res_ok, res_or_err = reserve_upload_quota(current_user, semester, file_info["file_size"], provider_id=provider.provider_id, file_delta=1)
    if not res_ok:
        if _wants_json():
            return jsonify({"ok": False, "error": res_or_err}), 400
        flash(res_or_err, "warning")
        return redirect(url_for("studyhub.teacher_dashboard"))
    reservation_id = res_or_err

    storage_path = build_storage_path(semester, subj.code, file_info["original_name"])
    up_ok, up_err = upload_file(storage_path, file_info["data"], file_info["mime_type"])
    if not up_ok:
        release_reservation(reservation_id, reason="storage_upload_failed")
        if _wants_json():
            return jsonify({"ok": False, "error": up_err}), 502
        flash(up_err, "danger")
        return redirect(url_for("studyhub.teacher_dashboard"))

    # Determine uploader role & college strictly from authenticated session
    if getattr(current_user, "is_admin", False):
        u_role = "admin"
    elif getattr(current_user, "is_director", False):
        u_role = "director"
    elif getattr(current_user, "is_hod", False):
        u_role = "hod"
    else:
        u_role = "teacher"
    college_val = (
        getattr(current_user, "director_college", "")
        or getattr(current_user, "hod_college", "")
        or getattr(current_user, "college", "")
        or ""
    ).strip()

    now_utc = datetime.now(timezone.utc)
    expires_at = compute_expiration_date(now_utc)
    mat = StudyMaterial({
        "title": title,
        "description": description,
        "subject_id": str(subj.id),
        "subject_name": subj.name,
        "subject_code": subj.code,
        "semester": semester,
        "year_id": semester_to_year_id(semester),
        "department": subj.department or getattr(current_user, "hod_department", "") or getattr(current_user, "branch", ""),
        "unit": unit,
        "material_type": material_type,
        "file": {
            "original_name": file_info["original_name"],
            "storage_path": storage_path,
            "optimized_storage_path": "",
            "provider_id": provider.provider_id,
            "bucket_id": provider.bucket,
            "upload_status": "completed",
            "processing_status": "ready",
            "file_type": file_info["ext"],
            "mime_type": file_info["mime_type"],
            "file_size": file_info["file_size"],
            "optimized_file_size": 0,
        },
        "uploaded_by": str(current_user.id),
        "uploader_name": getattr(current_user, "name", "Faculty"),
        "uploader_role": u_role,
        "college": college_val,
        "assignment": {"due_date": due_date} if due_date else {},
        "visibility": visibility,
        "batch_year": str(subj.year) if visibility == "batch_specific" else "",
        "is_published": is_published,
        "created_at": now_utc,
        "expires_at": expires_at,
    })

    try:
        mat.save()
        commit_reservation(reservation_id, actual_bytes=file_info["file_size"])
    except Exception:
        # Roll back orphan file in Supabase Storage & release quota reservation safely
        delete_file(storage_path)
        release_reservation(reservation_id, reason="metadata_save_failed")
        msg = "Failed to save study material metadata. Upload was rolled back safely."
        if _wants_json():
            return jsonify({"ok": False, "error": msg}), 500
        flash(msg, "danger")
        return redirect(url_for("studyhub.teacher_dashboard"))

    status_lbl = "published" if is_published else "saved as draft"
    comp_note = ""
    if was_compressed and orig_sz > final_sz:
        saved_pct = int(round(((orig_sz - final_sz) / orig_sz) * 100))
        comp_note = f" (Compressed {orig_sz / (1024 * 1024):.2f} MB → {final_sz / (1024 * 1024):.2f} MB, saved {saved_pct}%)"
    msg = f"✅ '{mat.title}' {status_lbl} successfully!{comp_note}"
    if _wants_json():
        return jsonify({"ok": True, "message": msg, "material": mat.to_public_dict()}), 201
    flash(msg, "success")
    return redirect(url_for("studyhub.teacher_dashboard"))


@studyhub_bp.route("/studyhub/teacher/materials/<material_id>/edit", methods=["POST"])
@login_required
def teacher_edit(material_id):
    mat = StudyMaterial.get_by_id(material_id)
    if not mat:
        if _wants_json():
            return jsonify({"ok": False, "error": "Material not found."}), 404
        abort(404)
    if not _can_manage_material(current_user, mat):
        if _wants_json():
            return jsonify({"ok": False, "error": "You can only edit your own uploads."}), 403
        flash("Access Denied: You can only edit your own uploaded materials.", "danger")
        abort(403)

    title = (request.form.get("title") or "").strip()
    if title:
        mat.title = title
    mat.description = (request.form.get("description") if "description" in request.form else mat.description).strip()
    mat.unit = (request.form.get("unit") if "unit" in request.form else mat.unit).strip()

    if request.form.get("material_type") in MATERIAL_TYPES:
        mat.material_type = request.form.get("material_type")
    if request.form.get("visibility") in ("college_wide", "batch_specific"):
        mat.visibility = request.form.get("visibility")
    if request.form.get("semester", "").isdigit():
        sem_val = int(request.form.get("semester"))
        if 1 <= sem_val <= 8:
            mat.semester = sem_val

    subj_id = (request.form.get("subject_id") or "").strip()
    if subj_id and subj_id != mat.subject_id:
        subj = AcademicSubject.get_by_id(subj_id)
        if subj:
            mat.subject_id = str(subj.id)
            mat.subject_name = subj.name
            mat.subject_code = subj.code
            mat.department = subj.department or mat.department
            if mat.visibility == "batch_specific":
                mat.batch_year = str(subj.year)

    if "due_date" in request.form:
        mat.due_date = _parse_due_date(request.form.get("due_date")) if mat.material_type == "Assignments" else None
    if "is_published" in request.form:
        mat.is_published = request.form.get("is_published") in ("1", "true", "on", "yes")

    # Optional file replacement
    new_file = request.files.get("file")
    old_storage_path = ""
    new_storage_path = ""
    if new_file and new_file.filename:
        ok_f, finfo = validate_upload_file(new_file)
        if not ok_f:
            if _wants_json():
                return jsonify({"ok": False, "error": finfo}), 400
            flash(finfo, "danger")
            return redirect(request.referrer or url_for("studyhub.teacher_dashboard"))
        comp_bytes, _, _, final_sz = compress_study_file(finfo["data"], finfo["ext"])
        finfo["data"] = comp_bytes
        finfo["file_size"] = final_sz
        new_storage_path = build_storage_path(mat.semester, mat.subject_code, finfo["original_name"])
        up_ok, up_err = upload_file(new_storage_path, finfo["data"], finfo["mime_type"])
        if not up_ok:
            if _wants_json():
                return jsonify({"ok": False, "error": up_err}), 502
            flash(up_err, "danger")
            return redirect(request.referrer or url_for("studyhub.teacher_dashboard"))
        old_storage_path = mat.file.get("storage_path", "")
        old_opt_path = mat.file.get("optimized_storage_path", "")
        # Replacing a file strictly preserves the original expires_at (never silently extends lifetime)
        mat.file = {
            "original_name": finfo["original_name"],
            "storage_path": new_storage_path,
            "optimized_storage_path": "",
            "file_type": finfo["ext"],
            "mime_type": finfo["mime_type"],
            "file_size": finfo["file_size"],
            "optimized_file_size": 0,
        }
        if old_opt_path and old_opt_path != new_storage_path:
            delete_file(old_opt_path)

    try:
        mat.save()
    except Exception:
        if new_storage_path:
            delete_file(new_storage_path)
        if _wants_json():
            return jsonify({"ok": False, "error": "Failed to update metadata."}), 500
        flash("Failed to update study material metadata.", "danger")
        return redirect(request.referrer or url_for("studyhub.teacher_dashboard"))

    if old_storage_path and old_storage_path != new_storage_path:
        delete_file(old_storage_path)

    msg = f"Updated '{mat.title}'."
    if _wants_json():
        return jsonify({"ok": True, "message": msg, "material": mat.to_public_dict()})
    flash(msg, "success")
    return redirect(request.referrer or url_for("studyhub.teacher_dashboard"))


@studyhub_bp.route("/studyhub/teacher/materials/<material_id>/toggle-publish", methods=["POST"])
@login_required
def teacher_toggle_publish(material_id):
    mat = StudyMaterial.get_by_id(material_id)
    if not mat:
        if _wants_json():
            return jsonify({"ok": False, "error": "Material not found."}), 404
        abort(404)
    if not _can_manage_material(current_user, mat):
        if _wants_json():
            return jsonify({"ok": False, "error": "Unauthorized."}), 403
        abort(403)

    mat.is_published = not mat.is_published
    mat.save()
    state = "Published" if mat.is_published else "Unpublished (Draft)"
    if _wants_json():
        return jsonify({"ok": True, "is_published": mat.is_published, "state": state})
    flash(f"'{mat.title}' is now {state}.", "info")
    return redirect(request.referrer or url_for("studyhub.teacher_dashboard"))


@studyhub_bp.route("/studyhub/teacher/materials/<material_id>/delete", methods=["POST"])
@login_required
def teacher_delete(material_id):
    mat = StudyMaterial.get_by_id(material_id)
    if not mat:
        if _wants_json():
            return jsonify({"ok": False, "error": "Material not found."}), 404
        abort(404)
    if not _can_manage_material(current_user, mat):
        if _wants_json():
            return jsonify({"ok": False, "error": "You can only delete your own uploads."}), 403
        abort(403)

    title = mat.title
    storage_path = mat.file.get("storage_path", "")
    opt_path = mat.file.get("optimized_storage_path", "")
    bytes_freed = int(mat.file.get("file_size") or 0) + int(mat.file.get("optimized_file_size") or 0)
    del_paths = []
    if storage_path:
        ok_s, err_s = delete_file(storage_path)
        if not ok_s and "404" not in str(err_s).lower() and "not found" not in str(err_s).lower():
            if _wants_json():
                return jsonify({"ok": False, "error": err_s}), 502
            flash(err_s, "danger")
            return redirect(request.referrer or url_for("studyhub.teacher_dashboard"))
        del_paths.append(storage_path)
    if opt_path and opt_path != storage_path:
        delete_file(opt_path)
        del_paths.append(opt_path)
    get_db().studyhub_retention_logs.insert_one({
        "material_id": mat.id,
        "title": title,
        "subject_code": mat.subject_code,
        "uploaded_by": mat.uploaded_by,
        "deleted_paths": del_paths,
        "recovered_bytes": bytes_freed,
        "expired_at": mat.expires_at_utc,
        "deleted_at": datetime.now(timezone.utc),
    })
    mat.delete()
    return_borrowed_capacity_if_safe(mat.year_id)

    if _wants_json():
        return jsonify({"ok": True, "message": f"Deleted '{title}'."})
    flash(f"Deleted '{title}'.", "info")
    return redirect(request.referrer or url_for("studyhub.teacher_dashboard"))


# ---------------------------------------------------------------------------
# 3. ADMIN CONSOLE — FULL OVERSIGHT & SUBJECT MANAGEMENT
# ---------------------------------------------------------------------------

@studyhub_bp.route("/admin/studyhub")
@login_required
def admin_dashboard():
    if not getattr(current_user, "is_admin", False):
        abort(403)

    db = get_db()
    semester = request.args.get("semester", "").strip()
    subject_id = request.args.get("subject_id", "").strip()
    teacher_id = request.args.get("teacher_id", "").strip()
    category = request.args.get("category", "All").strip() or "All"
    status_filter = request.args.get("status", "all").strip().lower()
    search_q = request.args.get("q", "").strip()

    query = {}
    if semester and semester.isdigit():
        query["semester"] = int(semester)
    if subject_id:
        query["subject_id"] = subject_id
    if teacher_id:
        query["uploaded_by"] = teacher_id
    if category and category != "All":
        query["material_type"] = category
    if status_filter == "published":
        query["is_published"] = True
    elif status_filter == "draft":
        query["is_published"] = False

    docs = list(db.study_materials.find(query).sort("created_at", -1).limit(300))
    materials = []
    q_low = search_q.lower()
    for d in docs:
        m = StudyMaterial(d)
        if q_low:
            hay = " ".join([m.title, m.subject_name, m.subject_code, m.unit, m.uploader_name, m.material_type]).lower()
            if q_low not in hay:
                continue
        materials.append(m)

    subjects = _get_subjects(active_only=False)
    total_materials = db.study_materials.count_documents({})
    published_count = db.study_materials.count_documents({"is_published": True})
    draft_count = total_materials - published_count
    sb_cfg = get_supabase_config()

    # Collect teachers who have uploaded materials for the teacher filter dropdown
    uploader_ids = list({m.uploaded_by for m in [StudyMaterial(d) for d in db.study_materials.find({}, {"uploaded_by": 1, "uploader_name": 1})] if m.uploaded_by})
    uploaders = []
    if uploader_ids:
        from bson import ObjectId
        oids = []
        for uid in uploader_ids:
            try:
                oids.append(ObjectId(uid))
            except Exception:
                pass
        u_docs = list(db.users.find({"_id": {"$in": oids}}, {"name": 1, "email": 1})) if oids else []
        uploaders = [User(d) for d in u_docs]

    return render_template(
        "admin/studyhub.html",
        materials=materials,
        subjects=subjects,
        uploaders=uploaders,
        material_types=MATERIAL_TYPES,
        total_materials=total_materials,
        published_count=published_count,
        draft_count=draft_count,
        selected_semester=semester,
        selected_subject=subject_id,
        selected_teacher=teacher_id,
        selected_category=category,
        selected_status=status_filter,
        search_q=search_q,
        supabase_configured=sb_cfg["is_configured"],
        supabase_has_service_role=sb_cfg["has_service_role"],
        supabase_bucket=sb_cfg["bucket"],
        retention=get_retention_dashboard_stats(),
    )


@studyhub_bp.route("/admin/studyhub/retention/run", methods=["POST"])
@login_required
def admin_run_retention_cleanup():
    if not getattr(current_user, "is_admin", False):
        abort(403)
    res = run_expired_materials_cleanup()
    if res.get("skipped"):
        flash("Cleanup job is already running. Please try again in a moment.", "info")
    else:
        flash(
            f"Retention cleanup complete: {res['deleted']} deleted ({res['recovered_label']} recovered), "
            f"{res['failed']} failed, {res.get('notified_teachers', 0)} teacher alerts sent.",
            "success" if res["failed"] == 0 else "warning",
        )
    if _wants_json():
        return jsonify({"ok": True, **res})
    return redirect(url_for("studyhub.admin_dashboard"))


@studyhub_bp.route("/admin/studyhub/materials/<material_id>/extend", methods=["POST"])
@login_required
def admin_extend_retention(material_id):
    """Explicit Admin-only override to extend a material's retention period."""
    if not getattr(current_user, "is_admin", False):
        abort(403)
    mat = StudyMaterial.get_by_id(material_id)
    if not mat:
        abort(404)
    try:
        extra_months = max(1, min(12, int(request.form.get("months") or 1)))
    except (TypeError, ValueError):
        extra_months = 1
    from services.studyhub_retention import add_calendar_months
    base = mat.expires_at_utc or datetime.now(timezone.utc)
    if base < datetime.now(timezone.utc):
        base = datetime.now(timezone.utc)
    mat.expires_at = add_calendar_months(base, extra_months)
    mat.expiry_notified_at = None
    mat.save()
    flash(f"Extended '{mat.title}' expiration to {mat.expires_at_label}.", "success")
    return redirect(url_for("studyhub.admin_dashboard"))


@studyhub_bp.route("/admin/studyhub/subjects/create", methods=["POST"])
@login_required
def admin_create_subject():
    if not getattr(current_user, "is_admin", False):
        abort(403)
    name = (request.form.get("name") or "").strip()
    code = re.sub(r"[^A-Za-z0-9_-]", "", (request.form.get("code") or "").strip().upper())
    department = (request.form.get("department") or "CSE").strip() or "CSE"
    try:
        semester = int(request.form.get("semester") or 1)
    except (TypeError, ValueError):
        semester = 1
    year = str((semester + 1) // 2)

    if not name or not code:
        flash("Subject Name and Code are required.", "warning")
        return redirect(url_for("studyhub.admin_dashboard"))

    AcademicSubject({
        "name": name,
        "code": code,
        "semester": max(1, min(8, semester)),
        "year": year,
        "department": department,
        "is_active": True,
    }).save()
    _invalidate_subjects_cache()
    flash(f"Added subject '{name} ({code})' for Semester {semester}.", "success")
    return redirect(url_for("studyhub.admin_dashboard"))


@studyhub_bp.route("/admin/studyhub/subjects/<subject_id>/toggle", methods=["POST"])
@login_required
def admin_toggle_subject(subject_id):
    if not getattr(current_user, "is_admin", False):
        abort(403)
    subj = AcademicSubject.get_by_id(subject_id)
    if not subj:
        abort(404)
    subj.is_active = not subj.is_active
    subj.save()
    _invalidate_subjects_cache()
    flash(f"Subject '{subj.name}' is now {'Active' if subj.is_active else 'Inactive'}.", "info")
    return redirect(url_for("studyhub.admin_dashboard"))


# ---------------------------------------------------------------------------
# 4. ADMIN — TANX SMART STORAGE MANAGER
# ---------------------------------------------------------------------------

@studyhub_bp.route("/admin/studyhub/storage")
@login_required
def admin_storage_dashboard():
    if not getattr(current_user, "is_admin", False):
        abort(403)
    ensure_default_years()
    summary = get_pool_summary()
    teachers = get_all_teachers_storage_overview()
    retention = get_retention_dashboard_stats()
    providers = [p.health_check() for p in get_all_providers()]
    logs = list(get_db().storage_audit_logs.find({}).sort("created_at", -1).limit(40))
    return render_template(
        "admin/storage.html",
        summary=summary,
        teachers=teachers,
        retention=retention,
        providers=providers,
        logs=logs,
    )


@studyhub_bp.route("/admin/studyhub/storage/policy", methods=["POST"])
@login_required
def admin_update_storage_policy():
    if not getattr(current_user, "is_admin", False):
        abort(403)
    update_storage_policy({
        "total_pool_mb": request.form.get("total_pool_mb", 500),
        "safety_reserve_pct": request.form.get("safety_reserve_pct", 15),
        "shared_unallocated_target_pct": request.form.get("shared_unallocated_target_pct", 15),
        "min_year_alloc_pct": request.form.get("min_year_alloc_pct", 8),
        "max_year_alloc_pct": request.form.get("max_year_alloc_pct", 45),
        "default_teacher_quota_mb": request.form.get("default_teacher_quota_mb", 40),
        "default_teacher_max_files": request.form.get("default_teacher_max_files", 10),
        "auto_rebalance_enabled": request.form.get("auto_rebalance_enabled") == "on",
    }, actor_id=str(current_user.id))
    flash("Global Smart Storage policy updated.", "success")
    return redirect(url_for("studyhub.admin_storage_dashboard"))


@studyhub_bp.route("/admin/studyhub/storage/rebalance", methods=["POST"])
@login_required
def admin_trigger_rebalance():
    if not getattr(current_user, "is_admin", False):
        abort(403)
    res = rebalance_year_allocations(reason="admin_manual", actor_id=str(current_user.id), force=True)
    flash(f"Rebalanced {len(res.get('changes', []))} academic year allocation(s).", "success")
    return redirect(url_for("studyhub.admin_storage_dashboard"))


@studyhub_bp.route("/admin/studyhub/storage/reconcile", methods=["POST"])
@login_required
def admin_trigger_reconcile():
    if not getattr(current_user, "is_admin", False):
        abort(403)
    rep = reconcile_storage(actor_id=str(current_user.id))
    flash(
        f"Reconciliation complete: {len(rep['missing_in_storage'])} missing, "
        f"{len(rep['orphaned_in_storage'])} orphaned, {rep['released_abandoned_reservations']} stale reservations released.",
        "info",
    )
    return redirect(url_for("studyhub.admin_storage_dashboard"))


@studyhub_bp.route("/admin/studyhub/storage/years/save", methods=["POST"])
@login_required
def admin_save_storage_year():
    if not getattr(current_user, "is_admin", False):
        abort(403)
    db = get_db()
    year_id = (request.form.get("year_id") or "").strip().lower().replace(" ", "_")
    name = (request.form.get("name") or "").strip()
    try:
        year_num = max(1, int(request.form.get("year_number") or 1))
    except (TypeError, ValueError):
        year_num = 1
    if not year_id:
        year_id = f"year_{year_num}"
    if not name:
        flash("Year Name is required.", "warning")
        return redirect(url_for("studyhub.admin_storage_dashboard"))

    override_raw = (request.form.get("manual_override_mb") or "").strip()
    override_bytes = None
    if override_raw:
        try:
            summary = get_pool_summary()
            req_b = max(0, int(override_raw)) * 1024 * 1024
            if req_b > summary["usable_bytes"]:
                flash("Manual override cannot exceed global usable physical capacity.", "danger")
                return redirect(url_for("studyhub.admin_storage_dashboard"))
            override_bytes = req_b
        except ValueError:
            override_bytes = None

    now = datetime.now(timezone.utc)
    db.storage_academic_years.update_one(
        {"year_id": year_id},
        {
            "$set": {
                "name": name,
                "year_number": year_num,
                "is_active": request.form.get("is_active", "1") in ("1", "on", "true"),
                "is_archived": request.form.get("is_archived", "0") in ("1", "on", "true"),
                "manual_override_bytes": override_bytes,
                "updated_at": now,
            },
            "$setOnInsert": {
                "allocated_bytes": 0,
                "borrowed_bytes": 0,
                "lent_bytes": 0,
                "assigned_teacher_ids": [],
                "created_at": now,
            },
        },
        upsert=True,
    )
    flash(f"Saved academic year '{name}' ({year_id}).", "success")
    return redirect(url_for("studyhub.admin_storage_dashboard"))


@studyhub_bp.route("/admin/studyhub/storage/teachers/<teacher_id>/quota", methods=["POST"])
@login_required
def admin_override_teacher_quota(teacher_id):
    if not getattr(current_user, "is_admin", False):
        abort(403)
    try:
        max_mb = max(1, int(request.form.get("max_mb") or 40))
        max_files = max(1, int(request.form.get("max_files") or 10))
    except (TypeError, ValueError):
        flash("Invalid quota values.", "warning")
        return redirect(url_for("studyhub.admin_storage_dashboard"))
    get_db().storage_teacher_quotas.update_one(
        {"teacher_id": str(teacher_id)},
        {"$set": {"max_bytes": max_mb * 1024 * 1024, "max_files": max_files, "updated_by": str(current_user.id), "updated_at": datetime.now(timezone.utc)}},
        upsert=True,
    )
    flash(f"Updated teacher quota override to {max_mb} MB / {max_files} files.", "success")
    return redirect(url_for("studyhub.admin_storage_dashboard"))
