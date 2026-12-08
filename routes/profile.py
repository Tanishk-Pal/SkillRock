"""
SkillSwap Campus — Profile & Skill Management Routes
Handles real profile viewing, editing, and skill additions/removals in MongoDB.
Enforces strict server-side authorization.
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from models import User, Skill, Badge, Session, Connection, SwapRequest
from services.matching import calculate_match_score
from services.ai_service import normalize_skill

profile_bp = Blueprint("profile", __name__)

@profile_bp.route("/profile")
@login_required
def profile():
    teach_user_skills = current_user.teaching_skills
    learn_user_skills = current_user.learning_skills
    all_skills = Skill.find_all()
    earned_badges = current_user.badges
    all_system_badges = Badge.get_all()

    # User's completed sessions count from MongoDB
    completed_sessions_count = Session.count({
        "$or": [{"teacher_id": str(current_user.id)}, {"learner_id": str(current_user.id)}],
        "status": "completed"
    })

    connections_count = Connection.count({
        "$or": [{"user1_id": str(current_user.id)}, {"user2_id": str(current_user.id)}]
    })

    return render_template(
        "profile.html",
        user=current_user,
        is_own_profile=True,
        teach_user_skills=teach_user_skills,
        learn_user_skills=learn_user_skills,
        all_skills=all_skills,
        earned_badges=earned_badges,
        all_system_badges=all_system_badges,
        completed_sessions_count=completed_sessions_count,
        connections_count=connections_count
    )


@profile_bp.route("/profile/<user_id>")
def view_user_profile(user_id):
    if current_user.is_authenticated and str(current_user.id) == str(user_id):
        return redirect(url_for("profile.profile"))

    target_user = User.get_by_id(user_id)
    if not target_user:
        flash("Student profile not found.", "warning")
        return redirect(url_for("discover.discover"))

    teach_user_skills = target_user.teaching_skills
    learn_user_skills = target_user.learning_skills
    earned_badges = target_user.badges
    all_system_badges = Badge.get_all()

    completed_sessions_count = Session.count({
        "$or": [{"teacher_id": str(target_user.id)}, {"learner_id": str(target_user.id)}],
        "status": "completed"
    })

    connections_count = Connection.count({
        "$or": [{"user1_id": str(target_user.id)}, {"user2_id": str(target_user.id)}]
    })

    match_info = None
    is_connected = False
    is_pending_sent = False
    is_pending_received = False

    if current_user.is_authenticated and current_user.id:
        match_info = calculate_match_score(current_user, target_user)
        conn = Connection.find_between(current_user.id, target_user.id)
        if conn:
            is_connected = True
        else:
            req_sent = SwapRequest.find_pending_between(current_user.id, target_user.id)
            if req_sent:
                is_pending_sent = True
            else:
                req_rec = SwapRequest.find_pending_between(target_user.id, current_user.id)
                if req_rec:
                    is_pending_received = True

    return render_template(
        "profile.html",
        user=target_user,
        is_own_profile=False,
        teach_user_skills=teach_user_skills,
        learn_user_skills=learn_user_skills,
        earned_badges=earned_badges,
        all_system_badges=all_system_badges,
        completed_sessions_count=completed_sessions_count,
        connections_count=connections_count,
        match_info=match_info,
        is_connected=is_connected,
        is_pending_sent=is_pending_sent,
        is_pending_received=is_pending_received
    )


@profile_bp.route("/profile/edit", methods=["GET", "POST"])
@login_required
def edit_profile():
    if request.method == "POST":
        current_user.name = request.form.get("name", "").strip() or current_user.name
        current_user.college = request.form.get("college", "").strip() or current_user.college
        current_user.branch = request.form.get("branch", "").strip() or current_user.branch
        current_user.year = request.form.get("year", "").strip() or current_user.year
        current_user.bio = request.form.get("bio", "").strip() or current_user.bio
        current_user.avatar_seed = request.form.get("avatar_seed", "").strip() or current_user.avatar_seed

        current_user.save()
        flash("Profile updated successfully!", "success")
        return redirect(url_for("profile.profile"))

    return render_template("edit_profile.html", user=current_user)


@profile_bp.route("/profile/academic-setup", methods=["GET", "POST"])
@login_required
def academic_setup():
    """Post-login student academic profile setup (Name, Year, Semester, Branch, Assigned HOD)."""
    from models.mongo import get_db
    db = get_db()
    hod_docs = list(db.users.find({"$or": [{"role": "hod"}, {"is_hod": True}]}).sort("name", 1))
    hods = [User(d) for d in hod_docs]
    next_url = (request.form.get("next") or request.args.get("next") or "").strip()

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        year = request.form.get("year", "").strip()
        branch = request.form.get("branch", "").strip()
        assigned_hod_id = request.form.get("assigned_hod_id", "").strip()
        try:
            semester = int(request.form.get("semester") or 0)
        except (TypeError, ValueError):
            semester = 0

        if not name or not year or not branch or semester < 1 or semester > 8:
            flash("Please fill in your Name, Year, Semester (1-8), and Branch.", "warning")
            return render_template("academic_setup.html", user=current_user, hods=hods, next_url=next_url)

        hod_user = User.get_by_id(assigned_hod_id) if assigned_hod_id else None
        if not hod_user or not (hod_user.is_hod or hod_user.is_admin):
            flash("Please select a valid HOD for verification.", "warning")
            return render_template("academic_setup.html", user=current_user, hods=hods, next_url=next_url)

        # Reset approval to pending whenever academic identity or assigned HOD changes
        changed = (
            current_user.year != year
            or current_user.semester != semester
            or current_user.branch != branch
            or current_user.assigned_hod_id != str(hod_user.id)
        )
        current_user.name = name
        current_user.year = year
        current_user.semester = semester
        current_user.branch = branch
        current_user.assigned_hod_id = str(hod_user.id)
        current_user.assigned_hod_name = hod_user.name
        if changed or current_user.hod_approval_status in ("not_submitted", "rejected", ""):
            current_user.hod_approval_status = "pending"
            current_user.hod_rejection_reason = ""
            current_user.hod_reviewed_at = None
        current_user.save()

        flash(
            f"✅ Academic profile saved and sent to HOD {hod_user.name} for verification!",
            "success",
        )
        if next_url and next_url.startswith("/") and not next_url.startswith("//"):
            return redirect(next_url)
        if not current_user.has_interests:
            return redirect(url_for("learning.onboarding_interests"))
        return redirect(url_for("profile.profile"))

    return render_template("academic_setup.html", user=current_user, hods=hods, next_url=next_url)


@profile_bp.route("/skills/quick-setup", methods=["POST"])
@login_required
def quick_setup_skills():
    """
    On-demand interactive Skill Swap setup.
    Allows students to quickly configure skills they can teach and want to learn
    when they first enter the Campus Skill Swap section.
    """
    if request.is_json:
        data = request.get_json() or {}
        teach_list = data.get("teaching_skills", [])
        learn_list = data.get("learning_skills", [])
    else:
        teach_list = request.form.getlist("teaching_skills")
        if not teach_list and request.form.get("teaching_skills"):
            teach_list = [s.strip() for s in request.form.get("teaching_skills").split(",") if s.strip()]
        learn_list = request.form.getlist("learning_skills")
        if not learn_list and request.form.get("learning_skills"):
            learn_list = [s.strip() for s in request.form.get("learning_skills").split(",") if s.strip()]

    added_teach = 0
    added_learn = 0

    for s in teach_list:
        s_norm = normalize_skill(s) or s.strip().title()
        if s_norm:
            if current_user.add_skill(s_norm, skill_type="teach", proficiency="Intermediate"):
                added_teach += 1

    for s in learn_list:
        s_norm = normalize_skill(s) or s.strip().title()
        if s_norm:
            if current_user.add_skill(s_norm, skill_type="learn", proficiency="Beginner"):
                added_learn += 1

    if request.is_json:
        return {
            "success": True,
            "message": f"Saved! Added {added_teach} teaching and {added_learn} learning skills.",
            "teaching_count": len(current_user.teaching_skills),
            "learning_count": len(current_user.learning_skills)
        }

    flash("Your Skill Swap profile has been updated! You can now connect and exchange knowledge with campus peers.", "success")
    return redirect(request.referrer or url_for("discover.discover"))


@profile_bp.route("/skills/add", methods=["POST"])
@login_required
def add_skill():
    skill_input = request.form.get("skill_name", "").strip()
    skill_type = request.form.get("skill_type", "teach").strip().lower()
    proficiency = request.form.get("proficiency", "Intermediate").strip()

    if not skill_input:
        flash("Please enter a skill name.", "warning")
        return redirect(url_for("profile.profile"))

    if skill_type not in ["teach", "learn"]:
        skill_type = "teach"

    normalized_name = normalize_skill(skill_input)
    if not normalized_name:
        normalized_name = skill_input.title()

    # Prevent duplicates using MongoDB user document method
    added = current_user.add_skill(normalized_name, skill_type=skill_type, proficiency=proficiency)
    if added:
        flash(f"Added '{normalized_name}' to your {skill_type.title()} skills!", "success")
    else:
        flash(f"'{normalized_name}' is already in your {skill_type.title()} skills list.", "info")

    return redirect(url_for("profile.profile"))


@profile_bp.route("/skills/remove/<path:user_skill_id>", methods=["POST"])
@login_required
def remove_skill(user_skill_id):
    skill_type = request.form.get("skill_type", "teach").strip().lower()
    removed = current_user.remove_skill(user_skill_id, skill_type=skill_type)
    if not removed and skill_type == "teach":
        # Try learn as fallback
        removed = current_user.remove_skill(user_skill_id, skill_type="learn")

    if removed:
        flash(f"Removed '{user_skill_id}' from your skills list.", "info")
    else:
        flash("Skill was not found in your profile.", "warning")

    return redirect(url_for("profile.profile"))


# ==============================================================================
# Appearance Settings (Light / Dark Theme)
# ==============================================================================

@profile_bp.route("/settings/appearance", methods=["GET", "POST"])
@profile_bp.route("/api/appearance", methods=["GET", "POST"])
def appearance_settings():
    """
    Dedicated Appearance Settings endpoint.
    Provides immediate Light and Dark mode switching, persisted to both
    MongoDB user profile (for logged in students) and client localStorage.
    """
    if request.method == "POST":
        data = request.get_json(silent=True) or request.form or {}
        new_theme = data.get("theme", "").strip().lower()
        if new_theme not in ["light", "dark"]:
            new_theme = "light"

        if current_user.is_authenticated:
            current_user.theme = new_theme
            current_user.save()

        if request.is_json or request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return {"success": True, "theme": new_theme}

        flash(f"Appearance updated to {new_theme.capitalize()} mode.", "success")
        return redirect(url_for("profile.appearance_settings"))

    current_theme = getattr(current_user, "theme", "dark") if current_user.is_authenticated else "dark"
    return render_template("settings/appearance.html", current_theme=current_theme)
