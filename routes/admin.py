"""
SkillSwap Campus — Master Administration Suite
Comprehensive administrative dashboard, user control, profile management,
password reset, database inspection, and dynamic system settings.
"""

import os
import sys
import re
import platform
import logging
import json
import threading
from datetime import datetime, timezone
from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    jsonify,
    current_app
)
from flask_login import login_user, logout_user, login_required, current_user
from bson import ObjectId
from models.test_series import (
    Question,
    TestDefinition,
    TestPack,
    TestAttempt,
    UserEntitlement
)
from models import (
    get_db,
    User,
    Skill,
    Connection,
    SwapRequest,
    Session,
    Message,
    PlatformSettings,
    Course,
    Assignment,
    Enrollment,
    Submission,
    Review,
    Certificate,
    slugify,
    extract_youtube_id
)
from models.mongo import _to_obj_id, normalize_assigned_year
from models.roadmap import RoadmapCashback
from config import Config
from services.payment_service import grant_student_access, revoke_student_access

logger = logging.getLogger(__name__)

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


# ==============================================================================
# Security & Access Control
# ==============================================================================

@admin_bp.before_request
def require_admin():
    """Restricts entire /admin suite to verified administrators and faculty teachers."""
    # Allow public access to dedicated admin/teacher login route
    if request.endpoint == "admin.admin_login":
        return

    if not current_user.is_authenticated:
        flash("Please log in with administrator or teacher credentials to access the Portal.", "warning")
        return redirect(url_for("admin.admin_login", next=request.url))

    is_adm = getattr(current_user, "is_admin", False)
    is_tch = getattr(current_user, "is_teacher", False)

    if not (is_adm or is_tch):
        flash("Access Denied: Teacher or Administrator privileges required.", "danger")
        return redirect(url_for("learning.courses_list"))

    # Protect financial, platform settings, and user deletion from standard teachers
    admin_only_endpoints = {
        "admin.user_delete", "admin.user_toggle_ban", "admin.user_reset_password",
        "admin.payments_list", "admin.payment_approve", "admin.payment_reject",
        "admin.payment_delete", "admin.cashback_process", "admin.cashback_reject",
        "admin.settings_page", "admin.teachers_assign", "admin.teachers_remove",
        "admin.hods_assign", "admin.hods_remove", "admin.user_toggle_teacher",
        "admin.ambassadors_admin", "admin.ambassador_payout", "admin.payments_purge_test_records"
    }
    if request.endpoint in admin_only_endpoints and not is_adm:
        flash("Access Denied: Super Administrator privileges required for financial & system settings.", "danger")
        return redirect(url_for("admin.courses_list"))


# ==============================================================================
# Dedicated Admin & Faculty Authentication
# ==============================================================================

