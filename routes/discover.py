"""
SkillSwap Campus — Discover Students Route
Discovers real students from MongoDB and computes match scores dynamically.
"""

import re
from datetime import datetime, timezone
from flask import Blueprint, render_template, request, jsonify, abort, redirect, url_for, flash
from flask_login import current_user, login_required
from models import get_db, User, Connection, SwapRequest
from models.mongo import _to_obj_id
from services.matching import calculate_match_score

discover_bp = Blueprint("discover", __name__)

DISCOVER_USER_PROJECTION = {
    "name": 1,
    "email": 1,
    "college": 1,
    "branch": 1,
    "year": 1,
    "role": 1,
    "is_teacher": 1,
    "is_hod": 1,
    "is_admin": 1,
    "assigned_year": 1,
    "avatar_seed": 1,
    "google_picture": 1,
    "teaching_skills": 1,
    "learning_skills": 1,
    "created_at": 1,
}


@discover_bp.route("/discover")
def discover():
    # Filter parameters
    query = request.args.get("q", "").strip().lower()
    selected_college = request.args.get("college", "").strip()
    selected_branch = request.args.get("branch", "").strip()
    active_tab = request.args.get("tab", "discover").strip()

    # Query students except current user from MongoDB with filter pushdown & projection
    base_query = {}
    if current_user.is_authenticated and current_user.id:
        base_query = {"_id": {"$ne": _to_obj_id(current_user.id)}}

    db = get_db()
    colleges = sorted({c for c in db.users.distinct("college", base_query) if isinstance(c, str) and c})
    branches = sorted({b for b in db.users.distinct("branch", base_query) if isinstance(b, str) and b})

    mongo_query = dict(base_query)
    if selected_college:
        mongo_query["college"] = {"$regex": f"^{re.escape(selected_college)}$", "$options": "i"}
    if selected_branch:
        mongo_query["branch"] = {"$regex": f"^{re.escape(selected_branch)}$", "$options": "i"}
    if query:
        safe_q = re.escape(query)
        mongo_query["$or"] = [
            {"name": {"$regex": safe_q, "$options": "i"}},
            {"college": {"$regex": safe_q, "$options": "i"}},
            {"branch": {"$regex": safe_q, "$options": "i"}},
            {"teaching_skills.name": {"$regex": safe_q, "$options": "i"}},
            {"learning_skills.name": {"$regex": safe_q, "$options": "i"}},
        ]

    all_users = User.find_all(mongo_query, limit=120, projection=DISCOVER_USER_PROJECTION)

    # Exchange requests & connections for the merged experience
    received_requests = []
    sent_requests = []
    connections = []
    connected_user_ids = set()
    pending_outgoing_ids = set()
    pending_incoming_ids = set()

    if current_user.is_authenticated and current_user.id:
        received_requests = SwapRequest.find_by_receiver(current_user.id)
        sent_requests = SwapRequest.find_by_sender(current_user.id)
        connections = Connection.find_by_user(current_user.id)
        my_id_str = str(current_user.id)
        for c in connections:
            u1 = str(getattr(c, "user1_id", ""))
            u2 = str(getattr(c, "user2_id", ""))
            connected_user_ids.add(u2 if u1 == my_id_str else u1)
        pending_outgoing_ids = {
            str(getattr(r, "receiver_id", ""))
            for r in sent_requests
            if getattr(r, "status", "") == "pending"
        }
        pending_incoming_ids = {
            str(getattr(r, "sender_id", ""))
            for r in received_requests
            if getattr(r, "status", "") == "pending"
        }

    # Calculate match scores and filter
    student_cards = []
    for user in all_users:
        if current_user.is_authenticated:
            match_data = calculate_match_score(current_user, user)
            score = match_data["score"]
            reasons = match_data["reasons"]
            b_teaches_a_wants = match_data["b_teaches_a_wants"]
            a_teaches_b_wants = match_data["a_teaches_b_wants"]
        else:
            score = 0
            reasons = ["Log in to view compatibility based on your skills."]
            b_teaches_a_wants = []
            a_teaches_b_wants = []

        teach_skills = [s.name for s in user.teaching_skills]
        learn_skills = [s.name for s in user.learning_skills]

        # Apply search query (matches skill name, user name, college, branch)
        if query:
            match_text = f"{user.name} {user.college} {user.branch} {' '.join(teach_skills)} {' '.join(learn_skills)}".lower()
            if query not in match_text:
                continue

        # Apply college filter
        if selected_college and user.college.lower() != selected_college.lower():
            continue

        # Apply branch filter
        if selected_branch and user.branch.lower() != selected_branch.lower():
            continue

        # Check follow/connection status with current user (Instant in-memory lookup)
        is_conn = False
        is_pending_outgoing = False
        is_pending_incoming = False
        if current_user.is_authenticated and current_user.id:
            uid_str = str(user.id)
            if uid_str in connected_user_ids:
                is_conn = True
            else:
                if uid_str in pending_outgoing_ids:
                    is_pending_outgoing = True
                if uid_str in pending_incoming_ids:
                    is_pending_incoming = True

        student_cards.append({
            "user": user,
            "score": score,
            "reasons": reasons,
            "teach_skills": teach_skills,
            "learn_skills": learn_skills,
            "b_teaches_a_wants": b_teaches_a_wants,
            "a_teaches_b_wants": a_teaches_b_wants,
            "is_connected": is_conn,
            "is_pending": is_pending_outgoing,
            "is_pending_outgoing": is_pending_outgoing,
            "is_pending_incoming": is_pending_incoming
        })

    # Sort by compatibility score descending
    student_cards.sort(key=lambda x: x["score"], reverse=True)

    is_hod_viewer = bool(current_user.is_authenticated and getattr(current_user, "is_hod", False))
    hod_year_scope = getattr(current_user, "effective_year_scope", "all") if is_hod_viewer else "all"

    return render_template(
        "discover.html",
        student_cards=student_cards,
        colleges=colleges,
        branches=branches,
        query=query,
        selected_college=selected_college,
        selected_branch=selected_branch,
        active_tab=active_tab,
        received_requests=received_requests,
        sent_requests=sent_requests,
        connections=connections,
        is_hod_viewer=is_hod_viewer,
        hod_year_scope=hod_year_scope,
    )


