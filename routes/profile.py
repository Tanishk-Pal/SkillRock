"""
SkillSwap Campus — Profile & Skill Management Routes
Handles real profile viewing, editing, and skill additions/removals in MongoDB.
Enforces strict server-side authorization.
"""

import time
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from models import User, Skill, Badge, Session, Connection, SwapRequest
from services.matching import calculate_match_score
from services.ai_service import normalize_skill

profile_bp = Blueprint("profile", __name__)

_SKILLS_CACHE = None
_SKILLS_CACHE_TS = 0.0
_SKILLS_CACHE_TTL = 300.0  # 5 minutes


def _get_cached_skills():
    global _SKILLS_CACHE, _SKILLS_CACHE_TS
    now = time.time()
    if _SKILLS_CACHE is not None and (now - _SKILLS_CACHE_TS < _SKILLS_CACHE_TTL):
        return _SKILLS_CACHE
    skills = Skill.find_all()
    _SKILLS_CACHE = skills
    _SKILLS_CACHE_TS = now
    return skills


@profile_bp.route("/profile")
@login_required
def profile():
    teach_user_skills = current_user.teaching_skills
    learn_user_skills = current_user.learning_skills
    all_skills = _get_cached_skills()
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
        identity=current_user.get_identity_summary(),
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
        identity=target_user.get_identity_summary(),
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


def _notify_reviewers_for_designation(db, applicant, requested_desig, institution, department):
    """Notifies the appropriate authority (HOD, Director, or Admin) when a verification request is submitted."""
    from models.mongo import Notification
    notified_ids = set()
    col_low = (institution or "").strip().lower()
    dept_low = (department or "").strip().lower()

    if requested_desig == "teacher":
        candidates = list(db.users.find({"$or": [{"role": "hod"}, {"is_hod": True}]}))
        for hd in candidates:
            h_col = str(hd.get("hod_college") or hd.get("college") or "").strip().lower()
            h_dept = str(hd.get("hod_department") or hd.get("branch") or "").strip().lower()
            if (not h_col or h_col in (col_low, "all")) and (not h_dept or h_dept in (dept_low, "all")):
                uid = str(hd["_id"])
                if uid not in notified_ids:
                    notified_ids.add(uid)
                    Notification({
                        "recipient_id": uid,
                        "sender_id": str(applicant.id),
                        "type": "system",
                        "title": "New Teacher Verification Request",
                        "message": f"{applicant.name} ({applicant.email}) requested Teacher verification for {institution} • {department}.",
                        "link": "/teacher/assessments?tab=teachers",
                    }).save()
    elif requested_desig == "hod":
        candidates = list(db.users.find({"$or": [{"role": "director"}, {"is_director": True}, {"role": "admin"}, {"is_admin": True}]}))
        for dd in candidates:
            d_col = str(dd.get("director_college") or dd.get("college") or "").strip().lower()
            is_adm = dd.get("role") == "admin" or dd.get("is_admin")
            if is_adm or not d_col or d_col == col_low:
                uid = str(dd["_id"])
                if uid not in notified_ids:
                    notified_ids.add(uid)
                    Notification({
                        "recipient_id": uid,
                        "sender_id": str(applicant.id),
                        "type": "system",
                        "title": "New HOD Verification Request",
                        "message": f"{applicant.name} ({applicant.email}) requested HOD verification for {institution} • {department}.",
                        "link": "/teacher/assessments?tab=director_hods",
                    }).save()
    elif requested_desig in ("director", "principal"):
        candidates = list(db.users.find({"$or": [{"role": "admin"}, {"is_admin": True}]}))
        for ad in candidates:
            uid = str(ad["_id"])
            if uid not in notified_ids:
                notified_ids.add(uid)
                Notification({
                    "recipient_id": uid,
                    "sender_id": str(applicant.id),
                    "type": "system",
                    "title": f"New {requested_desig.title()} Verification Request",
                    "message": f"{applicant.name} ({applicant.email}) requested {requested_desig.title()} verification for {institution}.",
                    "link": "/admin/teachers",
                }).save()