@admin_bp.route("/login", methods=["GET", "POST"])
def admin_login():
    """Dedicated high-security login portal for SkillRock Administrators and Faculty Teachers."""
    if current_user.is_authenticated and (getattr(current_user, "is_admin", False) or getattr(current_user, "is_teacher", False)):
        return redirect(url_for("admin.admin_dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not email or not password:
            flash("Please enter both email and password.", "danger")
            return render_template("admin/admin_login.html", email=email)

        user = User.get_by_email(email)
        if not user or not user.check_password(password):
            flash("Invalid credentials. Access denied.", "danger")
            return render_template("admin/admin_login.html", email=email)

        if not (user.is_admin or user.is_teacher):
            flash("This account does not have teacher or administrator privileges.", "danger")
            return render_template("admin/admin_login.html", email=email)

        login_user(user, remember=True)
        role_label = "Administrator" if user.is_admin else "Faculty Teacher"
        flash(f"Welcome to SkillRock Management Suite, {user.name} ({role_label})!", "success")

        next_url = request.args.get("next")
        if not next_url or any(x in str(next_url).lower() for x in ["login", "register"]):
            next_url = url_for("admin.admin_dashboard")
        return redirect(next_url)

    return render_template("admin/admin_login.html")


# ==============================================================================
# 1. Main Dashboard & System Overview
# ==============================================================================

@admin_bp.route("/")
@admin_bp.route("/dashboard")
def admin_dashboard():
    """Executive dashboard with real-time telemetry, user stats, and health metrics."""
    db = get_db()

    # Core Metrics
    total_users = User.count()
    total_students = User.count({"role": {"$ne": "admin"}})
    total_admins = User.count({"role": "admin"})
    banned_users = User.count({"is_banned": True})

    total_connections = Connection.count()
    total_requests = SwapRequest.count()
    total_skills = Skill.count()
    total_messages = Message.count()
    total_sessions = Session.count()

    # Database Telemetry
    db_status = "Connected"
    db_name = db.name
    ping_latency_ms = 0
    try:
        start_t = datetime.now()
        db.command("ping")
        ping_latency_ms = round((datetime.now() - start_t).total_seconds() * 1000, 1)
    except Exception as e:
        db_status = f"Degraded ({e})"

    # AI Configuration Status
    gemini_keys_configured = 0
    for i in range(1, 11):
        suffix = f"_{i}" if i > 1 else ""
        if os.getenv(f"GEMINI_API_KEY{suffix}"):
            gemini_keys_configured += 1

    # Recent Registrations
    recent_users = User.find_all(limit=8)

    # Recent Messages
    recent_messages_raw = list(db.messages.find().sort("created_at", -1).limit(6))
    msg_user_ids = []
    for m in recent_messages_raw:
        if m.get("sender_id"):
            msg_user_ids.append(m.get("sender_id"))
        if m.get("receiver_id"):
            msg_user_ids.append(m.get("receiver_id"))
    msg_user_map = User.get_by_ids(msg_user_ids, projection={"name": 1})

    recent_messages = []
    for m in recent_messages_raw:
        sender = msg_user_map.get(str(m.get("sender_id") or ""))
        receiver = msg_user_map.get(str(m.get("receiver_id") or ""))
        recent_messages.append({
            "id": str(m.get("_id")),
            "sender_name": sender.name if sender else "Unknown Student",
            "receiver_name": receiver.name if receiver else "Unknown Student",
            "content": m.get("content", ""),
            "created_at": m.get("created_at")
        })

    # System Environment
    sys_info = {
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "db_name": db_name,
        "db_status": db_status,
        "ping_latency_ms": ping_latency_ms,
        "gemini_keys_count": max(1, gemini_keys_configured),
        "google_oauth": bool(os.getenv("GOOGLE_CLIENT_ID")),
    }

    settings = PlatformSettings.get_settings()

    return render_template(
        "admin/dashboard.html",
        total_users=total_users,
        total_students=total_students,
        total_admins=total_admins,
        banned_users=banned_users,
        total_connections=total_connections,
        total_requests=total_requests,
        total_skills=total_skills,
        total_messages=total_messages,
        total_sessions=total_sessions,
        sys_info=sys_info,
        recent_users=recent_users,
        recent_messages=recent_messages,
        settings=settings
    )


# ==============================================================================
# 2. Comprehensive User Management
# ==============================================================================

@admin_bp.route("/users")
def users_list():
    """Interactive table listing all users with search, filtering, and quick actions."""
    db = get_db()
    q = request.args.get("q", "").strip()
    role_filter = request.args.get("role", "all")
    status_filter = request.args.get("status", "all")

    mongo_query = {}
    and_clauses = []

    if q:
        safe_q = re.escape(q)
        and_clauses.append({
            "$or": [
                {"name": {"$regex": safe_q, "$options": "i"}},
                {"email": {"$regex": safe_q, "$options": "i"}},
                {"college": {"$regex": safe_q, "$options": "i"}},
                {"branch": {"$regex": safe_q, "$options": "i"}},
            ]
        })

    if role_filter in ["student", "teacher", "hod", "admin"]:
        if role_filter == "admin":
            and_clauses.append({
                "$or": [
                    {"role": "admin"},
                    {"is_admin": True},
                    {"email": "palt51419@gmail.com"}
                ]
            })
        elif role_filter == "hod":
            and_clauses.append({
                "$or": [
                    {"role": "hod"},
                    {"is_hod": True}
                ]
            })
        elif role_filter == "teacher":
            and_clauses.append({
                "$or": [
                    {"role": "teacher"},
                    {"is_teacher": True}
                ]
            })
        else:
            and_clauses.append({
                "role": {"$nin": ["admin", "teacher", "hod"]},
                "is_admin": {"$ne": True},
                "is_teacher": {"$ne": True},
                "is_hod": {"$ne": True},
                "email": {"$ne": "palt51419@gmail.com"}
            })

    if and_clauses:
        mongo_query["$and"] = and_clauses

    if status_filter == "banned":
        mongo_query["is_banned"] = True
    elif status_filter == "active":
        mongo_query["is_banned"] = {"$ne": True}

    try:
        page = max(1, int(request.args.get("page", 1) or 1))
    except Exception:
        page = 1
    per_page = 50
    skip = (page - 1) * per_page

    total_users_count = db.users.count_documents(mongo_query)
    total_pages = max(1, (total_users_count + per_page - 1) // per_page)

    users_cursor = db.users.find(mongo_query).sort("created_at", -1).skip(skip).limit(per_page)
    users = [User(doc) for doc in users_cursor]

    # Batch fetch enrollments and connections in 2 fast queries instead of 200+ network round-trips
    user_ids = [str(u.id) for u in users if getattr(u, "id", None)]
    user_obj_ids = [getattr(u, "_id", None) for u in users if getattr(u, "_id", None)]
    match_ids = list(set(user_ids + [str(oid) for oid in user_obj_ids if oid]))

    enrollments_by_user = {}
    conn_counts_by_user = {}

    if match_ids:
        try:
            enrollment_docs = list(db.enrollments.find({"user_id": {"$in": match_ids}}))
            for ed in enrollment_docs:
                uid_str = str(ed.get("user_id", ""))
                if uid_str not in enrollments_by_user:
                    enrollments_by_user[uid_str] = []
                enrollments_by_user[uid_str].append(ed)
        except Exception as e_enr:
            logger.warning(f"Batch enrollments fetch error: {e_enr}")

        try:
            conn_docs = list(db.connections.find({
                "$or": [
                    {"user1_id": {"$in": match_ids}},
                    {"user2_id": {"$in": match_ids}}
                ]
            }))
            for cd in conn_docs:
                u1 = str(cd.get("user1_id", ""))
                u2 = str(cd.get("user2_id", ""))
                conn_counts_by_user[u1] = conn_counts_by_user.get(u1, 0) + 1
                conn_counts_by_user[u2] = conn_counts_by_user.get(u2, 0) + 1
        except Exception as e_conn:
            logger.warning(f"Batch connections fetch error: {e_conn}")

    # Enriched users assembled in memory in < 1 millisecond
    enriched_users = []
    for u in users:
        uid_str = str(u.id)
        oid_str = str(getattr(u, "_id", ""))
        conn_count = conn_counts_by_user.get(uid_str, 0) or conn_counts_by_user.get(oid_str, 0)

        has_local_password = bool(getattr(u, "password_hash", None))
        has_google = bool(getattr(u, "google_id", None) or getattr(u, "google_access_token", None))

        u_enrollments = enrollments_by_user.get(uid_str, []) or enrollments_by_user.get(oid_str, [])
        enrolled_count = len(u_enrollments)
        if enrolled_count > 0:
            prog_vals = []
            for e in u_enrollments:
                try:
                    prog_vals.append(float(e.get("watch_percent", 0) or 0))
                except Exception:
                    prog_vals.append(0.0)
            avg_progress = round(sum(prog_vals) / enrolled_count) if prog_vals else 0
        else:
            avg_progress = 0

        enriched_users.append({
            "user": u,
            "connections_count": conn_count,
            "has_local_password": has_local_password,
            "has_google": has_google,
            "enrolled_courses_count": enrolled_count,
            "overall_progress": avg_progress
        })

    return render_template(
        "admin/users.html",
        users=enriched_users,
        q=q,
        role_filter=role_filter,
        status_filter=status_filter,
        page=page,
        total_pages=total_pages,
        total_count=total_users_count
    )


@admin_bp.route("/users/<user_id>")
def user_detail(user_id):
    """Full 360-degree user profile inspector with security metadata and activity logs."""
    user = User.get_by_id(user_id)
    if not user:
        flash("User not found.", "danger")
        return redirect(url_for("admin.users_list"))

    db = get_db()
    uid = str(user.id)

    # Connections & Recent Messages (batched user lookup)
    conn_docs = list(db.connections.find({"$or": [{"user1_id": uid}, {"user2_id": uid}]}).limit(20))
    message_docs = list(db.messages.find(
        {"$or": [{"sender_id": uid}, {"receiver_id": uid}]}
    ).sort("created_at", -1).limit(25))

    peer_ids = []
    for c in conn_docs:
        peer_ids.append(c["user2_id"] if c["user1_id"] == uid else c["user1_id"])
    for m in message_docs:
        peer_ids.append(m["receiver_id"] if m["sender_id"] == uid else m["sender_id"])
    peer_map = User.get_by_ids(peer_ids)

    connections = []
    for c in conn_docs:
        partner_id = c["user2_id"] if c["user1_id"] == uid else c["user1_id"]
        partner = peer_map.get(str(partner_id))
        connections.append({
            "id": str(c["_id"]),
            "partner": partner,
            "created_at": c.get("created_at")
        })

    messages = []
    for m in message_docs:
        other_id = m["receiver_id"] if m["sender_id"] == uid else m["sender_id"]
        other = peer_map.get(str(other_id))
        messages.append({
            "id": str(m["_id"]),
            "is_outgoing": m["sender_id"] == uid,
            "partner_name": other.name if other else "Unknown Student",
            "content": m.get("content", ""),
            "created_at": m.get("created_at"),
            "is_read": m.get("is_read", False)
        })

    # Security Metadata
    password_hash = user.password_hash or ""
    hash_algorithm = "None"
    hash_preview = "No local password set"
    if password_hash:
        parts = password_hash.split("$")
        hash_algorithm = parts[0] if parts else "pbkdf2 / scrypt"
        hash_preview = f"{parts[0]}$...${password_hash[-8:]}" if len(parts) >= 2 else f"Hash length {len(password_hash)}"

    # Enrolled Courses & Academic Progress Tracking
    enrollment_docs = list(db.enrollments.find({"user_id": uid}).sort("created_at", -1))
    enrollments_data = []
    for ed in enrollment_docs:
        cid = ed.get("course_id")
        course = Course.get_by_id(cid) or Course.get_by_slug(cid)
        c_title = course.title if course else f"Course #{cid}"
        c_slug = course.slug if course else cid

        try:
            watch_secs = int(float(ed.get("watch_seconds", 0) or 0))
        except Exception:
            watch_secs = 0
        mins = watch_secs // 60
        secs = watch_secs % 60
        formatted_watch_time = f"{mins:02d}:{secs:02d}"

        try:
            duration_secs = int(float(ed.get("video_duration", 0) or 0))
        except Exception:
            duration_secs = 0
        d_mins = duration_secs // 60
        d_secs = duration_secs % 60
        formatted_duration = f"{d_mins:02d}:{d_secs:02d}" if duration_secs > 0 else (course.estimated_duration if course else "N/A")

        # Capstone project submission & review
        submission = db.submissions.find_one({"user_id": uid, "course_id": str(cid)})
        if not submission:
            course_assignments = list(db.assignments.find({"course_id": str(cid)}))
            assign_ids = [str(a["_id"]) for a in course_assignments]
            if assign_ids:
                submission = db.submissions.find_one({"user_id": uid, "assignment_id": {"$in": assign_ids}})
        if not submission:
            submission = db.submissions.find_one({"user_id": uid})

        capstone_status = "Not Submitted"
        capstone_score = None
        capstone_feedback = None
        if submission:
            raw_status = submission.get("status", "submitted")
            capstone_status = raw_status.title() if isinstance(raw_status, str) else "Submitted"
            review = db.reviews.find_one({"submission_id": str(submission["_id"])})
            if review:
                capstone_score = review.get("total_score")
                capstone_feedback = review.get("feedback")

        # Issued Certificate details
        cert_doc = db.certificates.find_one({"user_id": uid, "course_id": str(cid)})
        if not cert_doc:
            cert_doc = db.certificates.find_one({"user_id": uid})

        cert_data = None
        if cert_doc:
            cert_data = {
                "certificate_id": cert_doc.get("certificate_id"),
                "issued_at": cert_doc.get("issued_at") or cert_doc.get("created_at"),
                "verification_hash": cert_doc.get("verification_hash")
            }

        enrollments_data.append({
            "course": course,
            "course_title": c_title,
            "course_slug": c_slug,
            "enrolled_at": ed.get("created_at"),
            "status": ed.get("status", "enrolled"),
            "watch_percent": int(ed.get("watch_percent", 0) or 0),
            "video_completed": bool(ed.get("video_completed", False)),
            "watch_seconds": watch_secs,
            "formatted_watch_time": formatted_watch_time,
            "formatted_duration": formatted_duration,
            "capstone_status": capstone_status,
            "capstone_score": capstone_score,
            "capstone_feedback": capstone_feedback,
            "certificate": cert_data
        })

    return render_template(
        "admin/user_detail.html",
        target_user=user,
        connections=connections,
        messages=messages,
        hash_algorithm=hash_algorithm,
        hash_preview=hash_preview,
        enrollments_data=enrollments_data
    )


@admin_bp.route("/users/<user_id>/edit", methods=["POST"])
def user_edit(user_id):
    """Admin modification of any user's profile attributes directly from dashboard."""
    user = User.get_by_id(user_id)
    if not user:
        flash("User not found.", "danger")
        return redirect(url_for("admin.users_list"))

    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    college = request.form.get("college", "").strip()
    branch = request.form.get("branch", "").strip()
    year = request.form.get("year", "").strip()
    bio = request.form.get("bio", "").strip()
    role = request.form.get("role", "student")
    xp_val = request.form.get("xp", "").strip()

    if not name or not email:
        flash("Name and email are mandatory fields.", "danger")
        return redirect(url_for("admin.user_detail", user_id=user_id))

    # Check email duplicate if changed
    if email != user.email:
        existing = User.get_by_email(email)
        if existing and str(existing.id) != str(user.id):
            flash("Another user is already registered with this email address.", "danger")
            return redirect(url_for("admin.user_detail", user_id=user_id))

    user.name = name
    user.email = email
    user.college = college
    user.branch = branch
    user.year = year
    user.bio = bio
    user.role = role
    raw_assigned_year = request.form.get("assigned_year", "").strip()
    db = get_db()
    now = datetime.now(timezone.utc)
    if role == "hod":
        assigned_year = normalize_assigned_year(raw_assigned_year, default="all")
        if assigned_year is None:
            flash("Invalid Assigned Year selected.", "danger")
            return redirect(url_for("admin.user_detail", user_id=user_id))
        user._data["is_teacher"] = True
        user._data["is_hod"] = True
        user.assigned_year = assigned_year
        user._data["assigned_year"] = assigned_year
        hod_dept = request.form.get("hod_department", "").strip() or user.hod_department or user.branch or "All"
        hod_col = request.form.get("hod_college", "").strip() or user.hod_college or user.college or "All"
        user.hod_department = hod_dept
        user.hod_college = hod_col
        db.authorized_teachers.update_one(
            {"email": user.email},
            {"$set": {
                "email": user.email,
                "title": user._data.get("teacher_title") or f"HOD ({hod_dept})",
                "is_hod": True,
                "assigned_year": assigned_year,
                "hod_department": hod_dept,
                "hod_college": hod_col,
                "appointed_by": getattr(current_user, "email", "admin"),
                "updated_at": now
            }, "$setOnInsert": {"created_at": now}},
            upsert=True
        )
    elif role == "teacher":
        assigned_year = normalize_assigned_year(raw_assigned_year, default="all")
        if assigned_year is None:
            flash("Invalid Assigned Year selected.", "danger")
            return redirect(url_for("admin.user_detail", user_id=user_id))
        user._data["is_teacher"] = True
        user._data["is_hod"] = False
        user.assigned_year = assigned_year
        user._data["assigned_year"] = assigned_year
        db.authorized_teachers.update_one(
            {"email": user.email},
            {"$set": {
                "email": user.email,
                "title": user._data.get("teacher_title", "Faculty Instructor"),
                "is_hod": False,
                "assigned_year": assigned_year,
                "appointed_by": getattr(current_user, "email", "admin"),
                "updated_at": now
            }, "$setOnInsert": {"created_at": now}},
            upsert=True
        )
    elif role == "student":
        user._data["is_teacher"] = False
        user._data["is_hod"] = False
        user._data["is_admin"] = False
        user.assigned_year = ""
        user._data["assigned_year"] = ""
        db.authorized_teachers.delete_one({"email": user.email})
    elif role == "admin":
        user._data["is_admin"] = True
        user._data["is_teacher"] = True
        user.assigned_year = "all"
        user._data["assigned_year"] = "all"

    try:
        user.xp = int(xp_val) if xp_val else user.xp
    except ValueError:
        pass

    user.save()
    flash(f"Successfully updated profile for {user.name} ({user.email}).", "success")
    return redirect(url_for("admin.user_detail", user_id=user_id))


@admin_bp.route("/users/<user_id>/reset_password", methods=["POST"])
def user_reset_password(user_id):
    """Instantly overwrite or set a new password for any user directly from the admin panel."""
    user = User.get_by_id(user_id)
    if not user:
        flash("User not found.", "danger")
        return redirect(url_for("admin.users_list"))

    new_password = request.form.get("new_password", "").strip()
    if not new_password or len(new_password) < 6:
        flash("New password must be at least 6 characters long.", "danger")
        return redirect(url_for("admin.user_detail", user_id=user_id))

    user.set_password(new_password)
    user.save()

    flash(f"Password for {user.name} ({user.email}) has been successfully updated to the new value.", "success")
    return redirect(url_for("admin.user_detail", user_id=user_id))


@admin_bp.route("/users/<user_id>/toggle_ban", methods=["POST"])
def user_toggle_ban(user_id):
    """Toggles account suspension / ban for a user."""
    user = User.get_by_id(user_id)
    if not user:
        flash("User not found.", "danger")
        return redirect(url_for("admin.users_list"))

    # Protect the Super Admin account
    if user.email.lower() == "palt51419@gmail.com":
        flash("Cannot suspend the Super Administrator account.", "danger")
        return redirect(url_for("admin.user_detail", user_id=user_id))

    reason = request.form.get("ban_reason", "").strip() or "Violation of campus conduct and safety guidelines."

    if user.is_banned:
        user.is_banned = False
        user.ban_reason = ""
        user.save()
        flash(f"Account for {user.name} has been reinstated and unbanned.", "success")
    else:
        user.is_banned = True
        user.ban_reason = reason
        user.save()
        flash(f"Account for {user.name} has been suspended ({reason}).", "warning")

    return redirect(url_for("admin.user_detail", user_id=user_id))


@admin_bp.route("/users/<user_id>/delete", methods=["POST"])
def user_delete(user_id):
    """Permanently purges a user and all related records from the platform."""
    user = User.get_by_id(user_id)
    if not user:
        flash("User not found.", "danger")
        return redirect(url_for("admin.users_list"))

    if user.email.lower() == "palt51419@gmail.com":
        flash("Security Protection: The Super Admin account cannot be deleted.", "danger")
        return redirect(url_for("admin.user_detail", user_id=user_id))

    name = user.name
    email = user.email
    User.delete_cascading(user_id)

    flash(f"User {name} ({email}) and all their connections, messages, and swap requests were permanently deleted.", "success")
    return redirect(url_for("admin.users_list"))


# ==============================================================================
# 3. Global Skills Catalog Management
# ==============================================================================

@admin_bp.route("/skills")
def skills_list():
    """View and manage all skills in the platform's global directory."""
    db = get_db()
    skills = Skill.find_all()

    # Calculate statistics for each skill
    enriched = []
    for s in skills:
        teachers_count = db.users.count_documents({"teaching_skills.name": {"$regex": f"^{s.name}$", "$options": "i"}})
        learners_count = db.users.count_documents({"learning_skills.name": {"$regex": f"^{s.name}$", "$options": "i"}})
        enriched.append({
            "skill": s,
            "teachers_count": teachers_count,
            "learners_count": learners_count
        })

    return render_template("admin/skills.html", skills=enriched, total_count=len(enriched))


@admin_bp.route("/skills/add", methods=["POST"])
def skill_add():
    """Adds a new skill to the platform catalog without needing code edits."""
    name = request.form.get("name", "").strip()
    category = request.form.get("category", "General").strip()

    if not name:
        flash("Skill name is required.", "danger")
        return redirect(url_for("admin.skills_list"))

    existing = Skill.get_by_name(name)
    if existing:
        flash(f"The skill '{name}' already exists in the catalog.", "warning")
        return redirect(url_for("admin.skills_list"))

    Skill.create(name=name, category=category)
    flash(f"Successfully added '{name}' to the skills directory.", "success")
    return redirect(url_for("admin.skills_list"))


@admin_bp.route("/skills/<skill_id>/edit", methods=["POST"])
def skill_edit(skill_id):
    """Modifies an existing skill's name or category."""
    skill = Skill.get_by_id(skill_id)
    if not skill:
        flash("Skill not found.", "danger")
        return redirect(url_for("admin.skills_list"))

    name = request.form.get("name", "").strip()
    category = request.form.get("category", "General").strip()

    if not name:
        flash("Skill name cannot be empty.", "danger")
        return redirect(url_for("admin.skills_list"))

    db = get_db()
    db.skills.update_one({"_id": ObjectId(skill_id)}, {"$set": {"name": name, "category": category}})

    flash(f"Skill '{name}' updated successfully.", "success")
    return redirect(url_for("admin.skills_list"))


@admin_bp.route("/skills/<skill_id>/delete", methods=["POST"])
def skill_delete(skill_id):
    """Deletes a skill from the platform catalog."""
    db = get_db()
    db.skills.delete_one({"_id": ObjectId(skill_id)})
    flash("Skill removed from catalog.", "success")
    return redirect(url_for("admin.skills_list"))


# ==============================================================================
# 4. Connections & Network Moderation
# ==============================================================================

@admin_bp.route("/connections")
def connections_list():
    """Lists all active student-to-student connections with moderation tools."""
    db = get_db()
    conn_docs = list(db.connections.find().sort("created_at", -1).limit(100))

    conn_user_ids = []
    for c in conn_docs:
        if c.get("user1_id"):
            conn_user_ids.append(c.get("user1_id"))
        if c.get("user2_id"):
            conn_user_ids.append(c.get("user2_id"))
    conn_user_map = User.get_by_ids(
        conn_user_ids,
        projection={"name": 1, "email": 1, "avatar_seed": 1, "google_picture": 1},
    )

    connections = []
    for c in conn_docs:
        u1 = conn_user_map.get(str(c.get("user1_id") or ""))
        u2 = conn_user_map.get(str(c.get("user2_id") or ""))
        connections.append({
            "id": str(c["_id"]),
            "user1": u1,
            "user2": u2,
            "created_at": c.get("created_at")
        })

    return render_template("admin/connections.html", connections=connections, total_count=len(connections))


@admin_bp.route("/connections/<conn_id>/delete", methods=["POST"])
def connection_delete(conn_id):
    """Breaks / severs an unwanted or reported connection between two users."""
    db = get_db()
    db.connections.delete_one({"_id": ObjectId(conn_id)})
    flash("Connection was severed successfully.", "success")
    return redirect(url_for("admin.connections_list"))


# ==============================================================================
# 5. Direct Messages Moderation Log
# ==============================================================================

@admin_bp.route("/messages")
def messages_list():
    """Inspects recent platform chat messages for harassment or policy violation."""
    db = get_db()
    msg_docs = list(db.messages.find().sort("created_at", -1).limit(100))

    msg_user_ids = []
    for m in msg_docs:
        if m.get("sender_id"):
            msg_user_ids.append(m.get("sender_id"))
        if m.get("receiver_id"):
            msg_user_ids.append(m.get("receiver_id"))
    msg_user_map = User.get_by_ids(msg_user_ids, projection={"name": 1, "email": 1})

    messages = []
    for m in msg_docs:
        sender = msg_user_map.get(str(m.get("sender_id") or ""))
        receiver = msg_user_map.get(str(m.get("receiver_id") or ""))
        messages.append({
            "id": str(m["_id"]),
            "sender": sender,
            "receiver": receiver,
            "content": m.get("content", ""),
            "created_at": m.get("created_at"),
            "is_read": m.get("is_read", False)
        })

    return render_template("admin/messages.html", messages=messages, total_count=len(messages))


@admin_bp.route("/messages/<msg_id>/delete", methods=["POST"])
def message_delete(msg_id):
    """Deletes an inappropriate message from the database."""
    db = get_db()
    db.messages.delete_one({"_id": ObjectId(msg_id)})
    flash("Message permanently removed from chat history.", "success")
    return redirect(url_for("admin.messages_list"))


# ==============================================================================
# 6. Dynamic System Settings (No Code Change Required)
# ==============================================================================

@admin_bp.route("/settings", methods=["GET", "POST"])
def settings_page():
    """View and update live platform settings directly in MongoDB."""
    if request.method == "POST":
        announcement_enabled = request.form.get("announcement_enabled") == "on"
        announcement_text = request.form.get("announcement_text", "").strip()
        allow_registrations = request.form.get("allow_registrations") == "on"
        maintenance_mode = request.form.get("maintenance_mode") == "on"
        welcome_xp = int(request.form.get("welcome_xp", 50))
        contact_email = request.form.get("contact_email", "Palt51419@gmail.com").strip()

        PlatformSettings.update_settings({
            "announcement_enabled": announcement_enabled,
            "announcement_text": announcement_text,
            "allow_registrations": allow_registrations,
            "maintenance_mode": maintenance_mode,
            "welcome_xp": welcome_xp,
            "contact_email": contact_email
        })

        flash("Platform settings saved and applied live across the application!", "success")
        return redirect(url_for("admin.settings_page"))

    current_settings = PlatformSettings.get_settings()
    return render_template("admin/settings.html", settings=current_settings)


# ==============================================================================
# 7. Course Management & Curriculum Administration
# ==============================================================================

@admin_bp.route("/courses")
def courses_list():
    """Admin Course Directory: Manage, edit, publish/draft courses and assignments."""
    db = get_db()
    courses = Course.find_all(sort=[("created_at", -1)])
    total_courses = len(courses)
    published_count = len([c for c in courses if c.is_published])
    total_enrollments = db.enrollments.count_documents({})
    total_certificates = db.certificates.count_documents({})

    return render_template(
        "admin/courses.html",
        courses=courses,
        total_courses=total_courses,
        published_count=published_count,
        total_enrollments=total_enrollments,
        total_certificates=total_certificates
    )


@admin_bp.route("/courses/new", methods=["GET", "POST"])
def course_new():
    """Create a new course with an accompanying practical project assignment."""
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        category = request.form.get("category", "Programming").strip()
        difficulty = request.form.get("difficulty", "Beginner").strip()
        duration = request.form.get("estimated_duration", "10 Hours").strip()
        instructor = request.form.get("instructor", "").strip()
        youtube_url = request.form.get("youtube_url", "").strip()
        intro_youtube_url = request.form.get("intro_youtube_url", "").strip()
        lessons_json_raw = request.form.get("lessons_json", "").strip()
        lessons_list = []
        if lessons_json_raw:
            try:
                parsed_lessons = json.loads(lessons_json_raw)
                if isinstance(parsed_lessons, list):
                    lessons_list = Course._normalize_lessons(parsed_lessons)
            except Exception as e_les:
                logger.warning(f"Error parsing lessons_json in course_new: {e_les}")
        if not youtube_url and lessons_list:
            youtube_url = lessons_list[0].get("youtube_url", "")
        thumbnail_url = request.form.get("thumbnail_url", "").strip()
        description = request.form.get("description", "").strip()
        raw_objectives = request.form.get("learning_objectives", "").strip()
        is_published = request.form.get("is_published") == "on"

        # Assignment details
        assignment_title = request.form.get("assignment_title", f"{title} — Final Project").strip()
        problem_statement = request.form.get("problem_statement", "").strip()
        raw_required = request.form.get("required_features", "").strip()
        raw_optional = request.form.get("optional_features", "").strip()
        tech_requirements = request.form.get("tech_requirements", "").strip()
        is_deployment_required = request.form.get("is_deployment_required") == "on"

        if not title or not youtube_url:
            flash("Please provide at least a course title and YouTube URL.", "danger")
            return render_template("admin/course_edit.html", course=None, assignment=None)

        objectives = [line.strip() for line in raw_objectives.splitlines() if line.strip()]
        required_features = [line.strip() for line in raw_required.splitlines() if line.strip()]
        optional_features = [line.strip() for line in raw_optional.splitlines() if line.strip()]

        pricing_type = request.form.get("pricing_type", "free").strip().lower()
        is_paid = (pricing_type == "paid")
        price = 0.0
        if is_paid:
            try:
                price = float(request.form.get("price", 0))
            except (ValueError, TypeError):
                price = 0.0
            if price < 1:
                flash("Paid courses must have a valid price of at least ₹1.", "danger")
                return render_template("admin/course_edit.html", course=None, assignment=None)
        else:
            is_paid = False
            price = 0.0

        course = Course({
            "title": title,
            "category": category,
            "difficulty": difficulty,
            "estimated_duration": duration,
            "instructor": instructor or "Curated Instructor",
            "youtube_url": youtube_url,
            "intro_youtube_url": intro_youtube_url,
            "lessons": lessons_list,
            "thumbnail_url": thumbnail_url,
            "description": description,
            "learning_objectives": objectives,
            "is_paid": is_paid,
            "price": price,
            "is_published": is_published,
            "created_at": datetime.now(timezone.utc)
        })
        course.save()

        evaluation_type = request.form.get("evaluation_type", "project_based").strip()
        try:
            passing_score = int(request.form.get("passing_score", 70))
        except (ValueError, TypeError):
            passing_score = 70

        quiz_json_raw = request.form.get("quiz_json", "").strip()
        quiz_data = {}
        if quiz_json_raw:
            try:
                quiz_data = json.loads(quiz_json_raw)
            except Exception as e:
                logger.warning(f"Error parsing quiz_json in course_new: {e}")

        if evaluation_type == "quiz_based":
            is_deployment_required = False

        assignment = Assignment({
            "course_id": str(course.id),
            "title": assignment_title,
            "short_description": f"Assessment quiz for {title}." if evaluation_type == "quiz_based" else f"Build and submit a functional project for {title}.",
            "problem_statement": problem_statement or (f"Complete the assessment to demonstrate understanding of {title}." if evaluation_type == "quiz_based" else f"Demonstrate practical competence in {title} by building a complete working application."),
            "required_features": required_features if evaluation_type != "quiz_based" else [],
            "optional_features": optional_features,
            "tech_requirements": tech_requirements,
            "evaluation_type": evaluation_type,
            "passing_score": passing_score,
            "is_deployment_required": is_deployment_required,
            "quiz_data": quiz_data,
            "is_published": True,
            "created_at": datetime.now(timezone.utc)
        })
        assignment.save()

        flash(f"Course '{course.title}' and assignment created successfully!", "success")
        return redirect(url_for("admin.courses_list"))

    return render_template("admin/course_edit.html", course=None, assignment=None)


@admin_bp.route("/courses/<course_id>/edit", methods=["GET", "POST"])
def course_edit(course_id):
    """Edit an existing course and its project assignment."""
    course = Course.get_by_id(course_id)
    if not course:
        flash("Course not found.", "danger")
        return redirect(url_for("admin.courses_list"))

    assignment = course.assignment

    if request.method == "POST":
        course.title = request.form.get("title", "").strip()
        course.category = request.form.get("category", "Programming").strip()
        course.difficulty = request.form.get("difficulty", "Beginner").strip()
        course.estimated_duration = request.form.get("estimated_duration", "10 Hours").strip()
        course.instructor = request.form.get("instructor", "").strip()
        course.youtube_url = request.form.get("youtube_url", "").strip()
        course.intro_youtube_url = request.form.get("intro_youtube_url", "").strip()
        if "lessons_json" in request.form:
            lessons_json_raw = request.form.get("lessons_json", "").strip()
            try:
                parsed_lessons = json.loads(lessons_json_raw) if lessons_json_raw else []
                if isinstance(parsed_lessons, list):
                    course.lessons = Course._normalize_lessons(parsed_lessons)
            except Exception as e_les:
                logger.warning(f"Error parsing lessons_json in course_edit: {e_les}")
        if not course.youtube_url and course.lessons:
            course.youtube_url = course.lessons[0].get("youtube_url", "")
        course.thumbnail_url = request.form.get("thumbnail_url", "").strip()
        course.description = request.form.get("description", "").strip()
        raw_objectives = request.form.get("learning_objectives", "").strip()
        course.learning_objectives = [line.strip() for line in raw_objectives.splitlines() if line.strip()]
        pricing_type = request.form.get("pricing_type", "free").strip().lower()
        is_paid = (pricing_type == "paid")
        price = 0.0
        if is_paid:
            try:
                price = float(request.form.get("price", 0))
            except (ValueError, TypeError):
                price = 0.0
            if price < 1:
                flash("Paid courses must have a valid price of at least ₹1.", "danger")
                return render_template("admin/course_edit.html", course=course, assignment=assignment)
        else:
            is_paid = False
            price = 0.0

        course.is_published = request.form.get("is_published") == "on"
        course.is_paid = is_paid
        course.price = price
        course.save()

        # Update assignment
        if not assignment:
            assignment = Assignment({"course_id": str(course.id)})

        assignment.title = request.form.get("assignment_title", f"{course.title} — Final Project").strip()
        assignment.problem_statement = request.form.get("problem_statement", "").strip()
        raw_required = request.form.get("required_features", "").strip()
        assignment.required_features = [line.strip() for line in raw_required.splitlines() if line.strip()]
        raw_optional = request.form.get("optional_features", "").strip()
        assignment.optional_features = [line.strip() for line in raw_optional.splitlines() if line.strip()]
        assignment.tech_requirements = request.form.get("tech_requirements", "").strip()
        assignment.is_deployment_required = request.form.get("is_deployment_required") == "on"
        if request.form.get("evaluation_type"):
            assignment.evaluation_type = request.form.get("evaluation_type").strip()
        if assignment.evaluation_type == "quiz_based":
            assignment.is_deployment_required = False
            
        quiz_json_raw = request.form.get("quiz_json", "").strip()
        if quiz_json_raw:
            try:
                parsed_quiz = json.loads(quiz_json_raw)
                assignment.quiz_data = parsed_quiz
                assignment._data["quiz_data"] = parsed_quiz
            except Exception as e:
                logger.warning(f"Error parsing quiz_json in course_edit: {e}")

        if request.form.get("passing_score"):
            try:
                assignment._data["passing_score"] = int(request.form.get("passing_score"))
            except (ValueError, TypeError):
                pass
        assignment.save()

        flash(f"Course '{course.title}' updated successfully!", "success")
        return redirect(url_for("admin.courses_list"))

    return render_template("admin/course_edit.html", course=course, assignment=assignment)


@admin_bp.route("/courses/<course_id>/toggle", methods=["POST"])
def course_toggle(course_id):
    """Quickly toggle course published / draft status."""
    course = Course.get_by_id(course_id)
    if not course:
        flash("Course not found.", "danger")
        return redirect(url_for("admin.courses_list"))

    course.is_published = not course.is_published
    course.save()
    status_str = "Published" if course.is_published else "Drafted"
    flash(f"Course '{course.title}' is now {status_str}.", "success")
    return redirect(url_for("admin.courses_list"))


@admin_bp.route("/courses/<course_id>/delete", methods=["GET", "POST"])
def course_delete(course_id):
    """Permanently delete a course and all associated milestone assignments, enrollments, and submissions."""
    db = get_db()
    course = Course.get_by_id(course_id)
    if not course:
        course = Course.get_by_slug(str(course_id).strip())

    if course:
        title = course.title
        course.delete()
        flash(f"Course '{title}' and all associated records were permanently deleted.", "success")
    else:
        # Direct fallback in MongoDB if model lookup missed
        obj_id = _to_obj_id(course_id)
        str_id = str(course_id).strip()
        c_doc = db.courses.find_one({
            "$or": [
                {"_id": obj_id},
                {"_id": str_id},
                {"slug": str_id}
            ]
        })
        if c_doc:
            title = c_doc.get("title", "Course")
            c_slug = c_doc.get("slug")
            c_real_id = str(c_doc["_id"])
            c_obj_id = c_doc["_id"]

            if c_slug:
                db.deleted_courses.update_one(
                    {"slug": c_slug},
                    {"$set": {
                        "slug": c_slug,
                        "course_id": c_real_id,
                        "deleted_at": datetime.now(timezone.utc)
                    }},
                    upsert=True
                )

            course_query = {"$or": [{"course_id": c_real_id}, {"course_id": c_obj_id}, {"course_id": c_slug}]}
            subs = list(db.submissions.find(course_query, {"_id": 1}))
            if subs:
                sub_ids = []
                for s in subs:
                    sub_ids.append(s["_id"])
                    sub_ids.append(str(s["_id"]))
                    sub_ids.append(_to_obj_id(s["_id"]))
                db.reviews.delete_many({"submission_id": {"$in": sub_ids}})

            db.submissions.delete_many(course_query)
            db.assignments.delete_many(course_query)
            db.enrollments.delete_many(course_query)
            db.certificates.delete_many(course_query)
            db.courses.delete_many({"$or": [{"_id": c_obj_id}, {"_id": c_real_id}, {"slug": c_slug}]})
            Course.invalidate_published_cache()
            flash(f"Course '{title}' and all associated records were permanently deleted.", "success")
        else:
            flash("Course not found or has already been permanently deleted.", "warning")

    return redirect(url_for("admin.courses_list"))


# ==============================================================================
# 8. Project Submissions & Review Queue
# ==============================================================================

@admin_bp.route("/submissions")
def submissions_list():
    """Admin Review Queue: Filter, inspect, and evaluate student project submissions."""
    db = get_db()
    status_filter = request.args.get("status", "all").strip()

    query = {}
    if status_filter != "all":
        query["status"] = status_filter

    submissions = Submission.find_all(query=query, sort=[("created_at", -1)])

    # Collect stats for filter tabs
    total_submissions = db.submissions.count_documents({})
    pending_count = db.submissions.count_documents({"status": Submission.STATUS_PENDING})
    changes_count = db.submissions.count_documents({"status": Submission.STATUS_CHANGES})
    rejected_count = db.submissions.count_documents({"status": Submission.STATUS_REJECTED})
    approved_count = db.submissions.count_documents({"status": Submission.STATUS_APPROVED})

    return render_template(
        "admin/submissions.html",
        submissions=submissions,
        status_filter=status_filter,
        total_submissions=total_submissions,
        pending_count=pending_count,
        changes_count=changes_count,
        rejected_count=rejected_count,
        approved_count=approved_count
    )


@admin_bp.route("/submissions/<submission_id>/review", methods=["GET", "POST"])
def submission_review(submission_id):
    """Detailed grading interface with rubric scorecard, feedback, and certificate issuance."""
    submission = Submission.get_by_id(submission_id)
    if not submission:
        flash("Submission not found.", "danger")
        return redirect(url_for("admin.submissions_list"))

    student = submission.user
    course = submission.course
    assignment = submission.assignment
    previous_review = submission.review

    if request.method == "POST":
        decision = request.form.get("decision", "").strip().lower()
        feedback = request.form.get("feedback", "").strip()

        if decision not in ["approved", "changes_requested", "rejected"]:
            flash("Invalid decision. Please select Approved, Changes Requested, or Rejected.", "danger")
            return redirect(url_for("admin.submission_review", submission_id=submission.id))

        if not feedback:
            flash("Please provide constructive feedback explaining your decision.", "danger")
            return redirect(url_for("admin.submission_review", submission_id=submission.id))

        # Collect scores: Quiz vs Project Rubric
        is_quiz_submission = getattr(submission, "is_quiz", False) or submission.evaluation_type == "quiz_based"
        if is_quiz_submission and submission.quiz_results:
            q_results = submission.quiz_results.get("questions", [])
            total_score = 0
            max_score = int(submission.quiz_results.get("total_marks", 100) or 100)
            scores = {}
            for q in q_results:
                q_id = q.get("question_id")
                manual_input = request.form.get(f"manual_score_{q_id}")
                if manual_input is not None and manual_input.strip() != "":
                    try:
                        awarded = float(manual_input)
                        q["awarded_marks"] = awarded
                        q["is_correct"] = (awarded == q.get("max_marks"))
                        q["needs_manual_review"] = False
                    except ValueError:
                        pass
                total_score += float(q.get("awarded_marks", 0))
                scores[q.get("question", f"Q_{q_id}")] = q.get("awarded_marks", 0)

            total_score = round(total_score, 2)
            percentage_score = int(round((total_score / max_score) * 100)) if max_score > 0 else int(total_score)
            submission.quiz_results["marks_obtained"] = total_score
            submission.quiz_results["percentage"] = percentage_score
            submission.quiz_results["requires_manual_review"] = any(q.get("needs_manual_review") for q in q_results)
            submission.quiz_results["is_passed"] = (percentage_score >= (getattr(assignment, "passing_score", 70) if assignment else 70))
        else:
            rubric = assignment.rubric if assignment else Assignment.DEFAULT_RUBRIC
            scores = {}
            total_score = 0
            max_score = 0
            for i, item in enumerate(rubric):
                criterion = item.get("criterion", f"Criterion {i+1}")
                max_pts = int(item.get("max_points", 25))
                max_score += max_pts
                try:
                    pts = int(request.form.get(f"score_{i}", max_pts))
                    pts = max(0, min(max_pts, pts))
                except (ValueError, TypeError):
                    pts = max_pts
                scores[criterion] = pts
                total_score += pts

            percentage_score = int(round((total_score / max_score) * 100)) if max_score > 0 else total_score

        passing_score = getattr(assignment, "passing_score", 70) if assignment else 70

        if decision == "approved" and percentage_score < passing_score:
            flash(f"Approval Failed: Awarded score of {percentage_score}% ({total_score}/{max_score} pts) does not meet the passing score requirement of {passing_score}%. Please adjust the scores or select 'Request Changes' / 'Reject'.", "danger")
            return redirect(url_for("admin.submission_review", submission_id=submission.id))

        # Save review
        review = Review({
            "submission_id": str(submission.id),
            "reviewer_id": str(current_user.id),
            "decision": decision,
            "scores": scores,
            "total_score": total_score,
            "max_score": max_score,
            "feedback": feedback,
            "created_at": datetime.now(timezone.utc)
        })
        review.save()

        # Update submission with score & status
        submission.status = decision
        submission.automated_score = percentage_score
        submission.reviewer_id = str(current_user.id)
        submission.review_feedback = feedback
        submission.reviewed_at = datetime.now(timezone.utc)
        submission.save()

        if decision == "approved":
            # Check if this course or capstone qualifies for Certificate issuance
            cert = Certificate.issue(student, course, assignment, submission)
            if cert:
                flash(f"🎉 Submission Approved with {percentage_score}%! Verified Certificate #{cert.certificate_id} has been officially issued to {student.name}.", "success")
            else:
                if assignment and assignment.is_final_capstone:
                    flash(f"⚠️ Capstone approved with {percentage_score}%, but certificate is withheld until student watches at least 80% of the lecture video.", "warning")
                else:
                    flash(f"🎉 Milestone {submission.step_number} Approved with {percentage_score}%! Milestone marked as passed and next milestone unlocked for {student.name}.", "success")
        elif decision == "changes_requested":
            flash(f"Changes requested for {student.name}'s submission ({percentage_score}%). Student notified with reviewer guidance on their dashboard.", "info")
        else:
            flash(f"Submission rejected with feedback ({percentage_score}%). Student may review requirements and resubmit.", "warning")

        return redirect(url_for("admin.submissions_list"))

    return render_template(
        "admin/submission_review.html",
        submission=submission,
        student=student,
        course=course,
        assignment=assignment,
        previous_review=previous_review
    )


# ==============================================================================
# 9. Storage Maintenance & Automated Cleanup
# ==============================================================================

@admin_bp.route("/maintenance/storage-clean", methods=["POST"])
def storage_clean():
    """Runs on-demand storage optimization; user account purging requires explicit confirmation."""
    from services.storage_cleaner import run_storage_optimization
    try:
        days = int(request.form.get("days", 120))
    except (ValueError, TypeError):
        days = 120
    confirm_user_purge = request.form.get("confirm_user_purge", "").strip() == "PURGE"
    stats = run_storage_optimization(days=days, allow_user_purge=confirm_user_purge)
    flash(
        f"🧹 Storage Optimization Complete! Purged {stats.get('purged_users', 0)} inactive users (inactive >= {days} days) "
        f"and {stats.get('orphaned_records', 0)} orphaned records across all collections.",
        "success"
    )
    return redirect(url_for("admin.admin_dashboard"))




# ==============================================================================
# 10. Interview Test Series Management
# ==============================================================================

@admin_bp.route("/test-series")
@admin_bp.route("/test-series/tests")
@admin_bp.route("/test-series", endpoint="test_series_list")
@admin_bp.route("/test-series/tests", endpoint="test_series_tests_list")
def test_series_tests_list():
    """Admin Test Series: View, create, and manage mock tests."""
    tests = TestDefinition.find_all()
    db = get_db()
    # Compute attempt metrics for each test
    test_metrics = {}
    for t in tests:
        attempts_count = db[TestAttempt.collection_name].count_documents({"test_id": t.id})
        completed_count = db[TestAttempt.collection_name].count_documents({"test_id": t.id, "status": TestAttempt.STATUS_COMPLETED})
        test_metrics[t.id] = {
            "attempts": attempts_count,
            "completed": completed_count,
            "questions_count": len(t.question_ids)
        }
    return render_template(
        "admin/test_series/tests_list.html",
        tests=tests,
        metrics=test_metrics
    )

@admin_bp.route("/test-series/tests/new", methods=["GET", "POST"])
def test_series_test_new():
    """Create a new mock test with configurable questions, duration, and focus loss thresholds."""
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        slug = request.form.get("slug", "").strip() or slugify(title)
        category = request.form.get("category", "Quantitative Aptitude").strip()
        difficulty = request.form.get("difficulty", "Beginner").strip()
        description = request.form.get("description", "").strip()
        duration_minutes = int(request.form.get("duration_minutes", 30))
        total_questions_count = int(request.form.get("total_questions_count", 30))
        passing_percentage = float(request.form.get("passing_percentage", 50.0))
        
        pricing_type = request.form.get("pricing_type", "free").strip().lower()
        if pricing_type == "paid" or request.form.get("is_free") == "0":
            is_paid = True
            is_free = False
            try:
                price = float(request.form.get("price", 99.0))
            except (ValueError, TypeError):
                price = 99.0
            if price < 1:
                price = 99.0
        else:
            is_paid = False
            is_free = True
            price = 0.0

        is_published = request.form.get("is_published") == "1"
        max_warnings = int(request.form.get("max_warnings", 3))
        selected_question_ids = request.form.getlist("question_ids")

        # Optional attached video resources
        video_title = request.form.get("video_title", "").strip()
        video_url = request.form.get("video_url", "").strip()
        video_resources = []
        if video_title and video_url:
            video_resources.append({
                "title": video_title,
                "youtube_url": video_url,
                "topic": category,
                "description": "Preparation video guide"
            })

        test = TestDefinition({
            "title": title,
            "slug": slug,
            "category": category,
            "difficulty": difficulty,
            "description": description,
            "duration_minutes": duration_minutes,
            "total_questions_count": total_questions_count or len(selected_question_ids),
            "passing_percentage": passing_percentage,
            "is_free": is_free,
            "is_paid": is_paid,
            "price": price,
            "is_published": is_published,
            "question_ids": selected_question_ids,
            "video_resources": video_resources,
            "focus_loss_policy": {
                "enabled": True,
                "max_warnings": max_warnings,
                "warning_cooldown_seconds": 5
            }
        }).save()

        flash(f"Test '{title}' created successfully!", "success")
        return redirect(url_for("admin.test_series_tests_list"))

    # GET: fetch questions for manual picker
    available_questions = Question.find_all(limit=100)
    return render_template(
        "admin/test_series/test_form.html",
        test=None,
        questions=available_questions
    )

@admin_bp.route("/test-series/tests/<test_id>/edit", methods=["GET", "POST"])
def test_series_test_edit(test_id):
    """Edit an existing mock test configuration."""
    test = TestDefinition.get_by_id(test_id)
    if not test:
        flash("Test not found.", "danger")
        return redirect(url_for("admin.test_series_tests_list"))

    if request.method == "POST":
        test.title = request.form.get("title", "").strip()
        test.slug = request.form.get("slug", "").strip() or slugify(test.title)
        test.category = request.form.get("category", test.category).strip()
        test.difficulty = request.form.get("difficulty", test.difficulty).strip()
        test.description = request.form.get("description", "").strip()
        test.duration_minutes = int(request.form.get("duration_minutes", test.duration_minutes))
        test.total_questions_count = int(request.form.get("total_questions_count", test.total_questions_count))
        test.passing_percentage = float(request.form.get("passing_percentage", test.passing_percentage))

        pricing_type = request.form.get("pricing_type", "free").strip().lower()
        if pricing_type == "paid" or request.form.get("is_free") == "0":
            test.is_paid = True
            test.is_free = False
            try:
                test.price = float(request.form.get("price", 99.0))
            except (ValueError, TypeError):
                test.price = 99.0
            if test.price < 1:
                test.price = 99.0
        else:
            test.is_paid = False
            test.is_free = True
            test.price = 0.0

        test.is_published = request.form.get("is_published") == "1"
        test.focus_loss_policy["max_warnings"] = int(request.form.get("max_warnings", 3))

        selected_qids = request.form.getlist("question_ids")
        if selected_qids:
            test.question_ids = selected_qids

        # Video update
        video_title = request.form.get("video_title", "").strip()
        video_url = request.form.get("video_url", "").strip()
        if video_title and video_url:
            test.video_resources = [{
                "title": video_title,
                "youtube_url": video_url,
                "topic": test.category,
                "description": "Preparation video guide"
            }]

        test.save()
        flash(f"Test '{test.title}' updated successfully!", "success")
        return redirect(url_for("admin.test_series_tests_list"))

    available_questions = Question.find_all(limit=150)
    return render_template(
        "admin/test_series/test_form.html",
        test=test,
        questions=available_questions
    )

@admin_bp.route("/test-series/tests/<test_id>/toggle", methods=["POST"])
def test_series_test_toggle(test_id):
    """Toggle publish status of a test."""
    test = TestDefinition.get_by_id(test_id)
    if not test:
        flash("Test not found.", "danger")
        return redirect(url_for("admin.test_series_tests_list"))

    test.is_published = not test.is_published
    test.save()
    status_str = "Published" if test.is_published else "Drafted"
    flash(f"Test '{test.title}' is now {status_str}.", "info")
    return redirect(url_for("admin.test_series_tests_list"))

@admin_bp.route("/test-series/tests/<test_id>/delete", methods=["POST"])
def test_series_test_delete(test_id):
    """Permanently deletes a test definition."""
    test = TestDefinition.get_by_id(test_id)
    if test:
        title = test.title
        test.delete()
        flash(f"Test '{title}' has been deleted.", "warning")
    return redirect(url_for("admin.test_series_tests_list"))

@admin_bp.route("/test-series/packs")
def test_series_packs_list():
    """Admin view for test packs and configurable pricing."""
    packs = TestPack.find_all()
    return render_template("admin/test_series/packs_list.html", packs=packs)

@admin_bp.route("/test-series/packs/<pack_id>/edit", methods=["POST"])
def test_series_pack_edit(pack_id):
    """Updates configurable pricing, status, and features of a test pack."""
    pack = TestPack.get_by_id(pack_id)
    if not pack:
        flash("Test pack not found.", "danger")
        return redirect(url_for("admin.test_series_packs_list"))

    try:
        pack.price_inr = int(request.form.get("price_inr", pack.price_inr))
        pack.is_free = (pack.price_inr == 0)
        pack.is_paid = (pack.price_inr > 0)
        pack.price = float(pack.price_inr)
    except ValueError:
        pass
    pack.status = request.form.get("status", pack.status).strip()
    pack.badge_text = request.form.get("badge_text", pack.badge_text).strip()
    pack.short_description = request.form.get("short_description", pack.short_description).strip()
    pack.save()
    flash(f"Test pack '{pack.title}' updated (Price: ₹{pack.price_inr}, Status: {pack.status}).", "success")
    return redirect(url_for("admin.test_series_packs_list"))

@admin_bp.route("/test-series/questions")
def test_series_questions_list():
    """Question Bank Management: Filter, search, and add questions."""
    category = request.args.get("category", "").strip()
    difficulty = request.args.get("difficulty", "").strip()
    search = request.args.get("q", "").strip()

    query = {}
    if category:
        query["category"] = category
    if difficulty:
        query["difficulty"] = difficulty
    if search:
        query["question_text"] = {"$regex": search, "$options": "i"}

    questions = Question.find_all(query, limit=100)
    total_count = Question.count()

    return render_template(
        "admin/test_series/questions_list.html",
        questions=questions,
        total_count=total_count,
        selected_category=category,
        selected_difficulty=difficulty,
        search=search
    )

@admin_bp.route("/test-series/questions/new", methods=["GET", "POST"])
def test_series_question_new():
    """Add a new question with choices, code snippet, and explanation."""
    if request.method == "POST":
        q_text = request.form.get("question_text", "").strip()
        q_type = request.form.get("question_type", Question.TYPE_SINGLE_CHOICE)
        category = request.form.get("category", "Quantitative Aptitude").strip()
        subtopic = request.form.get("subtopic", "General").strip()
        difficulty = request.form.get("difficulty", "Beginner").strip()
        code_snippet = request.form.get("code_snippet", "").strip()
        language = request.form.get("language", "").strip()
        marks = float(request.form.get("marks", 1.0))
        negative_marks = float(request.form.get("negative_marks", 0.0))
        explanation = request.form.get("explanation", "").strip()

        # Parse options
        options = []
        for i in range(1, 5):
            opt_text = request.form.get(f"option_{i}", "").strip()
            if opt_text:
                options.append({"id": f"opt_{i}", "text": opt_text})

        correct_ans = request.form.getlist("correct_answers")

        Question({
            "question_text": q_text,
            "question_type": q_type,
            "category": category,
            "subtopic": subtopic,
            "difficulty": difficulty,
            "options": options,
            "correct_answers": correct_ans,
            "explanation": explanation,
            "code_snippet": code_snippet,
            "language": language,
            "marks": marks,
            "negative_marks": negative_marks,
            "is_published": True
        }).save()

        flash("Question added to question bank successfully!", "success")
        return redirect(url_for("admin.test_series_questions_list"))

    return render_template("admin/test_series/question_form.html", question=None)

@admin_bp.route("/test-series/questions/<question_id>/delete", methods=["POST"])
def test_series_question_delete(question_id):
    """Deletes a question from the question bank."""
    q = Question.get_by_id(question_id)
    if q:
        q.delete()
        flash("Question deleted from bank.", "info")
    return redirect(url_for("admin.test_series_questions_list"))

@admin_bp.route("/test-series/attempts")
def test_series_attempts_list():
    """Audit log of student test attempts, scores, and focus-loss violation records."""
    attempts = TestAttempt.find_all(limit=100)
    db = get_db()
    # Pre-fetch user names
    user_ids = list({_to_obj_id(a.user_id) for a in attempts if _to_obj_id(a.user_id)})
    user_map = {str(u["_id"]): u.get("name", "Student") for u in db[User.collection_name].find({"_id": {"$in": user_ids}})}

    return render_template(
        "admin/test_series/attempts_list.html",
        attempts=attempts,
        user_map=user_map
    )


# ==============================================================================
# 11. Automated Student Learning & Certificate Reminders
# ==============================================================================

@admin_bp.route("/reminders/trigger", methods=["GET", "POST"])
def reminders_trigger():
    """Manually triggers a scan and email dispatch for students with pending lectures or waiting certificates."""
    if request.method == "GET":
        return redirect(url_for("admin.settings_page"))

    force = request.form.get("force") == "1"

    def _bg_scan():
        try:
            from services.reminder_service import scan_and_send_student_reminders
            scan_and_send_student_reminders(force=force)
        except Exception as e:
            logger.error(f"Error triggering student reminders: {e}")

    threading.Thread(target=_bg_scan, daemon=True).start()
    flash(
        "Student Reminders scan launched in background! Eligible students are being processed asynchronously without slowing down the site.",
        "success"
    )
    return redirect(url_for("admin.settings_page"))


@admin_bp.route("/reminders/test-email", methods=["GET", "POST"])
def reminders_test_email():
    """Sends a sample test email to verify Gmail SMTP connection with skillrockk@gmail.com."""
    if request.method == "GET":
        return redirect(url_for("admin.settings_page"))

    recipient = (request.form.get("recipient") or current_user.email or "skillrockk@gmail.com").strip()

    def _bg_test():
        try:
            from services.reminder_service import build_reminder_email_content, _dispatch_smtp_email
            subject, html_body, text_body = build_reminder_email_content(
                student_name=getattr(current_user, "name", "Admin Test"),
                course_title="Artificial Intelligence and Machine Learning Fundamentals",
                course_slug="complete-aiml-job-ready-batch-introduction",
                reminder_type="certificate_waiting",
                watch_percent=85,
                resume_time="14:20"
            )
            success, msg = _dispatch_smtp_email(f"[TEST] {subject}", html_body, text_body, recipient)
            if not success:
                logger.info(f"[TEST EMAIL NOTE] {msg}")
        except Exception as e:
            logger.error(f"Error sending test email: {e}")

    threading.Thread(target=_bg_test, daemon=True).start()
    flash(
        f"Test reminder email dispatch initiated for {recipient}! If cloud host network restricts SMTP, simulated dispatch is safely recorded.",
        "info"
    )
    return redirect(url_for("admin.settings_page"))


# ==============================================================================
# 12. Student UPI Payments & Manual Approval Engine
# ==============================================================================

@admin_bp.route("/payments")
def payments_list():
    """
    Master payment verification dashboard for admin.
    Lists pending, approved, and rejected UPI payments with student details,
    12-digit UTR references, server-locked amounts, and one-click actions.
    """
    db = get_db()
    status_filter = request.args.get("status", "all").strip().lower()
    q = request.args.get("q", "").strip()

    query = {}
    if status_filter in ("pending", "approved", "rejected"):
        query["status"] = status_filter

    if q:
        query["$or"] = [
            {"utr_number": {"$regex": q, "$options": "i"}},
            {"payment_id": {"$regex": q, "$options": "i"}},
            {"user_name": {"$regex": q, "$options": "i"}},
            {"user_email": {"$regex": q, "$options": "i"}},
            {"item_title": {"$regex": q, "$options": "i"}},
            {"srid": {"$regex": q, "$options": "i"}},
        ]

    payments_cursor = db.payments.find(query).sort("submitted_at", -1)
    payments = list(payments_cursor)

    # Calculate real-time summary statistics
    pending_count = db.payments.count_documents({"status": "pending"})
    approved_count = db.payments.count_documents({"status": "approved"})
    rejected_count = db.payments.count_documents({"status": "rejected"})
    
    # Revenue aggregation
    pipeline = [
        {"$match": {"status": "approved"}},
        {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
    ]
    revenue_res = list(db.payments.aggregate(pipeline))
    total_revenue = float(revenue_res[0]["total"]) if revenue_res else 0.0

    return render_template(
        "admin/payments.html",
        payments=payments,
        status_filter=status_filter,
        q=q,
        pending_count=pending_count,
        approved_count=approved_count,
        rejected_count=rejected_count,
        total_revenue=total_revenue,
    )


@admin_bp.route("/payments/<payment_id>/approve", methods=["POST"])
def payment_approve(payment_id):
    """
    One-click Admin Verification:
    - Sets payment status to 'approved'.
    - Unlocks permanent access in user_access collection.
    - If course: auto-enrolls student in the course.
    - If test series: grants pack/test access entitlement.
    """
    db = get_db()
    payment = db.payments.find_one({"payment_id": str(payment_id).strip()})
    if not payment:
        flash(f"Payment record '{payment_id}' not found.", "danger")
        return redirect(url_for("admin.payments_list"))

    now = datetime.now(timezone.utc)
    admin_identifier = getattr(current_user, "email", "admin")

    db.payments.update_one(
        {"payment_id": payment["payment_id"]},
        {
            "$set": {
                "status": "approved",
                "reviewed_at": now,
                "reviewed_by": admin_identifier,
                "updated_at": now,
            }
        }
    )

    # Sync ambassador sales record status
    if payment.get("srid"):
        db.ambassador_sales.update_one(
            {"payment_id": payment["payment_id"]},
            {"$set": {"status": "approved", "approved_at": now, "approved_by": admin_identifier, "updated_at": now}},
            upsert=False
        )

    # Grant access to student
    grant_student_access(
        user_id=payment["user_id"],
        item_type=payment["item_type"],
        item_id=payment["item_id"],
        granted_by=admin_identifier,
        payment_id=payment["payment_id"],
        amount=payment.get("amount", 0.0),
    )

    flash(
        f"✅ Payment {payment['payment_id']} (UTR: {payment.get('utr_number')}) approved! "
        f"Access successfully unlocked for student {payment.get('user_email')}.",
        "success"
    )
    return redirect(url_for("admin.payments_list"))


@admin_bp.route("/payments/<payment_id>/reject", methods=["POST"])
def payment_reject(payment_id):
    """
    Rejects a fraudulent, duplicate, or unmatched payment.
    Revokes any active access in user_access and records the rejection reason.
    """
    db = get_db()
    payment = db.payments.find_one({"payment_id": str(payment_id).strip()})
    if not payment:
        flash(f"Payment record '{payment_id}' not found.", "danger")
        return redirect(url_for("admin.payments_list"))

    reason = request.form.get("reason", "Bank UTR could not be verified / uncredited transaction.").strip()
    now = datetime.now(timezone.utc)
    admin_identifier = getattr(current_user, "email", "admin")

    db.payments.update_one(
        {"payment_id": payment["payment_id"]},
        {
            "$set": {
                "status": "rejected",
                "rejection_reason": reason,
                "reviewed_at": now,
                "reviewed_by": admin_identifier,
                "updated_at": now,
            }
        }
    )

    # Sync ambassador sales record status if exists
    if payment.get("srid"):
        db.ambassador_sales.update_one(
            {"payment_id": payment["payment_id"]},
            {"$set": {"status": "rejected", "rejection_reason": reason, "reviewed_at": now, "reviewed_by": admin_identifier, "updated_at": now}},
            upsert=False
        )

    revoke_student_access(
        user_id=payment["user_id"],
        item_type=payment["item_type"],
        item_id=payment["item_id"],
    )

    flash(
        f"Payment {payment['payment_id']} marked as rejected. Access has been revoked.",
        "warning"
    )
    return redirect(url_for("admin.payments_list"))


@admin_bp.route("/payments/<payment_id>/delete", methods=["POST"])
def payment_delete(payment_id):
    """
    Permanently deletes a payment record and purges all associated
    sales, commission, and access attribution from SkillRock & Ambassador Portal.
    """
    clean_id = str(payment_id).strip()
    db = get_db()
    payment = db.payments.find_one({"payment_id": clean_id})
    if not payment:
        flash(f"Payment record '{clean_id}' not found.", "danger")
        return redirect(url_for("admin.payments_list"))

    # Revoke access if granted
    if payment.get("user_id") and payment.get("item_type") and payment.get("item_id"):
        try:
            revoke_student_access(
                user_id=payment["user_id"],
                item_type=payment["item_type"],
                item_id=payment["item_id"],
            )
        except Exception as e:
            logger.warning(f"Error revoking access during payment delete: {e}")

    # Delete from db.payments
    db.payments.delete_one({"payment_id": clean_id})

    # Delete from db.ambassador_sales
    db.ambassador_sales.delete_many({"payment_id": clean_id})

    # Clean from ssap_campus_db if present on same cluster
    try:
        from models.mongo import _mongo_client
        if _mongo_client:
            ssap_db = _mongo_client["ssap_campus_db"]
            # Delete course sale
            ssap_db.coursesales.delete_many({
                "$or": [{"orderId": clean_id}, {"paymentId": clean_id}]
            })
            # Delete referral point transaction if any
            ssap_db.pointstransactions.delete_many({
                "reason": {"$regex": re.escape(clean_id)}
            })
            # If points were deleted for an ambassador, recalculate their points
            if payment.get("srid"):
                amb_srid = payment["srid"].upper().replace("SRID:", "")
                amb = ssap_db.ambassadors.find_one({"srid": amb_srid})
                if amb:
                    pts_cursor = ssap_db.pointstransactions.find({"ambassadorId": amb["_id"]})
                    real_pts = sum(pt.get("amount", 0) for pt in pts_cursor)
                    ssap_db.ambassadors.update_one(
                        {"_id": amb["_id"]},
                        {"$set": {"totalPoints": max(0, real_pts)}}
                    )
    except Exception as e:
        logger.warning(f"Error purging SSAP portal data for {clean_id}: {e}")

    flash(f"🗑️ Payment record '{clean_id}' permanently deleted from system & ambassador portals.", "success")
    return redirect(url_for("admin.payments_list"))


@admin_bp.route("/payments/purge-test-records", methods=["POST"])
def payments_purge_test_records():
    """
    Admin utility to sweep and permanently purge all test payments, fake referral
    commissions, and mock student records across SkillRock and Ambassador Portal.
    """
    db = get_db()
    
    # 1. Purge test payments from skillswap_campus.payments
    del_pay = db.payments.delete_many({
        "$or": [
            {"user_email": {"$regex": r"@skillrock\.test$"}},
            {"user_id": {"$regex": r"^test"}},
            {"item_title": "Systems Programming with C++"},
            {"item_title": "Full-Stack Web Development Bootcamp"},
            {"payment_id": {"$regex": r"TEST|REJ|SRCH"}}
        ]
    })
    
    # 2. Purge test sales from skillswap_campus.ambassador_sales
    del_sales = db.ambassador_sales.delete_many({
        "$or": [
            {"student_email": {"$regex": r"@skillrock\.test$"}},
            {"course_title": "Systems Programming with C++"},
            {"course_title": "SkillRock Course"},
            {"payment_id": {"$regex": r"TEST|REJ|SRCH"}}
        ]
    })
    
    # 3. Purge from ssap_campus_db
    del_cs_count = 0
    try:
        from models.mongo import _mongo_client
        if _mongo_client:
            ssap_db = _mongo_client["ssap_campus_db"]
            del_cs = ssap_db.coursesales.delete_many({
                "$or": [
                    {"buyerEmail": {"$regex": r"@skillrock\.test$"}},
                    {"courseName": "Systems Programming with C++"},
                    {"courseName": "SkillRock Course"},
                    {"orderId": {"$regex": r"TEST|REJ|SRCH"}}
                ]
            })
            del_cs_count = del_cs.deleted_count
            
            # Recalculate points for all ambassadors
            for amb in ssap_db.ambassadors.find():
                pts_cursor = ssap_db.pointstransactions.find({"ambassadorId": amb["_id"]})
                total_pts = sum(pt.get("amount", 0) for pt in pts_cursor)
                ssap_db.ambassadors.update_one(
                    {"_id": amb["_id"]},
                    {"$set": {"totalPoints": max(0, total_pts)}}
                )
    except Exception as e:
        logger.warning(f"Error purging SSAP records: {e}")

    flash(
        f"🧹 Purge Complete: Removed {del_pay.deleted_count} test payments, "
        f"{del_sales.deleted_count} local test sales, and {del_cs_count} ambassador portal sales.",
        "success"
    )
    return redirect(url_for("admin.payments_list"))


# ==============================================================================
# Monthly Challenge, Submissions & 100% Refund Management Console
# ==============================================================================

@admin_bp.route("/challenges")
def challenges_list():
    """Master overview of Monthly Challenges, enrollment metrics, and refund stats."""
    from models.challenge import MonthlyChallenge, ChallengeEnrollment, ChallengeAssignmentSubmission, RefundClaim
    from models.default_challenge_data import ensure_default_monthly_challenge
    challenges = MonthlyChallenge.get_all(active_only=False)
    if not challenges:
        ensure_default_monthly_challenge()
        challenges = MonthlyChallenge.get_all(active_only=False)
    db = get_db()
    
    challenge_stats = {}
    for ch in challenges:
        enrolled_count = db.challenge_enrollments.count_documents({"challenge_slug": ch.slug})
        submissions_count = db.challenge_submissions.count_documents({"challenge_slug": ch.slug})
        passed_assessment_count = db.challenge_enrollments.count_documents({"challenge_slug": ch.slug, "assessment_passed": True})
        refund_claims_count = db.refund_claims.count_documents({"challenge_slug": ch.slug})
        pending_refund_count = db.refund_claims.count_documents({"challenge_slug": ch.slug, "status": "pending"})
        challenge_stats[ch.slug] = {
            "enrolled": enrolled_count,
            "submissions": submissions_count,
            "passed": passed_assessment_count,
            "refund_claims": refund_claims_count,
            "pending_refunds": pending_refund_count,
        }

    return render_template(
        "admin/challenges.html",
        challenges=challenges,
        stats=challenge_stats,
    )


@admin_bp.route("/challenges/<slug>/edit", methods=["GET", "POST"])
def challenge_edit(slug):
    """Configures Monthly Challenge pricing, duration, refund guarantee, and active status."""
    from models.challenge import MonthlyChallenge
    ch = MonthlyChallenge.get_by_slug(slug) or MonthlyChallenge.get_by_id(slug)
    if not ch:
        flash("Challenge not found.", "warning")
        return redirect(url_for("admin.challenges_list"))

    if request.method == "POST":
        try:
            ch.title = request.form.get("title", ch.title).strip()
            ch.price = float(request.form.get("price", ch.price or 499.0))
            ch.duration_days = int(request.form.get("duration_days", ch.duration_days or 30))
            ch.instructor = request.form.get("instructor", ch.instructor).strip()
            ch.difficulty = request.form.get("difficulty", ch.difficulty).strip()
            ch.is_active = bool(request.form.get("is_active") == "on" or request.form.get("is_active") == "true")
            ch.short_description = request.form.get("short_description", ch.short_description).strip()
            ch.description = request.form.get("description", ch.description).strip()
            ch.save()
            flash(f"Challenge '{ch.title}' updated successfully!", "success")
            return redirect(url_for("admin.challenges_list"))
        except Exception as e:
            logger.error(f"Error updating challenge {slug}: {e}")
            flash(f"Error updating challenge: {e}", "danger")

    return render_template("admin/challenge_edit.html", challenge=ch)


@admin_bp.route("/challenges/<slug>/toggle", methods=["POST"])
def challenge_toggle(slug):
    """Toggles active/inactive state of a challenge."""
    from models.challenge import MonthlyChallenge
    ch = MonthlyChallenge.get_by_slug(slug) or MonthlyChallenge.get_by_id(slug)
    if not ch:
        flash("Challenge not found.", "warning")
        return redirect(url_for("admin.challenges_list"))

    ch.is_active = not ch.is_active
    ch.save()
    flash(f"Challenge '{ch.title}' is now {'active' if ch.is_active else 'inactive'}.", "info")
    return redirect(url_for("admin.challenges_list"))


@admin_bp.route("/challenges/submissions")
def challenge_submissions_list():
    """Review queue for student practical project submissions."""
    from models.challenge import ChallengeAssignmentSubmission
    from models import User
    db = get_db()
    status_filter = request.args.get("status", "all").strip()

    query = {}
    if status_filter in ("submitted", "under_review", "approved", "rejected"):
        query["status"] = status_filter

    cursor = db.challenge_submissions.find(query).sort("submitted_at", -1)
    raw_submissions = [ChallengeAssignmentSubmission(doc) for doc in cursor]

    # Attach user details (batched)
    sub_user_map = User.get_by_ids(
        [sub.user_id for sub in raw_submissions if sub.user_id],
        projection={"name": 1, "email": 1},
    )
    submissions = []
    for sub in raw_submissions:
        u = sub_user_map.get(str(sub.user_id or ""))
        sub.student_name = getattr(u, "name", "Student") if u else "Student"
        sub.student_email = getattr(u, "email", "") if u else ""
        submissions.append(sub)

    total_count = db.challenge_submissions.count_documents({})
    pending_count = db.challenge_submissions.count_documents({"status": "submitted"})
    approved_count = db.challenge_submissions.count_documents({"status": "approved"})

    return render_template(
        "admin/challenge_submissions.html",
        submissions=submissions,
        status_filter=status_filter,
        total_count=total_count,
        pending_count=pending_count,
        approved_count=approved_count,
    )


@admin_bp.route("/challenges/submissions/<submission_id>/evaluate", methods=["POST"])
def challenge_submission_evaluate(submission_id):
    """Evaluates student practical project against 4-point rubric."""
    from models.challenge import ChallengeAssignmentSubmission, ChallengeEnrollment
    sub = ChallengeAssignmentSubmission.get_by_id(submission_id)
    if not sub:
        flash("Submission record not found.", "warning")
        return redirect(url_for("admin.challenge_submissions_list"))

    action = request.form.get("status", "approved").strip()
    score_raw = request.form.get("score", "100").strip()
    feedback = request.form.get("admin_feedback", "").strip()

    sub.status = action
    sub.feedback = feedback
    try:
        sub.score = float(score_raw)
    except ValueError:
        sub.score = 100.0

    sub.reviewed_by = getattr(current_user, "email", "admin")
    sub.reviewed_at = datetime.now(timezone.utc)
    sub.save()

    # Update enrollment
    enrollment = ChallengeEnrollment.get_user_enrollment(sub.user_id, sub.challenge_slug)
    if enrollment:
        enrollment.assignment_status = action
        enrollment.save()

    flash(f"Submission evaluated and marked as {action.replace('_', ' ').title()}.", "success")
    return redirect(url_for("admin.challenge_submissions_list"))


@admin_bp.route("/challenges/refunds")
def challenge_refunds_list():
    """Master 100% Refund Management Console with liability metrics and approve/reject actions."""
    from models.challenge import RefundClaim, ChallengeEnrollment
    from models import User
    db = get_db()
    status_filter = request.args.get("status", "all").strip()

    query = {}
    if status_filter in ("pending", "approved", "paid", "rejected"):
        query["status"] = status_filter

    cursor = db.refund_claims.find(query).sort("submitted_at", -1)
    raw_claims = [RefundClaim(doc) for doc in cursor]

    claim_user_map = User.get_by_ids(
        [cl.user_id for cl in raw_claims if cl.user_id],
        projection={"name": 1, "email": 1},
    )
    claims = []
    for cl in raw_claims:
        u = claim_user_map.get(str(cl.user_id or ""))
        cl.student_name = getattr(u, "name", cl.account_holder_name) if u else cl.account_holder_name
        cl.student_email = getattr(u, "email", "") if u else ""
        claims.append(cl)

    # Financial Liability Metrics
    total_enrolled = db.challenge_enrollments.count_documents({})
    total_liability = total_enrolled * 499.0
    total_claims = db.refund_claims.count_documents({})
    pending_claims = db.refund_claims.count_documents({"status": "pending"})
    approved_claims = db.refund_claims.count_documents({"status": {"$in": ["approved", "paid"]}})
    total_paid_docs = db.refund_claims.find({"status": {"$in": ["approved", "paid"]}})
    total_refunded_amount = sum(float(d.get("amount", 499.0)) for d in total_paid_docs)

    return render_template(
        "admin/refund_claims.html",
        claims=claims,
        status_filter=status_filter,
        total_liability=total_liability,
        total_claims=total_claims,
        pending_claims=pending_claims,
        approved_claims=approved_claims,
        total_refunded_amount=total_refunded_amount,
    )


@admin_bp.route("/challenges/refunds/<claim_id>/action", methods=["POST"])
def challenge_refund_action(claim_id):
    """Approves, marks paid, or rejects a student's 100% refund claim with audit logging."""
    from models.challenge import RefundClaim, ChallengeEnrollment
    claim = RefundClaim.get_by_id(claim_id)
    if not claim:
        flash("Refund claim record not found.", "warning")
        return redirect(url_for("admin.challenge_refunds_list"))

    action = request.form.get("action", "").strip().lower()
    notes = request.form.get("admin_notes", "").strip()

    if action not in ("approve", "pay", "reject"):
        flash("Invalid refund action.", "danger")
        return redirect(url_for("admin.challenge_refunds_list"))

    now = datetime.now(timezone.utc)
    admin_email = getattr(current_user, "email", "admin")

    if action == "approve":
        claim.status = "approved"
        claim.reviewed_by = admin_email
        claim.reviewed_at = now
        claim.admin_notes = notes or "Approved for UPI disbursement."
    elif action == "pay":
        claim.status = "paid"
        claim.reviewed_by = admin_email
        claim.reviewed_at = now
        claim.payout_reference = request.form.get("payout_reference", "").strip()
        claim.admin_notes = notes or "Payout confirmed via UPI."
    elif action == "reject":
        if not notes:
            flash("A reason must be provided when rejecting a refund claim.", "danger")
            return redirect(url_for("admin.challenge_refunds_list"))
        claim.status = "rejected"
        claim.reviewed_by = admin_email
        claim.reviewed_at = now
        claim.admin_notes = notes

    claim.save()

    # Sync status back to enrollment
    enrollment = ChallengeEnrollment.get_user_enrollment(claim.user_id, claim.challenge_slug)
    if enrollment:
        enrollment.refund_status = claim.status
        enrollment.save()

    flash(f"Refund claim {claim.claim_id} marked as {claim.status.upper()}.", "success")
    return redirect(url_for("admin.challenge_refunds_list"))


# ==============================================================================
# Legacy Career Roadmaps Redirects (Discontinued in favor of Monthly Challenge)
# ==============================================================================

@admin_bp.route("/roadmaps")
def roadmaps_list():
    """Redirects legacy admin roadmaps to Monthly Challenge admin console."""
    flash("Career Roadmaps have been superseded by the Monthly Challenge platform.", "info")
    return redirect(url_for("admin.challenges_list"))


@admin_bp.route("/roadmaps/<slug>/edit", methods=["GET", "POST"])
def roadmap_edit(slug):
    return redirect(url_for("admin.challenges_list"))


@admin_bp.route("/roadmaps/<slug>/toggle", methods=["POST"])
def roadmap_toggle(slug):
    return redirect(url_for("admin.challenges_list"))


@admin_bp.route("/roadmaps/submissions")
def roadmap_submissions_list():
    return redirect(url_for("admin.challenge_submissions_list"))


@admin_bp.route("/roadmaps/submissions/<submission_id>/evaluate", methods=["POST"])
def roadmap_submission_evaluate(submission_id):
    return redirect(url_for("admin.challenge_submissions_list"))


@admin_bp.route("/cashback")
def cashback_list():
    """Redirects legacy cashback console to 100% Monthly Challenge Refund console."""
    return redirect(url_for("admin.challenge_refunds_list"))


@admin_bp.route("/cashback/<request_id>/process", methods=["POST"])
def cashback_process(request_id):
    return redirect(url_for("admin.challenge_refunds_list"))
    from routes.payment import get_razorpay_client
    req = RoadmapCashback.get_by_id(request_id)
    if not req:
        flash("Cashback request not found.", "warning")
        return redirect(url_for("admin.cashback_list"))

    admin_identifier = getattr(current_user, "email", "admin")
    now_utc = datetime.now(timezone.utc)
    mode = request.form.get("mode", "gateway").strip()  # "gateway" or "manual"
    notes = request.form.get("notes", "").strip()

    refund_success = False
    refund_id = ""

    if mode == "gateway":
        # Check if original payment was via Razorpay
        db = get_db()
        orig_payment = db.payments.find_one({"payment_id": req.original_payment_id}) or {}
        rzp_payment_id = orig_payment.get("razorpay_payment_id") or (
            req.original_payment_id if str(req.original_payment_id).startswith("pay_") else None
        )

        if rzp_payment_id:
            try:
                client = get_razorpay_client()
                if client:
                    amount_paise = int(round(req.cashback_amount * 100))
                    refund_res = client.payment.refund(
                        rzp_payment_id,
                        {
                            "amount": amount_paise,
                            "notes": {
                                "reason": f"SkillRock 100% Completion Refund: {req.roadmap_title}",
                                "user_id": req.user_id,
                                "approved_by": admin_identifier
                            }
                        }
                    )
                    refund_id = refund_res.get("id", "")
                    refund_success = True
                    req.payment_provider_refund_id = refund_id
                    req.refund_mode = "gateway"
                    req.refund_status = "processed"
                    req.review_status = RoadmapCashback.STATUS_PROCESSED
                    req.processed_at = now_utc
                    req.add_audit_entry(
                        action="gateway_refund_success",
                        by=admin_identifier,
                        note=f"Razorpay refund {refund_id} processed for ₹{req.cashback_amount} to {rzp_payment_id}."
                    )
                    flash(f"⚡ Razorpay Refund of ₹{req.cashback_amount} processed successfully! Refund ID: {refund_id}", "success")
                else:
                    flash("Razorpay client not configured; please use manual refund mode.", "warning")
            except Exception as e:
                logger.error(f"[CASHBACK RAZORPAY REFUND ERROR] {e}")
                req.failure_reason = str(e)
                req.add_audit_entry(
                    action="gateway_refund_failed",
                    by=admin_identifier,
                    note=f"Razorpay error: {e}. Admin can retry or switch to manual transfer."
                )
                flash(f"Razorpay refund attempt failed ({e}). You may process as Manual Bank/UPI Transfer.", "danger")
        else:
            flash(f"Original payment {req.original_payment_id} has no online gateway reference. Process via Manual Transfer.", "warning")

    if mode == "manual" or (not refund_success and request.form.get("force_manual") == "1"):
        req.refund_mode = "manual_upi"
        req.refund_status = "manual_completed"
        req.review_status = RoadmapCashback.STATUS_PROCESSED
        req.processed_at = now_utc
        req.admin_notes = notes
        req.add_audit_entry(
            action="manual_refund_completed",
            by=admin_identifier,
            note=f"Manually transferred ₹{req.cashback_amount} via UPI/Bank. Notes: {notes}"
        )
        flash(f"✅ Cashback of ₹{req.cashback_amount} recorded as manual transfer successfully.", "success")

    req.save()
    return redirect(url_for("admin.cashback_list"))


@admin_bp.route("/cashback/<request_id>/reject", methods=["POST"])
def cashback_reject(request_id):
    """Rejects a cashback claim with admin notes explaining reason to student."""
    from models.roadmap import RoadmapCashback
    req = RoadmapCashback.get_by_id(request_id)
    if not req:
        flash("Cashback request not found.", "warning")
        return redirect(url_for("admin.cashback_list"))

    admin_identifier = getattr(current_user, "email", "admin")
    reason = request.form.get("reason", "").strip() or "Criteria verification did not pass requirements."

    req.review_status = RoadmapCashback.STATUS_REJECTED
    req.failure_reason = reason
    req.admin_notes = reason
    req.add_audit_entry(
        action="cashback_rejected",
        by=admin_identifier,
        note=f"Claim rejected: {reason}"
    )
    req.save()

    flash(f"Cashback request for {req.user_name} marked as Rejected.", "warning")
    return redirect(url_for("admin.cashback_list"))


# ==============================================================================
# Bhavishya 1.0 AI-Powered Platform Administration
# ==============================================================================

@admin_bp.route("/bhavishya")
def bhavishya_admin():
    """Bhavishya 1.0 management console for Physics Wallah-style Live Batch, Google Meet sessions, and subjects."""
    from models.bhavishya import BhavishyaSubject, BhavishyaPackage, BhavishyaBatchConfig, BhavishyaLiveLecture
    db = get_db()
    subjects = BhavishyaSubject.get_all(published_only=False)
    batch_config = BhavishyaBatchConfig.get_config("bhavishya-1-0")
    live_lectures = BhavishyaLiveLecture.get_all("bhavishya-1-0")
    enrolled_count = db.user_access.count_documents({"item_type": "bhavishya", "is_active": True})
    progress_count = db.bhavishya_progress.count_documents({})
    cashback_claims_count = db.bhavishya_cashback.count_documents({})

    return render_template(
        "admin/bhavishya.html",
        subjects=subjects,
        batch_config=batch_config,
        live_lectures=live_lectures,
        package=BhavishyaPackage(),
        enrolled_count=enrolled_count,
        progress_count=progress_count,
        cashback_claims_count=cashback_claims_count,
    )


@admin_bp.route("/bhavishya/config", methods=["POST"])
def bhavishya_update_config():
    """Updates batch-wide live settings: Google Meet link, teacher info, and announcement."""
    from models.bhavishya import BhavishyaBatchConfig
    config = BhavishyaBatchConfig.get_config("bhavishya-1-0")
    config.teacher_name = request.form.get("teacher_name", config.teacher_name).strip()
    config.teacher_title = request.form.get("teacher_title", config.teacher_title).strip()
    config.global_meet_url = request.form.get("global_meet_url", config.global_meet_url).strip()
    config.announcement = request.form.get("announcement", config.announcement).strip()
    config.whatsapp_url = request.form.get("whatsapp_url", config.whatsapp_url).strip()
    config.telegram_url = request.form.get("telegram_url", config.telegram_url).strip()
    config.save()
    flash("Bhavishya Live Batch configuration updated successfully!", "success")
    return redirect(url_for("admin.bhavishya_admin"))


@admin_bp.route("/bhavishya/lecture/<lecture_id>/status", methods=["POST"])
def bhavishya_lecture_status(lecture_id):
    """Changes lecture live status: scheduled, live, or completed."""
    from models.bhavishya import BhavishyaLiveLecture
    lecture = BhavishyaLiveLecture.get_by_id(lecture_id)
    if not lecture:
        flash("Live lecture not found.", "warning")
        return redirect(url_for("admin.bhavishya_admin"))

    new_status = request.form.get("status", "").strip().lower()
    if new_status in [BhavishyaLiveLecture.STATUS_SCHEDULED, BhavishyaLiveLecture.STATUS_LIVE, BhavishyaLiveLecture.STATUS_COMPLETED]:
        lecture.status = new_status
        lecture.save()
        status_name = "🔴 LIVE NOW" if new_status == "live" else ("✅ COMPLETED" if new_status == "completed" else "⏳ SCHEDULED")
        flash(f"Lecture '{lecture.title}' status changed to {status_name}!", "success")
    else:
        flash("Invalid status selected.", "danger")
    return redirect(url_for("admin.bhavishya_admin"))


@admin_bp.route("/bhavishya/lecture/<lecture_id>/edit", methods=["POST"])
def bhavishya_lecture_edit(lecture_id):
    """Edits Google Meet link, YouTube recording replay, notes URL, and title for a lecture."""
    from models.bhavishya import BhavishyaLiveLecture
    lecture = BhavishyaLiveLecture.get_by_id(lecture_id)
    if not lecture:
        flash("Live lecture not found.", "warning")
        return redirect(url_for("admin.bhavishya_admin"))

    lecture.title = request.form.get("title", lecture.title).strip()
    lecture.google_meet_url = request.form.get("google_meet_url", lecture.google_meet_url).strip()
    lecture.recording_url = request.form.get("recording_url", lecture.recording_url).strip()
    lecture.notes_url = request.form.get("notes_url", lecture.notes_url).strip()
    lecture.scheduled_display = request.form.get("scheduled_display", lecture.scheduled_display).strip()
    lecture.save()
    flash(f"Live Lecture '{lecture.title}' updated successfully!", "success")
    return redirect(url_for("admin.bhavishya_admin"))


@admin_bp.route("/bhavishya/subject/<slug>/toggle", methods=["POST"])
def bhavishya_toggle_subject(slug):
    """Toggles subject is_published status."""
    from models.bhavishya import BhavishyaSubject
    subj = BhavishyaSubject.get_by_slug(slug)
    if subj:
        subj.is_published = not subj.is_published
        subj.save()
        flash(f"Subject '{subj.title}' publish status set to: {subj.is_published}", "success")
    return redirect(url_for("admin.bhavishya_admin"))


# ==============================================================================
# Student Ambassador Commission & Sales Tracking Administration
# ==============================================================================

@admin_bp.route("/ambassadors")
def ambassadors_admin():
    """
    Campus Ambassador Dashboard:
    Tracks paid Bhavishya 1.0 conversions, 20% student discounts,
    and 25% net ambassador commission payouts.
    """
    db = get_db()
    sales = list(db.ambassador_sales.find().sort("created_at", -1))

    total_conversions = 0
    total_revenue = 0.0
    pending_commission = 0.0
    paid_commission = 0.0

    ambassador_map = {}

    for s in sales:
        status = s.get("status", "completed")
        comm_status = s.get("commission_status", "pending")
        amt = float(s.get("amount") or 0.0)
        comm = float(s.get("commission_amount") or 0.0)
        srid = (s.get("srid") or s.get("ambassador_code") or "UNKNOWN").upper()

        if status in ("completed", "verified", "active"):
            total_conversions += 1
            total_revenue += amt

            if comm_status == "paid":
                paid_commission += comm
            else:
                pending_commission += comm

        if srid not in ambassador_map:
            ambassador_map[srid] = {
                "srid": srid,
                "name": s.get("ambassador_name") or f"Ambassador {srid}",
                "conversions": 0,
                "total_sales": 0.0,
                "pending_commission": 0.0,
                "paid_commission": 0.0,
                "upi_id": s.get("ambassador_upi") or "Not provided"
            }

        if status in ("completed", "verified", "active"):
            ambassador_map[srid]["conversions"] += 1
            ambassador_map[srid]["total_sales"] += amt
            if comm_status == "paid":
                ambassador_map[srid]["paid_commission"] += comm
            else:
                ambassador_map[srid]["pending_commission"] += comm

    ambassador_list = sorted(ambassador_map.values(), key=lambda x: x["conversions"], reverse=True)

    return render_template(
        "admin/ambassadors.html",
        total_conversions=total_conversions,
        total_revenue=total_revenue,
        pending_commission=pending_commission,
        paid_commission=paid_commission,
        ambassadors=ambassador_list,
        sales=sales[:50]
    )


@admin_bp.route("/ambassadors/payout/<srid>", methods=["POST"])
def ambassador_payout(srid):
    """Marks all pending commissions for a specific ambassador as Paid."""
    db = get_db()
    clean_srid = srid.strip().upper()
    now = datetime.now(timezone.utc)

    result = db.ambassador_sales.update_many(
        {
            "$or": [{"srid": clean_srid}, {"ambassador_code": clean_srid}],
            "commission_status": {"$ne": "paid"}
        },
        {
            "$set": {
                "commission_status": "paid",
                "payout_completed_at": now,
                "payout_reference": request.form.get("payout_reference", "").strip() or f"MANUAL-PAYOUT-{int(now.timestamp())}"
            }
        }
    )

    flash(f"Successfully processed payout for {clean_srid}! Updated {result.modified_count} sales to Paid status.", "success")
    return redirect(url_for("admin.ambassadors_admin"))


# ==============================================================================
# Faculty & Teacher Management
# ==============================================================================

@admin_bp.route("/teachers", methods=["GET"])
def teachers_list():
    """Renders the Faculty & Teachers management console."""
    db = get_db()
    teacher_docs = list(db.users.find({
        "$or": [{"role": "teacher"}, {"role": "hod"}, {"is_teacher": True}, {"is_hod": True}, {"role": "admin"}]
    }).sort("created_at", -1))

    teachers = [User(doc) for doc in teacher_docs]
    authorized_list = list(db.authorized_teachers.find({}).sort("created_at", -1))

    prefill_email = request.args.get("email", "").strip().lower()
    prefill_user_id = request.args.get("user_id", "").strip()
    prefill_post_role = request.args.get("post_role", "").strip().lower()
    if prefill_post_role not in ("hod", "teacher"):
        prefill_post_role = ""

    prefill_user = User.get_by_id(prefill_user_id) if prefill_user_id else None
    if not prefill_user and prefill_email:
        prefill_user = User.get_by_email(prefill_email)
    if prefill_user and not prefill_email:
        prefill_email = prefill_user.email

    director_docs = list(db.users.find({
        "$or": [
            {"director_approval_status": {"$in": ["pending", "approved", "rejected"]}},
            {"is_director": True},
            {"is_principal": True},
            {"professional_profile.requested_designation": {"$in": ["director", "principal"]}},
        ]
    }).sort("updated_at", -1))
    director_requests = [User(d) for d in director_docs]

    return render_template(
        "admin/teachers.html",
        teachers=teachers,
        authorized_list=authorized_list,
        director_requests=director_requests,
        prefill_email=prefill_email,
        prefill_user_id=prefill_user_id,
        prefill_post_role=prefill_post_role,
        prefill_user=prefill_user,
    )


@admin_bp.route("/directors/<user_id>/decision", methods=["POST"])
def directors_decision(user_id):
    """Approves or declines a College Director or Principal request."""
    if not getattr(current_user, "is_admin", False):
        flash("Access Denied: Super Administrator privileges required.", "danger")
        return redirect(url_for("admin.teachers_list"))

    target = User.get_by_id(user_id)
    if not target:
        flash("User not found.", "warning")
        return redirect(url_for("admin.teachers_list"))

    decision = request.form.get("decision", "").strip().lower()
    req_desig = (target.requested_designation or "").lower()
    inst_official = str((getattr(target, "institutional_profile", {}) or {}).get("official_designation") or "").strip()
    is_principal_req = (req_desig == "principal") or (inst_official.lower() == "principal") or (target.role == "principal")
    final_desig = "principal" if is_principal_req else "director"
    final_label = "Principal" if is_principal_req else "Director"

    if decision == "approve":
        if target.role != "admin":
            target.role = final_desig
        target._data["is_director"] = True
        target._data["is_principal"] = bool(is_principal_req)
        target._data["is_teacher"] = True
        target.director_approval_status = "approved"
        target.hod_college = target.director_college or target.college or target.hod_college
        target.college = target.college or target.hod_college
        target._data["teacher_title"] = f"{final_label} ({target.hod_college or 'College'})"
        target.professional_profile = {
            **dict(getattr(target, "professional_profile", {}) or {}),
            "designation": final_desig,
            "requested_designation": "",
            "institution_name": target.hod_college or target.college,
            "verification_status": "verified",
            "verified_by": getattr(current_user, "email", "admin"),
            "verified_at": datetime.now(timezone.utc),
            "rejection_reason": "",
        }
        target.institutional_profile = {
            **dict(getattr(target, "institutional_profile", {}) or {}),
            "official_designation": inst_official or final_label,
        }
        target.save()
        from models.mongo import Notification
        Notification({
            "recipient_id": str(target.id),
            "sender_id": str(current_user.id),
            "type": "system",
            "title": f"{final_label} Verification Approved",
            "message": f"Admin approved your {final_label} role for {target.hod_college or 'your college'}.",
            "link": "/profile",
        }).save()
        flash(f"🏛️ Approved {target.name} as College {final_label} for {target.hod_college or 'College'}!", "success")
    elif decision == "reject":
        target._data["is_director"] = False
        target._data["is_principal"] = False
        if target.role in ("director", "principal"):
            target.role = "student"
        target.director_approval_status = "rejected"
        target.professional_profile = {
            **dict(getattr(target, "professional_profile", {}) or {}),
            "verification_status": "rejected",
            "rejection_reason": f"{final_label} request declined by Administrator.",
        }
        target.save()
        flash(f"Declined {final_label} request for {target.name}.", "info")
    return redirect(url_for("admin.teachers_list"))


@admin_bp.route("/teachers/assign", methods=["POST"])
def teachers_assign():
    """Appoints a user as Teacher or HOD by their email address and assigned Year."""
    if not getattr(current_user, "is_admin", False):
        flash("Access Denied: Super Administrator privileges required to appoint faculty.", "danger")
        return redirect(url_for("admin.teachers_list"))

    email = request.form.get("email", "").strip().lower()
    title = request.form.get("teacher_title", "").strip() or "Faculty Educator"
    specialization = request.form.get("specialization", "Python & English")
    post_role = request.form.get("post_role", "teacher").strip().lower()
    if post_role not in ("teacher", "hod"):
        post_role = "teacher"
    hod_department = request.form.get("hod_department", "").strip()
    hod_college = request.form.get("hod_college", "").strip()
    if hod_college == "Other":
        hod_college = request.form.get("custom_hod_college", "").strip() or "All"

    raw_assigned_year = request.form.get("assigned_year", "").strip()
    if raw_assigned_year:
        assigned_year = normalize_assigned_year(raw_assigned_year)
        if assigned_year is None:
            flash("Please select a valid Assigned Year (Years 1–4 or All Years).", "danger")
            return redirect(url_for("admin.teachers_list", email=email, post_role=post_role))
    else:
        assigned_year = "all"

    if not email or "@" not in email:
        flash("Please provide a valid email address.", "danger")
        return redirect(url_for("admin.teachers_list"))

    db = get_db()
    now = datetime.now(timezone.utc)
    is_hod_post = post_role == "hod"

    # 1. Upsert in db.authorized_teachers
    db.authorized_teachers.update_one(
        {"email": email},
        {"$set": {
            "email": email,
            "title": title if title != "Faculty Educator" else ("Head of Department (HOD)" if is_hod_post else "Faculty Educator"),
            "specialization": specialization,
            "is_hod": is_hod_post,
            "assigned_year": assigned_year,
            "hod_department": hod_department,
            "hod_college": hod_college,
            "appointed_by": getattr(current_user, "email", "admin"),
            "updated_at": now
        }, "$setOnInsert": {"created_at": now}},
        upsert=True
    )

    User.invalidate_auth_teachers_cache()

    # 2. Update existing user record if already registered
    existing_user = User.get_by_email(email)
    year_label = "All Years" if assigned_year == "all" else f"Year {assigned_year}"
    if existing_user:
        if existing_user.role != "admin":
            existing_user.role = "hod" if is_hod_post else "teacher"
        existing_user._data["is_teacher"] = True
        existing_user._data["is_hod"] = bool(is_hod_post)
        existing_user.assigned_year = assigned_year
        existing_user._data["assigned_year"] = assigned_year
        if is_hod_post:
            existing_user.hod_department = hod_department or existing_user.hod_department or existing_user.branch or "All"
            existing_user.hod_college = hod_college or existing_user.hod_college or "All"
            if title == "Faculty Educator":
                title = f"HOD ({existing_user.hod_department})"
        existing_user._data["teacher_title"] = title
        existing_user.save()
        role_label = "HOD (Head of Department)" if is_hod_post else "Faculty Teacher"
        flash(f"🎉 Successfully designated {existing_user.name} ({email}) as {role_label} ({year_label})!", "success")
    else:
        flash(f"✅ {email} has been pre-authorized ({year_label}). As soon as they sign in, they will receive their assigned post!", "success")

    return redirect(url_for("admin.teachers_list"))


@admin_bp.route("/hods/assign", methods=["POST"])
def hods_assign():
    """Appoints a user as HOD (Head of Department) by email."""
    if not getattr(current_user, "is_admin", False):
        flash("Access Denied: Super Administrator privileges required.", "danger")
        return redirect(url_for("admin.teachers_list"))

    email = request.form.get("email", "").strip().lower()
    department = request.form.get("hod_department", "").strip() or "CSE"
    title = request.form.get("teacher_title", "").strip() or f"HOD ({department})"
    raw_assigned_year = request.form.get("assigned_year", "").strip()
    assigned_year = normalize_assigned_year(raw_assigned_year, default="all")
    if assigned_year is None:
        flash("Invalid Assigned Year selected.", "danger")
        return redirect(url_for("admin.teachers_list"))
    if not email or "@" not in email:
        flash("Please provide a valid email address.", "danger")
        return redirect(url_for("admin.teachers_list"))

    target = User.get_by_email(email)
    if not target:
        flash("User not found with that email.", "warning")
        return redirect(url_for("admin.teachers_list"))

    if target.role != "admin":
        target.role = "hod"
    target._data["is_hod"] = True
    target._data["is_teacher"] = True
    target._data["teacher_title"] = title
    target.hod_department = department
    target.assigned_year = assigned_year
    target._data["assigned_year"] = assigned_year
    target.save()

    db = get_db()
    now = datetime.now(timezone.utc)
    db.authorized_teachers.update_one(
        {"email": email},
        {"$set": {
            "email": email,
            "title": title,
            "is_hod": True,
            "assigned_year": assigned_year,
            "hod_department": department,
            "hod_college": target.hod_college or "All",
            "appointed_by": getattr(current_user, "email", "admin"),
            "updated_at": now,
        }, "$setOnInsert": {"created_at": now}},
        upsert=True
    )
    flash(f"🎓 {target.name} ({email}) appointed as HOD for {department} ({target.assigned_year_label})!", "success")
    return redirect(url_for("admin.teachers_list"))


@admin_bp.route("/hods/remove/<user_id>", methods=["POST"])
def hods_remove(user_id):
    """Revokes HOD post from a user."""
    if not getattr(current_user, "is_admin", False):
        flash("Access Denied: Super Administrator privileges required.", "danger")
        return redirect(url_for("admin.teachers_list"))

    target = User.get_by_id(user_id)
    if not target:
        flash("User not found.", "warning")
        return redirect(url_for("admin.teachers_list"))

    db = get_db()
    target._data["is_hod"] = False
    if target.role == "hod":
        target.role = "teacher" if target._data.get("is_teacher") else "student"
    if target.role == "student":
        target._data["is_teacher"] = False
        target.assigned_year = ""
        target._data["assigned_year"] = ""
        db.authorized_teachers.delete_one({"email": target.email})
    else:
        db.authorized_teachers.update_one({"email": target.email}, {"$set": {"is_hod": False}})
    target.save()
    flash(f"Revoked HOD post for {target.name}.", "info")
    return redirect(url_for("admin.teachers_list"))


@admin_bp.route("/teachers/remove/<user_id>", methods=["POST"])
def teachers_remove(user_id):
    """Demotes a teacher or HOD back to student."""
    if not getattr(current_user, "is_admin", False):
        flash("Access Denied: Super Administrator privileges required.", "danger")
        return redirect(url_for("admin.teachers_list"))

    target_user = User.get_by_id(user_id)
    if not target_user:
        flash("Teacher not found.", "warning")
        return redirect(url_for("admin.teachers_list"))

    if target_user.is_admin:
        flash("Cannot demote an Administrator account from the teacher console.", "danger")
        return redirect(url_for("admin.teachers_list"))

    db = get_db()
    target_user.role = "student"
    target_user._data["is_teacher"] = False
    target_user._data["is_hod"] = False
    target_user.assigned_year = ""
    target_user._data["assigned_year"] = ""
    target_user.save()
    db.authorized_teachers.delete_one({"email": target_user.email})
    User.invalidate_auth_teachers_cache()

    flash(f"Revoked teacher privileges for {target_user.name} ({target_user.email}).", "info")
    return redirect(url_for("admin.teachers_list"))


@admin_bp.route("/users/<user_id>/toggle_teacher", methods=["POST"])
def user_toggle_teacher(user_id):
    """Inline toggle for teacher privileges from user management table."""
    if not getattr(current_user, "is_admin", False):
        flash("Access Denied: Super Administrator privileges required.", "danger")
        return redirect(url_for("admin.users_list"))

    target_user = User.get_by_id(user_id)
    if not target_user:
        flash("User not found.", "warning")
        return redirect(url_for("admin.users_list"))

    if target_user.is_admin:
        flash("Cannot modify Administrator role via toggle.", "danger")
        return redirect(request.referrer or url_for("admin.users_list"))

    db = get_db()
    if target_user.role in ("teacher", "hod") or target_user._data.get("is_teacher") or target_user._data.get("is_hod"):
        target_user.role = "student"
        target_user._data["is_teacher"] = False
        target_user._data["is_hod"] = False
        target_user.assigned_year = ""
        target_user._data["assigned_year"] = ""
        target_user.save()
        db.authorized_teachers.delete_one({"email": target_user.email})
        flash(f"Removed faculty role from {target_user.name}.", "info")
    else:
        assigned_year = normalize_assigned_year(request.form.get("assigned_year", ""), default="all") or "all"
        target_user.role = "teacher"
        target_user._data["is_teacher"] = True
        target_user._data["is_hod"] = False
        target_user.assigned_year = assigned_year
        target_user._data["assigned_year"] = assigned_year
        target_user.save()
        db.authorized_teachers.update_one(
            {"email": target_user.email},
            {"$set": {
                "email": target_user.email,
                "title": "Faculty Instructor",
                "is_hod": False,
                "assigned_year": assigned_year,
                "updated_at": datetime.now(timezone.utc)
            }},
            upsert=True
        )
        flash(f"Granted teacher role to {target_user.name} ({target_user.email})!", "success")

    return redirect(request.referrer or url_for("admin.users_list"))


# ==============================================================================
# Academic Curriculum & Subject Management for College Assessments
# ==============================================================================

@admin_bp.route("/academic/subjects")
def academic_subjects():
    """Lists all college academic subjects across 4 years with filters and test counts."""
    from models.academic_assessment import AcademicSubject, CollegeAssessment, seed_default_academic_curriculum
    db = get_db()
    seed_default_academic_curriculum(db)

    year_filter = request.args.get("year", "all")
    query = {}
    if year_filter in ["1", "2", "3", "4"]:
        query["year"] = str(year_filter)

    subjects = AcademicSubject.find_all(query)
    
    # Enrich with active test counts
    enriched = []
    for s in subjects:
        test_count = db.college_assessments.count_documents({"subject_id": str(s.id)})
        enriched.append({
            "subject": s,
            "test_count": test_count
        })

    teachers = list(db.users.find({
        "$or": [{"role": "teacher"}, {"is_teacher": True}, {"role": "admin"}]
    }))

    return render_template(
        "admin/academic_subjects.html",
        subjects=enriched,
        teachers=teachers,
        year_filter=year_filter
    )


@admin_bp.route("/academic/subjects/create", methods=["POST"])
def academic_subject_create():
    """Creates or updates an academic subject for campus examinations."""
    from models.academic_assessment import AcademicSubject
    name = request.form.get("name", "").strip()
    code = request.form.get("code", "").strip().upper()
    year = request.form.get("year", "1").strip()
    department = request.form.get("department", "Computer Science & Engineering").strip()
    semester = int(request.form.get("semester", 1))
    description = request.form.get("description", "").strip()
    teacher_name = request.form.get("teacher_name", "Department Faculty").strip()
    icon = request.form.get("icon", "book-open").strip()

    if not name or not code:
        flash("Subject name and course code are required.", "danger")
        return redirect(url_for("admin.academic_subjects"))

    subject = AcademicSubject({
        "name": name,
        "code": code,
        "year": year,
        "department": department,
        "semester": semester,
        "description": description,
        "teacher_name": teacher_name,
        "icon": icon,
        "is_active": True
    })
    subject.save()
    flash(f"Successfully registered academic subject '{name}' ({code}) for Year {year}!", "success")
    return redirect(url_for("admin.academic_subjects", year=year))


@admin_bp.route("/academic/subjects/<subject_id>/delete", methods=["POST"])
def academic_subject_delete(subject_id):
    """Deactivates or deletes an academic subject."""
    from models.academic_assessment import AcademicSubject
    subject = AcademicSubject.get_by_id(subject_id)
    if subject:
        name = subject.name
        subject.delete()
        flash(f"Removed academic subject '{name}'.", "info")
    else:
        flash("Subject not found.", "warning")
    return redirect(url_for("admin.academic_subjects"))