@discover_bp.route("/discover/promote-teacher/<user_id>", methods=["POST"])
@login_required
def promote_teacher(user_id):
    """
    Allows an HOD to promote an eligible peer on Skill Exchange (/discover)
    to Teacher at the HOD's assigned Year, granting Teacher Workspace access.
    Strictly denied (HTTP 403) for all non-HOD users.
    """
    is_ajax = (
        request.is_json
        or request.headers.get("X-Requested-With") == "XMLHttpRequest"
        or "application/json" in (request.headers.get("Accept") or "")
    )
    if not getattr(current_user, "is_hod", False):
        if is_ajax:
            return jsonify({"success": False, "error": "Access Denied: HOD privileges required."}), 403
        abort(403)

    target = User.get_by_id(user_id)
    if not target:
        if is_ajax:
            return jsonify({"success": False, "error": "User not found."}), 404
        abort(404)

    if target.is_admin or target.is_hod or target.is_teacher:
        msg = "This user already holds an Admin, HOD, or Teacher role."
        if is_ajax:
            return jsonify({"success": False, "error": msg}), 400
        flash(msg, "warning")
        return redirect(url_for("discover.discover"))

    hod_year = getattr(current_user, "effective_year_scope", "all") or "all"
    target.role = "teacher"
    target._data["is_teacher"] = True
    target._data["is_hod"] = False
    target.assigned_year = hod_year
    target._data["assigned_year"] = hod_year
    if not target._data.get("teacher_title"):
        target._data["teacher_title"] = "Faculty Teacher"
    target.save()

    db = get_db()
    now = datetime.now(timezone.utc)
    db.authorized_teachers.update_one(
        {"email": target.email},
        {"$set": {
            "email": target.email,
            "title": target._data.get("teacher_title", "Faculty Teacher"),
            "is_hod": False,
            "assigned_year": hod_year,
            "hod_department": getattr(current_user, "hod_department", "") or "",
            "hod_college": getattr(current_user, "hod_college", "") or "",
            "appointed_by": getattr(current_user, "email", "hod"),
            "updated_at": now,
        }, "$setOnInsert": {"created_at": now}},
        upsert=True
    )
    User._user_cache.pop(str(target.id), None)
    User.invalidate_auth_teachers_cache()

    year_label = target.assigned_year_label or ("All Years" if hod_year == "all" else f"Year {hod_year}")
    msg = f"{target.name} promoted to Teacher ({year_label}) with Teacher Workspace access."
    if is_ajax:
        return jsonify({
            "success": True,
            "user_id": str(target.id),
            "role_badge": "Teacher",
            "assigned_year": hod_year,
            "assigned_year_label": year_label,
            "message": msg,
        })

    flash(msg, "success")
    return redirect(url_for("discover.discover"))


@discover_bp.route("/discover/demote-teacher/<user_id>", methods=["POST"])
@login_required
def demote_teacher(user_id):
    """
    Allows an HOD (or Admin) to demote a Teacher back to Student from Skill Exchange (/discover).
    Strictly denied (HTTP 403) for non-HOD/non-Admin users.
    """
    is_ajax = (
        request.is_json
        or request.headers.get("X-Requested-With") == "XMLHttpRequest"
        or "application/json" in (request.headers.get("Accept") or "")
    )
    if not (getattr(current_user, "is_hod", False) or getattr(current_user, "is_admin", False)):
        if is_ajax:
            return jsonify({"success": False, "error": "Access Denied: HOD or Admin privileges required."}), 403
        abort(403)

    target = User.get_by_id(user_id)
    if not target:
        if is_ajax:
            return jsonify({"success": False, "error": "User not found."}), 404
        abort(404)

    if target.is_admin or target.is_hod:
        msg = "Cannot demote an Admin or HOD from Skill Exchange."
        if is_ajax:
            return jsonify({"success": False, "error": msg}), 400
        flash(msg, "warning")
        return redirect(url_for("discover.discover"))

    target.role = "student"
    target._data["is_teacher"] = False
    target._data["is_hod"] = False
    target.assigned_year = ""
    target._data["assigned_year"] = ""
    target.save()

    db = get_db()
    db.authorized_teachers.delete_one({"email": target.email})
    User._user_cache.pop(str(target.id), None)
    User.invalidate_auth_teachers_cache()

    msg = f"{target.name} has been demoted to Student."
    if is_ajax:
        return jsonify({"success": True, "user_id": str(target.id), "message": msg})
    flash(msg, "info")
    return redirect(url_for("discover.discover"))
