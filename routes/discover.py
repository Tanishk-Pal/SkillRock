"""
SkillSwap Campus — Discover Students Route
Discovers real students from MongoDB and computes match scores dynamically.
"""

import re
from flask import Blueprint, render_template, request
from flask_login import current_user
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
        connections=connections
    )