def _revoke_stale_college_privileges(db, user):
    """Clears institutional privileges and authorized_teachers whitelist entry when changing institutions."""
    if not user or user.is_admin:
        return
    user._data["is_teacher"] = False
    user._data["is_hod"] = False
    user._data["is_director"] = False
    user._data["is_principal"] = False
    user.role = "student"
    if user.email:
        db.authorized_teachers.delete_many({"email": user.email.lower()})
        User.invalidate_auth_teachers_cache()


@profile_bp.route("/profile/edit", methods=["GET", "POST"])
@login_required
def edit_profile():
    from models.mongo import (
        get_db,
        VALID_DESIGNATIONS,
        PRIVILEGED_DESIGNATIONS,
        _slugify_institution,
        normalize_assigned_year,
    )
    db = get_db()
    identity = current_user.get_identity_summary()

    if request.method == "POST":
        has_designation_field = "designation" in request.form
        raw_desig = (request.form.get("designation") or current_user.effective_designation or "student").strip().lower()
        if raw_desig not in VALID_DESIGNATIONS:
            flash("Invalid designation selected.", "danger")
            return render_template("edit_profile.html", user=current_user, identity=identity), 400

        if raw_desig == "admin" and not current_user.is_admin:
            flash("Access Denied: Administrator designation cannot be self-assigned.", "danger")
            return render_template("edit_profile.html", user=current_user, identity=identity), 403

        name = request.form.get("name", "").strip()
        if not name:
            flash("Full Name is required.", "warning")
            return render_template("edit_profile.html", user=current_user, identity=identity), 400

        college_sel = request.form.get("college", "").strip()
        custom_college = request.form.get("custom_college", "").strip()
        institution = custom_college if college_sel == "Other" else college_sel
        bio = request.form.get("bio", "").strip()
        avatar_seed = request.form.get("avatar_seed", "").strip()
        academic_session = request.form.get("academic_session", "").strip() or identity.get("academic_session") or "2026-27"

        # Legacy simple form fallback (if caller didn't send designation field)
        if not has_designation_field:
            current_user.name = name
            current_user.college = institution or current_user.college
            current_user.branch = request.form.get("branch", "").strip() or current_user.branch
            current_user.year = request.form.get("year", "").strip() or current_user.year
            current_user.bio = bio or current_user.bio
            current_user.avatar_seed = avatar_seed or current_user.avatar_seed
            current_user.save()
            flash("Profile updated successfully!", "success")
            return redirect(url_for("profile.profile"))

        if not institution:
            flash("Institution / College is required.", "warning")
            return render_template("edit_profile.html", user=current_user, identity=identity), 400

        prev_effective_desig = current_user.effective_designation
        prev_inst = (identity.get("institution_name") or "").strip().lower()
        institution_changed = bool(prev_inst and prev_inst != institution.strip().lower())

        prof = dict(getattr(current_user, "professional_profile", {}) or {})
        stu_prof = dict(getattr(current_user, "student_profile", {}) or {})
        tch_prof = dict(getattr(current_user, "teacher_profile", {}) or {})
        inst_prof = dict(getattr(current_user, "institutional_profile", {}) or {})

        # Validate & parse designation-specific fields
        if raw_desig == "student":
            degree = request.form.get("degree", "").strip()
            branch = request.form.get("branch", "").strip()
            year = request.form.get("year", "").strip()
            try:
                semester = int(request.form.get("semester") or 0)
            except (TypeError, ValueError):
                semester = 0
            raw_adm = request.form.get("admission_year", "").strip()
            raw_grad = request.form.get("graduation_year", "").strip()
            admission_year = int(raw_adm) if raw_adm.isdigit() else None
            graduation_year = int(raw_grad) if raw_grad.isdigit() else None

            if not degree or not branch or not year or semester < 1 or semester > 8:
                flash("Students must provide Degree, Branch/Department, Current Year, and Semester (1–8).", "warning")
                return render_template("edit_profile.html", user=current_user, identity=identity), 400
            if admission_year and (admission_year < 1990 or admission_year > 2040):
                flash("Please enter a valid Admission Year.", "warning")
                return render_template("edit_profile.html", user=current_user, identity=identity), 400
            if graduation_year and admission_year and graduation_year < admission_year:
                flash("Expected Graduation Year cannot be earlier than Admission Year.", "warning")
                return render_template("edit_profile.html", user=current_user, identity=identity), 400

            academic_changed = (
                (current_user.college or "").strip().lower() != institution.strip().lower()
                or (current_user.branch or "").strip().lower() != branch.strip().lower()
                or (current_user.year or "").strip() != year
                or current_user.semester != semester
            )
            matched_hod = _find_matching_hod(db, institution, branch, year=year)
            new_hod_id = str(matched_hod.id) if matched_hod else ""
            new_hod_name = matched_hod.name if matched_hod else f"HOD ({institution} - {branch})"

            # If user had no institutional privileges (student), keep student role; never erase admin
            if not current_user.is_admin and prev_effective_desig == "student":
                current_user.role = "student"

            current_user.name = name
            current_user.college = institution
            current_user.branch = branch
            current_user.year = year
            current_user.semester = semester
            current_user.assigned_hod_id = new_hod_id
            current_user.assigned_hod_name = new_hod_name
            if academic_changed or current_user.hod_approval_status in ("not_submitted", "rejected", ""):
                current_user.hod_approval_status = "pending"
                current_user.hod_rejection_reason = ""
                current_user.hod_reviewed_at = None
                prof["verification_status"] = "pending"
            elif current_user.hod_approval_status == "approved":
                prof["verification_status"] = "verified"

            stu_prof.update({
                "degree": degree,
                "branch": branch,
                "year": year,
                "semester": semester,
                "admission_year": admission_year,
                "graduation_year": graduation_year,
            })
            prof.update({
                "designation": "student",
                "requested_designation": "",
                "institution_id": _slugify_institution(institution),
                "institution_name": institution,
                "department": branch,
                "academic_session": academic_session,
            })
            current_user.student_profile = stu_prof
            current_user.professional_profile = prof

        elif raw_desig == "teacher":
            department = request.form.get("teacher_department", "").strip() or request.form.get("branch", "").strip()
            faculty_position = request.form.get("faculty_position", "").strip()
            subjects_raw = request.form.get("subjects_taught", "").strip()
            subjects = [s.strip() for s in subjects_raw.split(",") if s.strip()]
            teaching_years = [y.strip() for y in request.form.getlist("teaching_years") if y.strip() in ("1", "2", "3", "4")]
            teaching_sems = []
            for s_val in request.form.get("teaching_semesters", "").split(","):
                s_val = s_val.strip()
                if s_val.isdigit() and 1 <= int(s_val) <= 8:
                    teaching_sems.append(int(s_val))

            if not department or not faculty_position or not subjects or not teaching_years:
                flash("Teachers must provide Department, Faculty Position, at least one Subject, and Teaching Year(s).", "warning")
                return render_template("edit_profile.html", user=current_user, identity=identity), 400

            current_user.name = name
            current_user.college = institution
            current_user.branch = department
            current_user.faculty_profile_completed = True
            tch_prof.update({
                "faculty_position": faculty_position,
                "department": department,
                "subjects": subjects,
                "teaching_years": teaching_years,
                "teaching_semesters": teaching_sems,
                "academic_session": academic_session,
            })
            current_user.teacher_profile = tch_prof

            already_verified_teacher = current_user.is_teacher and not current_user.is_hod and not current_user.is_director and not institution_changed
            if current_user.is_admin or already_verified_teacher:
                if current_user.is_teacher and not current_user.is_admin:
                    current_user.hod_college = institution
                    current_user.hod_department = department
                    current_user._data["teacher_title"] = faculty_position
                    current_user.assigned_year = "all" if len(teaching_years) > 1 else teaching_years[0]
                prof.update({
                    "designation": current_user.effective_designation,
                    "requested_designation": "",
                    "institution_id": _slugify_institution(institution),
                    "institution_name": institution,
                    "department": department,
                    "academic_session": academic_session,
                    "verification_status": "verified",
                })
            else:
                # Requires HOD verification (either unverified user or changing institution)
                if institution_changed and not current_user.is_admin:
                    _revoke_stale_college_privileges(db, current_user)
                current_user.hod_college = institution
                current_user.hod_department = department
                current_user.assigned_year = "all" if len(teaching_years) > 1 else teaching_years[0]
                current_user.faculty_requested_post = "teacher"
                current_user.faculty_request_status = "pending"
                prof.update({
                    "requested_designation": "teacher",
                    "institution_id": _slugify_institution(institution),
                    "institution_name": institution,
                    "department": department,
                    "academic_session": academic_session,
                    "verification_status": "pending",
                    "rejection_reason": "",
                })
                _notify_reviewers_for_designation(db, current_user, "teacher", institution, department)
            current_user.professional_profile = prof

        elif raw_desig == "hod":
            department = request.form.get("hod_department", "").strip() or request.form.get("branch", "").strip()
            official_designation = request.form.get("official_designation_hod", "").strip() or "Head of Department"
            subjects_raw = request.form.get("hod_subjects_taught", "").strip()
            subjects = [s.strip() for s in subjects_raw.split(",") if s.strip()]
            teaching_years = [y.strip() for y in request.form.getlist("hod_teaching_years") if y.strip() in ("1", "2", "3", "4")]

            if not department:
                flash("HOD must provide the Department under their leadership.", "warning")
                return render_template("edit_profile.html", user=current_user, identity=identity), 400

            current_user.name = name
            current_user.college = institution
            current_user.branch = department
            current_user.faculty_profile_completed = True
            inst_prof.update({
                "official_designation": official_designation,
                "department": department,
                "academic_session": academic_session,
            })
            current_user.institutional_profile = inst_prof
            if subjects or teaching_years:
                tch_prof.update({
                    "department": department,
                    "subjects": subjects,
                    "teaching_years": teaching_years,
                    "academic_session": academic_session,
                })
                current_user.teacher_profile = tch_prof

            already_verified_hod = current_user.is_hod and not institution_changed
            if current_user.is_admin or already_verified_hod:
                current_user.hod_college = institution
                current_user.hod_department = department
                prof.update({
                    "designation": current_user.effective_designation,
                    "requested_designation": "",
                    "institution_id": _slugify_institution(institution),
                    "institution_name": institution,
                    "department": department,
                    "academic_session": academic_session,
                    "verification_status": "verified",
                })
            else:
                if institution_changed and not current_user.is_admin:
                    _revoke_stale_college_privileges(db, current_user)
                current_user.hod_college = institution
                current_user.hod_department = department
                current_user.faculty_requested_post = "hod"
                current_user.faculty_request_status = "pending"
                prof.update({
                    "requested_designation": "hod",
                    "institution_id": _slugify_institution(institution),
                    "institution_name": institution,
                    "department": department,
                    "academic_session": academic_session,
                    "verification_status": "pending",
                    "rejection_reason": "",
                })
                _notify_reviewers_for_designation(db, current_user, "hod", institution, department)
            current_user.professional_profile = prof

        elif raw_desig in ("director", "principal"):
            default_off = "Principal" if raw_desig == "principal" else "Director"
            official_designation = request.form.get("official_designation_leadership", "").strip() or default_off
            responsibilities = request.form.get("responsibilities", "").strip()
            if not official_designation:
                flash("Official Designation is required.", "warning")
                return render_template("edit_profile.html", user=current_user, identity=identity), 400

            current_user.name = name
            current_user.college = institution
            current_user.faculty_profile_completed = True
            inst_prof.update({
                "official_designation": official_designation,
                "responsibilities": responsibilities,
                "academic_session": academic_session,
            })
            current_user.institutional_profile = inst_prof

            already_verified_leader = (
                (current_user.is_principal if raw_desig == "principal" else (current_user.is_director and not current_user.is_principal))
                and not institution_changed
            )
            if current_user.is_admin or already_verified_leader:
                current_user.director_college = institution
                current_user.hod_college = institution
                prof.update({
                    "designation": current_user.effective_designation,
                    "requested_designation": "",
                    "institution_id": _slugify_institution(institution),
                    "institution_name": institution,
                    "academic_session": academic_session,
                    "verification_status": "verified",
                })
            else:
                if institution_changed and not current_user.is_admin:
                    _revoke_stale_college_privileges(db, current_user)
                current_user.director_college = institution
                current_user.director_approval_status = "pending"
                prof.update({
                    "requested_designation": raw_desig,
                    "institution_id": _slugify_institution(institution),
                    "institution_name": institution,
                    "academic_session": academic_session,
                    "verification_status": "pending",
                    "rejection_reason": "",
                })
                _notify_reviewers_for_designation(db, current_user, raw_desig, institution, "")
            current_user.professional_profile = prof

        elif raw_desig == "admin" and current_user.is_admin:
            official_designation = request.form.get("official_designation_leadership", "").strip() or "Platform Administrator"
            current_user.name = name
            current_user.college = institution
            inst_prof.update({
                "official_designation": official_designation,
                "responsibilities": request.form.get("responsibilities", "").strip(),
                "academic_session": academic_session,
            })
            current_user.institutional_profile = inst_prof
            prof.update({
                "designation": "admin",
                "requested_designation": "",
                "institution_id": _slugify_institution(institution),
                "institution_name": institution,
                "academic_session": academic_session,
                "verification_status": "verified",
            })
            current_user.professional_profile = prof

        if bio is not None:
            current_user.bio = bio
        if avatar_seed:
            current_user.avatar_seed = avatar_seed

        current_user.save()
        if raw_desig in PRIVILEGED_DESIGNATIONS and current_user.requested_designation == raw_desig:
            flash(f"Profile saved! Verification request for {raw_desig.title()} at {institution} submitted for authorized approval.", "info")
        elif raw_desig == "student" and current_user.hod_approval_status == "pending":
            flash(f"Profile saved! Your academic details are queued for HOD verification at {institution}.", "info")
        else:
            flash("Profile updated successfully!", "success")
        return redirect(url_for("profile.profile"))

    return render_template("edit_profile.html", user=current_user, identity=identity)


def _find_matching_hod(db, college, branch, year=None):
    """Automatically locates the best-matching HOD for a student's College + Branch + Year."""
    import re as _re
    hod_docs = list(db.users.find({"$or": [{"role": "hod"}, {"is_hod": True}]}))
    c_low = (college or "").strip().lower()
    b_low = (branch or "").strip().lower()
    m_yr = _re.search(r"([1-4])", str(year or ""))
    stu_year_str = m_yr.group(1) if m_yr else ""
    best_user = None
    best_score = -1
    for d in hod_docs:
        h = User(d)
        hc = (h.hod_college or "all").strip().lower()
        hb = (h.hod_department or "all").strip().lower()
        c_match = (hc == c_low) or (hc in ("", "all", "all colleges"))
        b_match = (hb == b_low) or (hb in ("", "all", "all branches"))
        if not (c_match and b_match):
            continue
        h_year = h.effective_year_scope
        if h_year != "all":
            if not stu_year_str or h_year != stu_year_str:
                continue
        score = (
            (2 if hc == c_low else 0)
            + (2 if hb == b_low else 0)
            + (3 if (stu_year_str and h_year == stu_year_str) else 0)
        )
        if score > best_score:
            best_score = score
            best_user = h
    return best_user


@profile_bp.route("/profile/academic-setup", methods=["GET", "POST"])
@login_required
def academic_setup():
    """Post-login student academic profile setup (Name, College, Year, Semester, Branch)."""
    from models.mongo import get_db
    db = get_db()
    next_url = (request.form.get("next") or request.args.get("next") or "").strip()

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        college_sel = request.form.get("college", "").strip()
        custom_college = request.form.get("custom_college", "").strip()
        college = custom_college if college_sel == "Other" else college_sel
        year = request.form.get("year", "").strip()
        branch = request.form.get("branch", "").strip()
        try:
            semester = int(request.form.get("semester") or 0)
        except (TypeError, ValueError):
            semester = 0

        if not name or not college or not year or not branch or semester < 1 or semester > 8:
            flash("Please fill in your Name, College, Year, Semester (1-8), and Branch.", "warning")
            return render_template("academic_setup.html", user=current_user, next_url=next_url)

        matched_hod = _find_matching_hod(db, college, branch, year=year)
        new_hod_id = str(matched_hod.id) if matched_hod else ""
        new_hod_name = matched_hod.name if matched_hod else f"HOD ({college} - {branch})"

        # Reset approval to pending whenever academic identity changes
        changed = (
            current_user.college != college
            or current_user.year != year
            or current_user.semester != semester
            or current_user.branch != branch
        )
        current_user.name = name
        current_user.college = college
        current_user.year = year
        current_user.semester = semester
        current_user.branch = branch
        current_user.assigned_hod_id = new_hod_id
        current_user.assigned_hod_name = new_hod_name
        degree = request.form.get("degree", "").strip() or (current_user.student_profile or {}).get("degree") or "B.Tech"
        from models.mongo import _slugify_institution
        current_user.student_profile = {
            **dict(getattr(current_user, "student_profile", {}) or {}),
            "degree": degree,
            "branch": branch,
            "year": year,
            "semester": semester,
        }
        prof_upd = {
            **dict(getattr(current_user, "professional_profile", {}) or {}),
            "designation": "student",
            "institution_id": _slugify_institution(college),
            "institution_name": college,
            "department": branch,
        }
        if changed or current_user.hod_approval_status in ("not_submitted", "rejected", ""):
            current_user.hod_approval_status = "pending"
            current_user.hod_rejection_reason = ""
            current_user.hod_reviewed_at = None
            prof_upd["verification_status"] = "pending"
        current_user.professional_profile = prof_upd
        current_user.save()

        flash(
            f"✅ Academic profile saved! Automatically routed to {new_hod_name} for verification.",
            "success",
        )
        if next_url and next_url.startswith("/") and not next_url.startswith("//"):
            return redirect(next_url)
        if not current_user.has_interests:
            return redirect(url_for("learning.onboarding_interests"))
        return redirect(url_for("profile.profile"))

    return render_template("academic_setup.html", user=current_user, next_url=next_url)


@profile_bp.route("/profile/faculty-setup", methods=["GET", "POST"])
@login_required
def faculty_setup():
    """Post-login onboarding for Teachers, HODs, and College Directors (College, Branch, Year)."""
    from models.mongo import normalize_assigned_year
    post_choice = (request.form.get("post_choice") or request.args.get("post") or "").strip().lower()
    if post_choice not in ("teacher", "hod", "director", "principal"):
        if getattr(current_user, "is_principal", False):
            post_choice = "principal"
        elif getattr(current_user, "is_director", False) or current_user.director_approval_status in ("pending", "approved"):
            post_choice = "director"
        elif getattr(current_user, "is_hod", False):
            post_choice = "hod"
        else:
            post_choice = "teacher"

    if request.method == "POST":
        name = request.form.get("name", "").strip() or current_user.name
        college_sel = request.form.get("college", "").strip()
        custom_college = request.form.get("custom_college", "").strip()
        college = custom_college if college_sel == "Other" else college_sel
        branch = request.form.get("branch", "CSE").strip() or "CSE"
        assigned_year = normalize_assigned_year(request.form.get("assigned_year", "all"), default="all")

        if not name or not college:
            flash("Please enter your Name and select your College.", "warning")
            return render_template("faculty_setup.html", user=current_user, post_choice=post_choice)

        current_user.name = name
        current_user.college = college
        current_user.faculty_profile_completed = True

        if post_choice in ("director", "principal"):
            from models.mongo import _slugify_institution
            official_lbl = "Principal" if post_choice == "principal" else "Director"
            current_user.director_college = college
            current_user.institutional_profile = {
                **dict(getattr(current_user, "institutional_profile", {}) or {}),
                "official_designation": official_lbl,
            }
            prof_d = {
                **dict(getattr(current_user, "professional_profile", {}) or {}),
                "institution_id": _slugify_institution(college),
                "institution_name": college,
            }
            if not getattr(current_user, "is_director", False):
                current_user.director_approval_status = "pending"
                prof_d["requested_designation"] = post_choice
                prof_d["verification_status"] = "pending"
                current_user.professional_profile = prof_d
                current_user.save()
                flash(f"🏛️ {official_lbl} request for '{college}' submitted! Once SkillRock Admin approves you, you can appoint HODs for any Branch and Year.", "success")
                return redirect(url_for("profile.faculty_setup", post=post_choice))
            prof_d["designation"] = post_choice
            prof_d["verification_status"] = "verified"
            current_user.professional_profile = prof_d
            current_user.save()
            flash(f"✅ {official_lbl} profile updated for {college}.", "success")
            return redirect(url_for("teacher.assessments_dashboard", tab="director_hods"))

        from models.mongo import _slugify_institution
        current_user.branch = branch
        current_user.hod_department = branch
        current_user.hod_college = college
        current_user.assigned_year = assigned_year
        current_user.year = "All Years" if assigned_year == "all" else f"Year {assigned_year}"
        current_user.faculty_requested_post = post_choice
        yr_list = ["1", "2", "3", "4"] if assigned_year == "all" else [str(assigned_year)]
        if post_choice == "hod":
            current_user.institutional_profile = {
                **dict(getattr(current_user, "institutional_profile", {}) or {}),
                "official_designation": "Head of Department",
                "department": branch,
            }
        else:
            current_user.teacher_profile = {
                **dict(getattr(current_user, "teacher_profile", {}) or {}),
                "department": branch,
                "teaching_years": yr_list,
            }
        if post_choice == "hod" and not getattr(current_user, "is_hod", False) and not getattr(current_user, "is_admin", False):
            current_user.faculty_request_status = "pending"
            current_user.professional_profile = {
                **dict(getattr(current_user, "professional_profile", {}) or {}),
                "requested_designation": "hod",
                "institution_id": _slugify_institution(college),
                "institution_name": college,
                "department": branch,
                "verification_status": "pending",
            }
            current_user.save()
            flash(f"🎓 HOD registration submitted for {college} ({branch})! Your College Director can now approve you directly from Director Desk.", "success")
            return redirect(url_for("profile.faculty_setup", post="hod"))

        if post_choice == "teacher" and not getattr(current_user, "is_teacher", False) and not getattr(current_user, "is_hod", False) and not getattr(current_user, "is_admin", False):
            current_user.professional_profile = {
                **dict(getattr(current_user, "professional_profile", {}) or {}),
                "requested_designation": "teacher",
                "institution_id": _slugify_institution(college),
                "institution_name": college,
                "department": branch,
                "verification_status": "pending",
            }
            from models.mongo import get_db, Notification, normalize_assigned_year as _norm_yr
            current_user.faculty_request_status = "pending"
            current_user.save()
            db_inst = get_db()
            yr_lbl = "All Years" if assigned_year == "all" else f"Year {assigned_year}"
            # Notify matching HOD(s) in the same college & branch (and matching year scope)
            hod_candidates = list(db_inst.users.find({"$or": [{"role": "hod"}, {"is_hod": True}]}))
            notified_ids = set()
            for hd in hod_candidates:
                h_col = str(hd.get("hod_college") or hd.get("college") or "").strip().lower()
                h_dept = str(hd.get("hod_department") or hd.get("branch") or "").strip().lower()
                h_yr = _norm_yr(hd.get("assigned_year"), default="all")
                col_ok = (not h_col) or (h_col in (college.lower(), "all"))
                dept_ok = (not h_dept) or (h_dept in (branch.lower(), "all"))
                yr_ok = (h_yr == "all") or (assigned_year == "all") or (h_yr == assigned_year)
                if col_ok and dept_ok and yr_ok and str(hd["_id"]) not in notified_ids:
                    notified_ids.add(str(hd["_id"]))
                    Notification({
                        "recipient_id": str(hd["_id"]),
                        "sender_id": str(current_user.id),
                        "type": "system",
                        "title": "New Teacher Approval Request",
                        "message": f"{current_user.name} ({current_user.email}) registered as Teacher for {college} • {branch} ({yr_lbl}).",
                        "link": "/teacher/assessments?tab=teachers",
                    }).save()
            flash(f"👨‍🏫 Teacher registration submitted for {college} ({branch})! Your HOD has been notified for one-click approval.", "success")
            return redirect(url_for("profile.faculty_setup", post="teacher"))

        current_user.save()

        if getattr(current_user, "is_teacher", False) or getattr(current_user, "is_hod", False) or getattr(current_user, "is_admin", False):
            flash(f"✅ Faculty profile saved ({college} • {branch} • {'All Years' if assigned_year == 'all' else 'Year ' + assigned_year}).", "success")
            return redirect(url_for("teacher.assessments_dashboard"))

        flash(f"✅ Details saved for {college} ({branch}). Your HOD or Admin can grant Teacher/HOD access from Faculty Management.", "info")
        return redirect(url_for("profile.profile"))

    return render_template("faculty_setup.html", user=current_user, post_choice=post_choice)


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
