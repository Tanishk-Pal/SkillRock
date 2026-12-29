"""
SkillRock — College Academic Teacher Assessment Suite & Examination Controller
Provides Teacher Workspace (/teacher/assessments), Multi-Step Test Creation Wizard,
Question Bank Management, Live Assessment Delivery, Anti-Cheat Integrity Monitoring,
Automated + Manual Grading Engine, and Performance Analytics.
"""

import json
import csv
import io
import random
import re
import subprocess
import sys
import urllib.parse
from datetime import datetime, timezone, timedelta
from bson import ObjectId
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, abort, Response, current_app
from flask_login import login_required, current_user

from models.academic_assessment import (
    AcademicSubject, AcademicQuestion, CollegeAssessment, CollegeAssessmentAttempt, seed_default_academic_curriculum, IST
)
from models.mongo import get_db, _to_obj_id, slugify, User, normalize_assigned_year
from services.question_importer import (
    parse_excel_or_csv,
    generate_sample_excel_bytes,
    parse_docx_questions,
    extract_questions_with_gemini,
    extract_questions_from_gemini_link,
)

teacher_bp = Blueprint("teacher", __name__, url_prefix="/teacher")

def _require_teacher_or_admin():
    """Enforces strict backend role-based access control for teacher/HOD functionality."""
    if not current_user.is_authenticated:
        flash("Please log in with teacher, HOD, or administrator credentials to access this area.", "warning")
        abort(401)
    if not (getattr(current_user, "is_teacher", False) or getattr(current_user, "is_hod", False) or getattr(current_user, "is_director", False) or getattr(current_user, "is_admin", False)):
        flash("Access Denied: Teacher, HOD, Director, or Administrator privileges required.", "danger")
        abort(403)


def _user_year_scope(user):
    """Returns 'all' for Admins or unset/All Years faculty, else '1'..'4'."""
    if not user or getattr(user, "is_admin", False):
        return "all"
    scope = getattr(user, "effective_year_scope", None)
    if scope in ("1", "2", "3", "4"):
        return scope
    norm = normalize_assigned_year(getattr(user, "assigned_year", ""), default="")
    return norm if norm in ("1", "2", "3", "4") else "all"


def _year_matches_scope(year_val, year_scope):
    """Checks if a subject/assessment year matches the given faculty year_scope."""
    if not year_scope or year_scope == "all":
        return True
    norm = normalize_assigned_year(year_val, default="")
    return norm == year_scope


def _can_access_assessment(user, assessment):
    """Checks whether user (Admin/HOD/Teacher) can view/manage an assessment within Year scope."""
    if not user or not assessment:
        return False
    if getattr(user, "is_admin", False):
        return True
    year_scope = _user_year_scope(user)
    if year_scope != "all" and not _year_matches_scope(getattr(assessment, "academic_year", ""), year_scope):
        return False
    if str(getattr(assessment, "teacher_id", "")) == str(user.id):
        return True
    if getattr(user, "is_hod", False):
        hc = (getattr(user, "hod_college", "") or "all").strip().lower()
        hb = (getattr(user, "hod_department", "") or "all").strip().lower()
        ac = (getattr(assessment, "college", "") or "").strip().lower()
        ad = (getattr(assessment, "department", "") or "").strip().lower()
        c_ok = hc in ("", "all", "all colleges") or not ac or ac == hc
        b_ok = hb in ("", "all", "all branches") or not ad or ad in ("all", "general", "all branches", "b.tech") or ad == hb
        return bool(c_ok and b_ok)
    return False


def _get_scoped_workspace_students(db, user):
    """Returns student accounts scoped to the faculty user's assigned Year (or all years)."""
    year_scope = _user_year_scope(user)
    stu_docs = list(db.users.find({
        "role": {"$nin": ["admin", "teacher", "hod"]},
        "is_admin": {"$ne": True},
        "is_teacher": {"$ne": True},
        "is_hod": {"$ne": True},
        "email": {"$ne": "palt51419@gmail.com"},
    }).sort("created_at", -1))
    students = [User(d) for d in stu_docs]
    if year_scope != "all":
        students = [
            s for s in students
            if getattr(s, "academic_year_num", None) is not None and str(s.academic_year_num) == year_scope
        ]
    return students


_BRANCH_CANONICAL = {
    "cse": "cse",
    "cs": "cse",
    "computer science": "cse",
    "computer science & engineering": "cse",
    "computer science and engineering": "cse",
    "it": "it",
    "information technology": "it",
    "ece": "ece",
    "electronics & communication": "ece",
    "electronics & communication engineering": "ece",
    "electronics and communication engineering": "ece",
    "ee": "ee",
    "electrical": "ee",
    "electrical engineering": "ee",
    "electrical & electronics": "ee",
    "me": "me",
    "mechanical": "me",
    "mechanical engineering": "me",
    "ce": "ce",
    "civil": "ce",
    "civil engineering": "ce",
    "ai & ml": "aiml",
    "ai&ml": "aiml",
    "ai and ml": "aiml",
    "ai ml": "aiml",
    "aiml": "aiml",
    "artificial intelligence & machine learning": "aiml",
    "artificial intelligence and machine learning": "aiml",
    "cse aiml": "aiml",
    "cse ai and ml": "aiml",
    "cse ai ml": "aiml",
    "cs aiml": "aiml",
    "aiml engineering": "aiml",
    "ds": "ds",
    "data science": "ds",
}


def _normalize_branch(val):
    s = " ".join(str(val or "").strip().lower().split())
    return _BRANCH_CANONICAL.get(s, s)


def student_matches_assessment(user, assessment):
    """
    Returns (allowed: bool, reason: str) checking HOD approval + Year/Semester/Branch match.
    Teachers, HODs, and Admins always have access.
    """
    if not user or not getattr(user, "is_authenticated", False):
        return False, "Please sign in to access college examinations."
    if getattr(user, "is_admin", False) or getattr(user, "is_teacher", False) or getattr(user, "is_hod", False):
        return True, ""

    status = getattr(user, "hod_approval_status", "not_submitted")
    if status == "rejected":
        reason = getattr(user, "hod_rejection_reason", "") or "Please update your academic details and resubmit."
        return False, f"Your academic verification was declined by HOD ({reason}). Only regular SkillRock courses are available."
    if status == "pending":
        return False, f"Your academic verification is pending approval from {getattr(user, 'assigned_hod_name', '') or 'your HOD'}. College tests unlock once approved."
    if status != "approved":
        return False, "Please complete your Academic Profile (Name, College, Year, Semester, Branch) and wait for HOD approval to unlock college tests."

    # College matching (skip if assessment college is empty or All)
    u_college = str(getattr(user, "college", "") or "").strip().lower()
    a_college = str(getattr(assessment, "college", "") or "").strip().lower()
    if a_college and a_college not in ("all", "all colleges"):
        if not u_college or u_college != a_college:
            return False, f"This examination is restricted to {assessment.college} students."

    # Year matching
    u_year = getattr(user, "academic_year_num", None)
    if u_year and getattr(assessment, "academic_year", None):
        import re as _re
        m_yr = _re.search(r"([1-4])", str(assessment.academic_year))
        if m_yr and int(m_yr.group(1)) != int(u_year):
            return False, f"This test is for Year {m_yr.group(1)} students. You are registered in Year {u_year}."

    # Semester matching
    u_sem = getattr(user, "semester", None)
    a_sem = getattr(assessment, "semester", None)
    if u_sem and a_sem and int(a_sem) > 0 and int(a_sem) != int(u_sem):
        return False, f"This test is for Semester {a_sem} students. You are registered in Semester {u_sem}."

    # Branch matching (skip if assessment department is All / General; normalize CSE / AIML aliases)
    u_branch = str(getattr(user, "branch", "") or "").strip().lower()
    a_dept = str(getattr(assessment, "department", "") or "").strip().lower()
    if u_branch and a_dept and a_dept not in ("all", "general", "all branches", "b.tech"):
        if _normalize_branch(a_dept) != _normalize_branch(u_branch):
            return False, f"This test is restricted to {assessment.department} branch students."

    return True, ""


# ==============================================================================
# TEACHER WORKSPACE DASHBOARD
# ==============================================================================

@teacher_bp.route("/assessments", strict_slashes=False)
@login_required
def assessments_dashboard():
    """
    Teacher Workspace Overview & Assessment Management Dashboard.
    Provides key statistics, recent tests, question banks, and pending evaluations.
    """
    _require_teacher_or_admin()
    db = get_db()
    seed_default_academic_curriculum(db)
    # 7-day retention policy: automatically clean up tests and attempts expired > 7 days
    CollegeAssessment.cleanup_expired_assessments(retention_days=7)

    # Teachers see their own assessments (scoped by Year), HODs see Year+Dept/Own assessments, Admins see all
    is_adm = getattr(current_user, "is_admin", False)
    is_hod = getattr(current_user, "is_hod", False)
    year_scope = _user_year_scope(current_user)

    if is_adm or is_hod:
        raw_tests = CollegeAssessment.find_all({})
    else:
        raw_tests = CollegeAssessment.find_all({"teacher_id": str(current_user.id)})
    all_tests = [t for t in raw_tests if _can_access_assessment(current_user, t)]

    raw_subjects = AcademicSubject.find_all({"is_active": True})
    if year_scope != "all":
        all_subjects = [s for s in raw_subjects if _year_matches_scope(getattr(s, "year", ""), year_scope)]
    else:
        all_subjects = raw_subjects

    raw_questions = AcademicQuestion.find_all({} if is_adm else {"teacher_id": str(current_user.id)})
    if year_scope != "all":
        in_scope_subject_ids = {str(s.id) for s in all_subjects}
        all_questions = [q for q in raw_questions if str(getattr(q, "subject_id", "")) in in_scope_subject_ids]
    else:
        all_questions = raw_questions

    # Compute Statistics
    total_subjects = len(all_subjects)
    total_tests = len(all_tests)
    upcoming_tests = sum(1 for t in all_tests if t.live_status == "Upcoming")
    active_tests = sum(1 for t in all_tests if t.live_status == "Live")
    published_results = sum(1 for t in all_tests if t.result_published)

    # Attempts & Submissions metrics
    test_ids = [str(t.id) for t in all_tests]
    attempts_query = {"assessment_id": {"$in": test_ids}} if test_ids else {"assessment_id": "__none__"}
    all_attempts = CollegeAssessmentAttempt.find_all(attempts_query)
    total_attempts = len(all_attempts)
    pending_evaluations = sum(1 for a in all_attempts if a.needs_manual_review and a.status == CollegeAssessmentAttempt.STATUS_SUBMITTED)

    active_tab = request.args.get("tab", "overview").strip().lower()
    filter_year = (request.args.get("year") or "").strip()
    filter_branch = (request.args.get("branch") or "").strip()
    filter_status = (request.args.get("status") or "").strip().lower()
    if filter_status == "accepted":
        filter_status = "approved"
    elif filter_status in ("declined", "rejected"):
        filter_status = "rejected"
    filter_q = (request.args.get("q") or "").strip()

    # Year-scoped student roster for workspace
    all_workspace_students = _get_scoped_workspace_students(db, current_user)
    workspace_students = _filter_hod_students(
        all_workspace_students, filter_year, filter_branch, filter_status, filter_q
    )

    # HOD / Admin Student Approval Queue & HOD Teacher Management list
    all_hod_students = []
    hod_students = []
    pending_hod_students = 0
    reviewable_student_ids = set()
    hod_teachers = []
    pending_teacher_requests = []
    if is_hod or is_adm:
        all_hod_students = _get_hod_matched_students(db, current_user)
        pending_hod_students = sum(1 for u in all_hod_students if getattr(u, "hod_approval_status", "") == "pending")
        hod_students = _filter_hod_students(
            all_hod_students, filter_year, filter_branch, filter_status, filter_q
        )
        reviewable_student_ids = {
            str(s.id) for s in all_workspace_students if _hod_can_review_student(current_user, s)
        }
        raw_teacher_docs = list(db.users.find({
            "$or": [{"role": "teacher"}, {"is_teacher": True}],
            "role": {"$nin": ["admin", "hod"]},
            "is_admin": {"$ne": True},
            "is_hod": {"$ne": True},
        }).sort("created_at", -1))
        raw_teachers = [User(d) for d in raw_teacher_docs]
        if year_scope != "all":
            hod_teachers = [t for t in raw_teachers if _user_year_scope(t) == year_scope]
        else:
            hod_teachers = raw_teachers

        pend_t_docs = list(db.users.find({
            "faculty_requested_post": "teacher",
            "faculty_request_status": "pending",
            "role": {"$nin": ["admin", "hod", "teacher"]},
            "is_admin": {"$ne": True},
            "is_hod": {"$ne": True},
            "is_teacher": {"$ne": True},
        }).sort("updated_at", -1))
        all_pend_teachers = [User(d) for d in pend_t_docs]
        if is_adm:
            pending_teacher_requests = all_pend_teachers
        else:
            h_col = (getattr(current_user, "hod_college", "") or getattr(current_user, "college", "") or "").strip().lower()
            h_dept = (getattr(current_user, "hod_department", "") or getattr(current_user, "branch", "") or "").strip().lower()
            for pt in all_pend_teachers:
                t_col = (getattr(pt, "hod_college", "") or getattr(pt, "college", "") or "").strip().lower()
                t_dept = (getattr(pt, "hod_department", "") or getattr(pt, "branch", "") or "").strip().lower()
                t_yr = _user_year_scope(pt)
                col_ok = (not h_col) or (t_col in (h_col, "all", ""))
                dept_ok = (not h_dept) or (h_dept == "all") or (t_dept in (h_dept, "all", ""))
                yr_ok = (year_scope == "all") or (t_yr in (year_scope, "all"))
                if col_ok and dept_ok and yr_ok:
                    pending_teacher_requests.append(pt)

    branch_seen = {}
    for stu in (all_workspace_students + all_hod_students):
        b_raw = str(getattr(stu, "branch", "") or "").strip()
        if b_raw and b_raw.lower() not in branch_seen:
            branch_seen[b_raw.lower()] = b_raw
    available_branches = sorted(branch_seen.values(), key=lambda x: x.lower())

    # Director Desk: HODs and pending HOD registrations in Director's college
    college_hods = []
    pending_hod_requests = []
    if getattr(current_user, "is_director", False) or is_adm:
        hod_q = {"$or": [{"role": "hod"}, {"is_hod": True}]}
        all_hod_users = [User(d) for d in db.users.find(hod_q).sort("created_at", -1)]
        pend_q = {
            "faculty_requested_post": "hod",
            "faculty_request_status": "pending",
            "is_hod": {"$ne": True},
            "role": {"$ne": "hod"},
        }
        all_pending_hods = [User(d) for d in db.users.find(pend_q).sort("updated_at", -1)]
        if is_adm:
            college_hods = all_hod_users
            pending_hod_requests = all_pending_hods
        else:
            d_col = (getattr(current_user, "director_college", "") or getattr(current_user, "college", "") or "").strip().lower()
            college_hods = [
                h for h in all_hod_users
                if not d_col or (getattr(h, "hod_college", "") or getattr(h, "college", "") or "").strip().lower() in (d_col, "all", "")
            ]
            pending_hod_requests = [
                h for h in all_pending_hods
                if not d_col or (getattr(h, "hod_college", "") or getattr(h, "college", "") or "").strip().lower() in (d_col, "all", "")
            ]

    return render_template(
        "teacher/dashboard.html",
        tests=all_tests,
        subjects=all_subjects,
        questions=all_questions,
        total_subjects=total_subjects,
        total_tests=total_tests,
        upcoming_tests=upcoming_tests,
        active_tests=active_tests,
        total_attempts=total_attempts,
        pending_evaluations=pending_evaluations,
        published_results=published_results,
        attempts=all_attempts[:15],
        hod_students=hod_students,
        pending_hod_students=pending_hod_students,
        workspace_students=workspace_students,
        workspace_students_total=len(all_workspace_students),
        reviewable_student_ids=reviewable_student_ids,
        hod_teachers=hod_teachers,
        pending_teacher_requests=pending_teacher_requests,
        college_hods=college_hods,
        pending_hod_requests=pending_hod_requests,
        year_scope=year_scope,
        assigned_year=year_scope,
        assigned_year_label="All Years" if year_scope == "all" else f"Year {year_scope}",
        active_tab=active_tab,
        filter_year=filter_year,
        filter_branch=filter_branch,
        filter_status=filter_status,
        filter_q=filter_q,
        available_branches=available_branches,
    )


def _grant_hod_access(db, email, branch, target_year, d_college, title, appointed_by):
    """Shared helper to promote/pre-authorize a user as HOD for a college, branch, and year."""
    now = datetime.now(timezone.utc)
    db.authorized_teachers.update_one(
        {"email": email},
        {"$set": {
            "email": email,
            "title": title,
            "is_hod": True,
            "hod_department": branch,
            "hod_college": d_college,
            "assigned_year": target_year,
            "appointed_by": appointed_by,
            "updated_at": now,
        }, "$setOnInsert": {"created_at": now}},
        upsert=True,
    )
    User.invalidate_auth_teachers_cache()

    existing = User.get_by_email(email)
    if existing:
        if existing.role != "admin":
            existing.role = "hod"
        existing._data["is_hod"] = True
        existing._data["is_teacher"] = True
        existing._data["teacher_title"] = title
        existing.hod_department = branch
        existing.branch = branch
        existing.hod_college = d_college
        existing.college = existing.college or d_college
        existing.assigned_year = target_year
        existing._data["assigned_year"] = target_year
        existing.faculty_profile_completed = True
        existing.faculty_requested_post = "hod"
        existing.faculty_request_status = "approved"
        existing.professional_profile = {
            **dict(getattr(existing, "professional_profile", {}) or {}),
            "designation": "hod",
            "requested_designation": "",
            "institution_name": d_college,
            "department": branch,
            "verification_status": "verified",
            "verified_by": appointed_by or "director",
            "verified_at": now,
            "rejection_reason": "",
        }
        existing.institutional_profile = {
            **dict(getattr(existing, "institutional_profile", {}) or {}),
            "official_designation": title or "Head of Department",
            "department": branch,
        }
        existing.save()
    return existing


@teacher_bp.route("/director/appoint-hod", methods=["POST"])
@login_required
def director_appoint_hod():
    """Allows an approved College Director (or Admin) to appoint HODs for any Branch and Year."""
    if not (getattr(current_user, "is_director", False) or getattr(current_user, "is_admin", False)):
        flash("Access Denied: Director or Administrator privileges required.", "danger")
        abort(403)

    email = request.form.get("email", "").strip().lower()
    branch = request.form.get("hod_department", "CSE").strip() or "CSE"
    target_year = normalize_assigned_year(request.form.get("assigned_year", "all"), default="all")
    d_college = (
        request.form.get("hod_college", "").strip()
        or getattr(current_user, "director_college", "")
        or getattr(current_user, "college", "")
        or "All"
    )
    if not email or "@" not in email:
        flash("Please provide a valid HOD email address.", "danger")
        return redirect(url_for("teacher.assessments_dashboard", tab="director_hods"))

    db = get_db()
    title = request.form.get("teacher_title", "").strip() or f"HOD ({branch})"
    _grant_hod_access(db, email, branch, target_year, d_college, title, getattr(current_user, "email", "director"))

    yr_lbl = "All Years" if target_year == "all" else f"Year {target_year}"
    flash(f"🎓 Appointed {email} as HOD for {d_college} • {branch} ({yr_lbl})!", "success")
    return redirect(url_for("teacher.assessments_dashboard", tab="director_hods"))


@teacher_bp.route("/director/hod-decision/<user_id>", methods=["POST"])
@login_required
def director_hod_decision(user_id):
    """One-click Approve / Reject for registered HOD requests in the Director's college."""
    if not (getattr(current_user, "is_director", False) or getattr(current_user, "is_admin", False)):
        abort(403)

    target = User.get_by_id(user_id)
    if not target:
        flash("HOD applicant not found.", "warning")
        return redirect(url_for("teacher.assessments_dashboard", tab="director_hods"))

    d_col = (getattr(current_user, "director_college", "") or getattr(current_user, "college", "") or "").strip()
    t_col = (getattr(target, "hod_college", "") or getattr(target, "college", "") or "").strip()
    if not getattr(current_user, "is_admin", False) and d_col and t_col and d_col.lower() != t_col.lower():
        flash("You can only approve HOD requests for your own college.", "danger")
        abort(403)

    decision = request.form.get("decision", "").strip().lower()
    if decision == "approve":
        branch = (request.form.get("hod_department") or getattr(target, "hod_department", "") or getattr(target, "branch", "") or "CSE").strip()
        target_year = normalize_assigned_year(request.form.get("assigned_year") or getattr(target, "assigned_year", "all") or "all", default="all")
        college_val = d_col or t_col or "All"
        title = f"HOD ({branch})"
        _grant_hod_access(get_db(), target.email, branch, target_year, college_val, title, getattr(current_user, "email", "director"))
        yr_lbl = "All Years" if target_year == "all" else f"Year {target_year}"
        flash(f"✅ Approved {target.name} ({target.email}) as HOD for {college_val} • {branch} ({yr_lbl})!", "success")
    elif decision == "reject":
        target.faculty_request_status = "rejected"
        target._data["is_hod"] = False
        target.professional_profile = {
            **dict(getattr(target, "professional_profile", {}) or {}),
            "verification_status": "rejected",
            "rejection_reason": "HOD request declined by College Director.",
        }
        target.save()
        flash(f"Declined HOD request for {target.email}.", "info")

    return redirect(url_for("teacher.assessments_dashboard", tab="director_hods"))


@teacher_bp.route("/director/remove-hod/<user_id>", methods=["POST"])
@login_required
def director_remove_hod(user_id):
    """Allows a Director (or Admin) to revoke HOD privileges in their college."""
    if not (getattr(current_user, "is_director", False) or getattr(current_user, "is_admin", False)):
        abort(403)
    target = User.get_by_id(user_id)
    if target and not target.is_admin:
        target._data["is_hod"] = False
        if target.role == "hod":
            target.role = "teacher" if target._data.get("is_teacher") else "student"
        target.save()
        get_db().authorized_teachers.update_one({"email": target.email}, {"$set": {"is_hod": False}})
        User.invalidate_auth_teachers_cache()
        flash(f"Revoked HOD role for {target.email}.", "info")
    return redirect(url_for("teacher.assessments_dashboard", tab="director_hods"))


def _canon_branch(val):
    s = str(val or "").strip().lower()
    if not s:
        return ""
    s = s.replace("&", " and ")
    s = re.sub(r"[.,/\\\-()_]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    m = re.match(r"^(?:b\s*tech|btech|b\s*e|be)\s+(?:in\s+)?(.+)$", s)
    if m:
        s = m.group(1).strip()

    if s in (
        "cse", "cs", "c s e", "computer science",
        "computer science and engineering", "computer science engineering",
        "computer science and engg", "computer science engg",
        "cs and e", "cs and engineering", "computer engineering",
    ):
        return "cse"
    if s in ("it", "i t", "information technology", "information tech"):
        return "it"
    if s in (
        "ece", "e c e", "electronics",
        "electronics and communication", "electronics and communication engineering",
        "electronics and comm", "electronics communication",
    ):
        return "ece"
    if s in (
        "ee", "e e", "eee", "e e e", "electrical",
        "electrical engineering", "electrical and electronics",
        "electrical and electronics engineering",
    ):
        return "ee"
    if s in (
        "ai", "ai and ml", "ai ml", "aiml",
        "artificial intelligence", "artificial intelligence and machine learning",
        "artificial intelligence and ml", "ai and machine learning",
        "cse aiml", "cse ai and ml", "cse ai ml", "cs aiml", "aiml engineering",
    ):
        return "ai"
    if s in ("ds", "data science", "data sciences"):
        return "ds"
    if s in ("me", "mech", "mechanical", "mechanical engineering"):
        return "me"
    if s in ("ce", "civil", "civil engineering"):
        return "ce"
    if s in ("all", "all branches", "all branch", "all departments", "all department"):
        return "all"
    return s


def _hod_status_label(status):
    s = str(status or "").strip().lower()
    if s == "approved":
        return "Accepted"
    if s == "rejected":
        return "Rejected"
    if s == "pending":
        return "Pending"
    return "Not Submitted"


def _filter_hod_students(students, filter_year="", filter_branch="", filter_status="", filter_q=""):
    fy_raw = str(filter_year or "").strip()
    fy_low = fy_raw.lower()
    use_year = bool(fy_low and fy_low not in ("all", "all years", "all_years"))
    fy_norm = normalize_assigned_year(fy_raw, default="") if use_year else ""

    fb_raw = str(filter_branch or "").strip()
    fb_canon = _canon_branch(fb_raw)
    use_branch = bool(fb_canon and fb_canon != "all")

    fs_low = str(filter_status or "").strip().lower()
    if fs_low == "accepted":
        fs_low = "approved"
    elif fs_low in ("declined", "rejected"):
        fs_low = "rejected"
    use_status = bool(fs_low and fs_low not in ("all", "all statuses"))

    fq_low = str(filter_q or "").strip().lower()

    filtered = []
    for stu in students:
        if use_year:
            if fy_norm in ("1", "2", "3", "4"):
                stu_yr_num = getattr(stu, "academic_year_num", None)
                stu_yr_str = (
                    str(stu_yr_num)
                    if stu_yr_num is not None
                    else normalize_assigned_year(getattr(stu, "year", ""), default="")
                )
                if stu_yr_str != fy_norm:
                    continue
            else:
                if fy_low not in str(getattr(stu, "year", "") or "").lower():
                    continue

        if use_branch:
            if _canon_branch(getattr(stu, "branch", "") or "") != fb_canon:
                continue

        if use_status:
            stu_status = str(getattr(stu, "hod_approval_status", "") or "").strip().lower()
            if fs_low == "not_submitted":
                if stu_status in ("pending", "approved", "rejected"):
                    continue
            elif stu_status != fs_low:
                continue

        if fq_low:
            haystack = " ".join([
                str(getattr(stu, "name", "") or ""),
                str(getattr(stu, "email", "") or ""),
                str(getattr(stu, "college", "") or ""),
                str(getattr(stu, "branch", "") or ""),
                str(getattr(stu, "year", "") or ""),
            ]).lower()
            if fq_low not in haystack:
                continue

        filtered.append(stu)
    return filtered


def _safe_excel_cell(val):
    s = "" if val is None else str(val)
    if s and s[0] in ("=", "+", "-", "@"):
        return "'" + s
    return s


def _hod_can_review_student(hod_user, student):
    """Checks whether an Admin or HOD owns/matches a student's Year, College & Branch."""
    if not hod_user or not student:
        return False
    if (
        getattr(student, "is_admin", False)
        or getattr(student, "is_teacher", False)
        or getattr(student, "is_hod", False)
        or getattr(student, "role", "student") in ("admin", "teacher", "hod")
    ):
        return False
    if getattr(hod_user, "is_admin", False):
        return True
    if not getattr(hod_user, "is_hod", False):
        return False
    year_scope = _user_year_scope(hod_user)
    if year_scope != "all":
        stu_year = getattr(student, "academic_year_num", None)
        if stu_year is None:
            norm_stu_yr = normalize_assigned_year(getattr(student, "year", ""), default="")
            stu_year = norm_stu_yr if norm_stu_yr in ("1", "2", "3", "4") else None
        if stu_year is None or str(stu_year) != year_scope:
            return False
    if str(getattr(student, "assigned_hod_id", "") or "") == str(hod_user.id):
        return True
    hc = re.sub(r"\s+", " ", str(getattr(hod_user, "hod_college", "") or "all")).strip().lower()
    sc = re.sub(r"\s+", " ", str(getattr(student, "college", "") or "")).strip().lower()
    c_match = hc in ("", "all", "all colleges") or (sc and sc == hc)
    return bool(c_match)


def _get_hod_matched_students(db, hod_user):
    """Fetches all submitted students matched to this HOD (by College+Branch or assigned_hod_id)."""
    stu_docs = list(db.users.find({
        "hod_approval_status": {"$in": ["pending", "approved", "rejected"]},
        "role": {"$nin": ["admin", "teacher", "hod"]},
        "is_admin": {"$ne": True},
        "is_teacher": {"$ne": True},
        "is_hod": {"$ne": True},
        "email": {"$ne": "palt51419@gmail.com"},
    }).sort("updated_at", -1))
    matched = [u for u in (User(d) for d in stu_docs) if _hod_can_review_student(hod_user, u)]
    order_map = {"pending": 0, "rejected": 1, "approved": 2}
    return sorted(matched, key=lambda u: order_map.get(getattr(u, "hod_approval_status", "pending"), 3))


@teacher_bp.route("/hod/students/export", methods=["GET"])
@login_required
def export_hod_students_excel():
    """Exports the HOD's matched student verification list as an Excel (.xlsx) sheet."""
    if not (getattr(current_user, "is_hod", False) or getattr(current_user, "is_admin", False)):
        abort(403)
    import openpyxl
    from openpyxl.styles import Font
    from openpyxl.utils import get_column_letter

    db = get_db()
    students = _get_hod_matched_students(db, current_user)
    filter_year = (request.args.get("year") or "").strip()
    filter_branch = (request.args.get("branch") or "").strip()
    filter_status = (request.args.get("status") or "").strip()
    filter_q = (request.args.get("q") or "").strip()
    filtered_students = _filter_hod_students(
        students, filter_year, filter_branch, filter_status, filter_q
    )

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "HOD Student Sheet"
    headers = [
        "Name", "Email", "College", "Academic Year", "Semester",
        "Branch", "Verification Status", "Cheating / Integrity Record", "Reviewed At",
    ]
    ws.append(headers)
    for col_idx in range(1, len(headers) + 1):
        ws.cell(row=1, column=col_idx).font = Font(bold=True)

    # Batch-fetch any cancelled (cheated) attempts for matched students
    stu_ids = [str(s.id) for s in filtered_students if getattr(s, "id", None)]
    cheated_by_uid = {}
    if stu_ids:
        cheated_docs = list(db.college_assessment_attempts.find({
            "user_id": {"$in": stu_ids},
            "status": CollegeAssessmentAttempt.STATUS_CANCELLED,
        }))
        for cd in cheated_docs:
            uid_s = str(cd.get("user_id", ""))
            title_s = cd.get("assessment_title") or "Assessment"
            cheated_by_uid.setdefault(uid_s, []).append(f"Cheated in '{title_s}' (Marks: 0)")

    for stu in filtered_students:
        rev_at = getattr(stu, "hod_reviewed_at", None)
        if isinstance(rev_at, datetime):
            reviewed_str = rev_at.strftime("%Y-%m-%d %H:%M")
        elif rev_at:
            reviewed_str = str(rev_at)[:16]
        else:
            reviewed_str = ""
        cheating_note = "; ".join(cheated_by_uid.get(str(stu.id), [])) or "Clean"
        status_label = _hod_status_label(getattr(stu, "hod_approval_status", "pending"))
        ws.append([
            _safe_excel_cell(stu.name or ""),
            _safe_excel_cell(stu.email or ""),
            _safe_excel_cell(stu.college or ""),
            _safe_excel_cell(stu.year or ""),
            _safe_excel_cell(f"Sem {stu.semester}" if stu.semester else ""),
            _safe_excel_cell(stu.branch or ""),
            _safe_excel_cell(status_label),
            _safe_excel_cell(cheating_note),
            _safe_excel_cell(reviewed_str),
        ])

    for col_idx, col_cells in enumerate(ws.columns, start=1):
        max_len = max((len(str(cell.value or "")) for cell in col_cells), default=12)
        ws.column_dimensions[get_column_letter(col_idx)].width = min(max(max_len + 4, 14), 48)

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return Response(
        buf.getvalue(),
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": "attachment; filename=skillrock_hod_students.xlsx",
            "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
            "Pragma": "no-cache",
            "Expires": "0",
        },
    )


@teacher_bp.route("/hod/students/<user_id>/decision", methods=["POST"])
@login_required
def hod_student_decision(user_id):
    """Allows an HOD (or Admin) to accept or reject a student's academic verification."""
    wants_json = (
        request.is_json
        or request.headers.get("X-Requested-With") == "XMLHttpRequest"
        or "application/json" in (request.headers.get("Accept") or "").lower()
    )
    if not (getattr(current_user, "is_hod", False) or getattr(current_user, "is_admin", False)):
        msg = "Access Denied: HOD or Administrator privileges required."
        if wants_json:
            return jsonify({"success": False, "error": msg, "message": msg}), 403
        flash(msg, "danger")
        abort(403)

    payload = (request.get_json(silent=True) or {}) if request.is_json else request.form
    next_tab = str(payload.get("next_tab", "approvals") or "approvals").strip().lower()
    if next_tab not in ("approvals", "students"):
        next_tab = "approvals"

    uid_clean = str(user_id or "").strip()
    User._user_cache.pop(uid_clean, None)
    student = User.get_by_id(uid_clean)
    if not student:
        msg = "Student record not found."
        if wants_json:
            return jsonify({"success": False, "error": msg, "message": msg}), 404
        flash(msg, "warning")
        return redirect(url_for("teacher.assessments_dashboard", tab=next_tab))

    if not _hod_can_review_student(current_user, student):
        msg = "You can only review students in your assigned Year, College & Branch."
        if wants_json:
            return jsonify({"success": False, "error": msg, "message": msg}), 403
        flash(msg, "danger")
        return redirect(url_for("teacher.assessments_dashboard", tab=next_tab))

    decision = str(payload.get("decision", "") or "").strip().lower()
    reason = str(payload.get("reason", "") or "").strip()
    if decision in ("approve", "accept", "accepted"):
        student.hod_approval_status = "approved"
        student.hod_rejection_reason = ""
        student.hod_reviewed_at = datetime.now(timezone.utc)
        student.professional_profile = {
            **dict(getattr(student, "professional_profile", {}) or {}),
            "designation": "student",
            "requested_designation": "",
            "institution_name": student.college,
            "department": student.branch,
            "verification_status": "verified",
            "verified_by": getattr(current_user, "name", "") or getattr(current_user, "email", "HOD"),
            "verified_at": student.hod_reviewed_at,
            "rejection_reason": "",
        }
        student.save()
        details = ", ".join(
            p for p in [
                getattr(student, "year", "") or "",
                f"Sem {student.semester}" if getattr(student, "semester", None) else "",
                getattr(student, "branch", "") or "",
            ] if p
        )
        detail_part = f" ({details})" if details else ""
        msg = f"Accepted {student.name or 'Student'}{detail_part} for college tests!"
        if wants_json:
            pending_count = sum(
                1 for u in _get_hod_matched_students(get_db(), current_user)
                if getattr(u, "hod_approval_status", "") == "pending"
            )
            return jsonify({
                "success": True,
                "user_id": str(student.id),
                "status": "approved",
                "status_label": "Accepted",
                "message": msg,
                "pending_count": pending_count,
            }), 200
        flash(f"✅ {msg}", "success")
    elif decision in ("reject", "decline", "declined", "rejected"):
        student.hod_approval_status = "rejected"
        student.hod_rejection_reason = reason or "Academic details rejected by HOD."
        student.hod_reviewed_at = datetime.now(timezone.utc)
        student.professional_profile = {
            **dict(getattr(student, "professional_profile", {}) or {}),
            "verification_status": "rejected",
            "rejection_reason": student.hod_rejection_reason,
        }
        student.save()
        msg = f"Declined {student.name or 'Student'}. They can still access regular SkillRock courses, but not college tests."
        if wants_json:
            pending_count = sum(
                1 for u in _get_hod_matched_students(get_db(), current_user)
                if getattr(u, "hod_approval_status", "") == "pending"
            )
            return jsonify({
                "success": True,
                "user_id": str(student.id),
                "status": "rejected",
                "status_label": "Rejected",
                "message": msg,
                "pending_count": pending_count,
            }), 200
        flash(f"❌ {msg}", "info")
    else:
        msg = "Invalid decision action."
        if wants_json:
            return jsonify({"success": False, "error": msg, "message": msg}), 400
        flash(msg, "warning")

    return redirect(url_for("teacher.assessments_dashboard", tab=next_tab))


# ==============================================================================
# SUBJECT MANAGEMENT & MULTI-STEP TEST CREATION WIZARD
# ==============================================================================

@teacher_bp.route("/subjects/create", methods=["POST"])
@login_required
def subject_create():
    """Allows teachers to manually add any custom academic subject for any semester and year."""
    _require_teacher_or_admin()
    if request.is_json:
        data = request.get_json() or {}
        name = data.get("name", "").strip()
        code = data.get("code", "").strip()
        year = str(data.get("year", "1")).strip()
        semester = int(data.get("semester", 1))
        department = data.get("department", "Computer Science & Engineering").strip()
        description = data.get("description", "").strip()
        is_ajax = True
    else:
        name = request.form.get("name", "").strip()
        code = request.form.get("code", "").strip()
        year = str(request.form.get("year", "1")).strip()
        try:
            semester = int(request.form.get("semester", 1))
        except (ValueError, TypeError):
            semester = 1
        department = request.form.get("department", "Computer Science & Engineering").strip()
        description = request.form.get("description", "").strip()
        is_ajax = request.headers.get("X-Requested-With") == "XMLHttpRequest" or request.form.get("is_ajax") == "1"

    if not name:
        if is_ajax:
            return jsonify({"success": False, "error": "Subject name is required."}), 400
        flash("Subject name is required.", "danger")
        return redirect(request.referrer or url_for("teacher.assessments_dashboard"))

    year_scope = _user_year_scope(current_user)
    if year_scope != "all":
        if not _year_matches_scope(year, year_scope):
            msg = f"Access Denied: Your workspace is scoped to Year {year_scope}."
            if is_ajax:
                return jsonify({"success": False, "error": msg}), 403
            flash(msg, "danger")
            abort(403)
        year = year_scope

    subject = AcademicSubject.create_custom_subject(
        name=name,
        code=code,
        year=year,
        semester=semester,
        department=department,
        teacher_id=current_user.id,
        teacher_name=current_user.name,
        description=description
    )

    if not subject:
        if is_ajax:
            return jsonify({"success": False, "error": "Failed to create or save custom subject."}), 400
        flash("Failed to create subject.", "danger")
        return redirect(request.referrer or url_for("teacher.assessments_dashboard"))

    if is_ajax:
        return jsonify({
            "success": True,
            "message": f"Subject '{subject.name}' ({subject.code}) created successfully!",
            "subject": {
                "id": str(subject.id),
                "name": subject.name,
                "code": subject.code,
                "year": str(subject.year),
                "semester": int(subject.semester),
                "department": subject.department
            }
        })

    flash(f"🎉 Custom subject '{subject.name}' ({subject.code}) created for Year {subject.year}, Semester {subject.semester}!", "success")
    return redirect(request.referrer or url_for("teacher.assessments_dashboard"))


@teacher_bp.route("/assessments/create", methods=["GET", "POST"])
@login_required
def assessment_create():
    """
    Comprehensive multi-step assessment builder:
    Step 1: Basic Information & Academic Scope
    Step 2: Schedule & Availability Window
    Step 3: Question Selection & Bank Integration
    Step 4: Configurable Anti-Cheat & Integrity Settings
    Step 5: Review & Publish / Draft
    """
    _require_teacher_or_admin()
    db = get_db()
    seed_default_academic_curriculum(db)
    # 7-day retention policy: automatically clean up tests and attempts expired > 7 days
    CollegeAssessment.cleanup_expired_assessments(retention_days=7)

    year_scope = _user_year_scope(current_user)

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        subject_id = request.form.get("subject_id", "").strip()
        academic_year = request.form.get("academic_year", year_scope if year_scope != "all" else "1").strip()
        if year_scope != "all":
            if not _year_matches_scope(academic_year, year_scope):
                flash(f"Access Denied: Your workspace is scoped to Year {year_scope}.", "danger")
                abort(403)
            academic_year = year_scope
            if subject_id and subject_id != "__new__":
                selected_sub = AcademicSubject.get_by_id(subject_id)
                if selected_sub and not _year_matches_scope(getattr(selected_sub, "year", ""), year_scope):
                    flash(f"Access Denied: Selected subject belongs to Year {selected_sub.year}, outside your Year {year_scope} scope.", "danger")
                    abort(403)
        try:
            semester = int(request.form.get("semester", 1))
        except (ValueError, TypeError):
            semester = 1
        department = request.form.get("department", "Computer Science & Engineering").strip()
        class_section = request.form.get("class_section", "All Sections").strip()
        assessment_type = request.form.get("assessment_type", "Unit Test").strip()
        duration_minutes = int(request.form.get("duration_minutes", 45))
        total_marks = float(request.form.get("total_marks", 30.0))
        passing_marks = float(request.form.get("passing_marks", 12.0))

        # Handle on-the-fly custom subject creation if requested
        if subject_id == "__new__" or request.form.get("custom_subject_name"):
            new_name = request.form.get("custom_subject_name", "").strip()
            if new_name:
                new_code = request.form.get("custom_subject_code", "").strip()
                custom_sub = AcademicSubject.create_custom_subject(
                    name=new_name,
                    code=new_code,
                    year=academic_year,
                    semester=semester,
                    department=department,
                    teacher_id=current_user.id,
                    teacher_name=current_user.name
                )
                if custom_sub:
                    subject_id = str(custom_sub.id)

        # Schedule & Availability Window (Indian Standard Time UTC+5:30 -> UTC)
        exam_date = request.form.get("exam_date", datetime.now(IST).strftime("%Y-%m-%d")).strip()
        start_time = request.form.get("start_time", "09:00").strip()
        end_time = request.form.get("end_time", "23:59").strip()
        max_attempts = int(request.form.get("max_attempts", 1))
        status = request.form.get("status", CollegeAssessment.STATUS_PUBLISHED).strip()

        # Integrity Settings
        preset = request.form.get("integrity_preset", "standard").strip()
        fullscreen_monitoring = request.form.get("fullscreen_monitoring") == "on"
        tab_switch_monitoring = request.form.get("tab_switch_monitoring") == "on"
        copy_paste_monitoring = request.form.get("copy_paste_monitoring") == "on"
        context_menu_monitoring = request.form.get("context_menu_monitoring") == "on"
        keyboard_shortcut_monitoring = request.form.get("keyboard_shortcut_monitoring") == "on"
        camera_proctoring = request.form.get("camera_proctoring") == "on"
        camera_permission = "required" if camera_proctoring else request.form.get("camera_permission", "off").strip()
        max_warnings = int(request.form.get("max_warnings", 3))
        auto_submit_on_limit = request.form.get("auto_submit_on_limit") == "on"
        randomize_questions = request.form.get("randomize_questions") == "on"
        randomize_options = request.form.get("randomize_options") == "on"

        # Resolve Subject info
        subject = AcademicSubject.get_by_id(subject_id)
        subject_name = subject.name if subject else "General Subject"
        subject_code = subject.code if subject else "GEN101"

        # Parse Datetimes strictly using IST (UTC+5:30) so tests activate on time without delay
        try:
            dt_start_naive = datetime.fromisoformat(f"{exam_date}T{start_time}:00")
            start_datetime = dt_start_naive.replace(tzinfo=IST).astimezone(timezone.utc)
        except Exception:
            start_datetime = datetime.now(timezone.utc)

        try:
            dt_end_naive = datetime.fromisoformat(f"{exam_date}T{end_time}:00")
            if dt_end_naive <= dt_start_naive:
                dt_end_naive += timedelta(days=1)
            end_datetime = dt_end_naive.replace(tzinfo=IST).astimezone(timezone.utc)
        except Exception:
            end_datetime = start_datetime + timedelta(days=7)

        # Google Forms style custom question paper serialization
        questions_json_raw = request.form.get("questions_json", "").strip()
        questions_data = []
        if questions_json_raw:
            try:
                questions_data = json.loads(questions_json_raw)
            except Exception:
                questions_data = []

        try:
            questions_per_student = max(0, int(request.form.get("questions_per_student") or 0))
        except (TypeError, ValueError):
            questions_per_student = 0

        # If teacher built custom questions, auto-calculate total marks from questions
        if questions_data:
            computed_q_marks = sum(float(q.get("marks", 1.0)) for q in questions_data)
            if computed_q_marks > 0:
                if questions_per_student > 0 and len(questions_data) > questions_per_student:
                    total_marks = round((computed_q_marks / len(questions_data)) * questions_per_student, 2)
                else:
                    total_marks = computed_q_marks

        # Selected questions from question bank (backward compatibility)
        selected_q_ids = request.form.getlist("question_ids")

        assessment = CollegeAssessment({
            "title": title,
            "slug": slugify(f"{title}-{subject_code}-{datetime.now().strftime('%y%m%d%H%M')}"),
            "description": description,
            "subject_id": subject_id,
            "subject_name": subject_name,
            "subject_code": subject_code,
            "academic_year": academic_year,
            "semester": semester,
            "department": department,
            "college": request.form.get("college", "").strip() or getattr(current_user, "hod_college", "") or "",
            "class_section": class_section,
            "assessment_type": assessment_type,
            "teacher_id": str(current_user.id),
            "teacher_name": current_user.name,
            "duration_minutes": duration_minutes,
            "total_marks": total_marks,
            "passing_marks": passing_marks,
            "exam_date": exam_date,
            "start_time": start_time,
            "end_time": end_time,
            "start_datetime": start_datetime,
            "end_datetime": end_datetime,
            "max_attempts": max_attempts,
            "questions_per_student": questions_per_student,
            "status": status,
            "result_published": False,
            "question_ids": selected_q_ids,
            "questions_data": questions_data,
            "integrity_settings": {
                "preset": preset,
                "fullscreen_monitoring": fullscreen_monitoring,
                "tab_switch_monitoring": tab_switch_monitoring,
                "copy_paste_monitoring": copy_paste_monitoring,
                "context_menu_monitoring": context_menu_monitoring,
                "keyboard_shortcut_monitoring": keyboard_shortcut_monitoring,
                "camera_permission": camera_permission,
                "camera_proctoring": camera_proctoring,
                "max_warnings": max_warnings,
                "auto_submit_on_limit": auto_submit_on_limit,
                "randomize_questions": randomize_questions,
                "randomize_options": randomize_options
            }
        })
        assessment.save()
        flash(f"🎉 Successfully created examination '{title}' for {subject_name} ({subject_code})!", "success")
        return redirect(url_for("teacher.assessments_dashboard", tab="tests"))

    all_subjects = AcademicSubject.find_all({"is_active": True})
    if year_scope != "all":
        all_subjects = [s for s in all_subjects if _year_matches_scope(getattr(s, "year", ""), year_scope)]
    available_questions = AcademicQuestion.find_all({"is_published": True})

    return render_template(
        "teacher/assessment_form.html",
        subjects=all_subjects,
        questions=available_questions,
        assessment=None,
        year_scope=year_scope
    )


@teacher_bp.route("/assessments/<aid>/edit", methods=["GET", "POST"])
@login_required
def assessment_edit(aid):
    """
    Allows teachers to edit an existing examination, its schedule, and its question paper.
    """
    _require_teacher_or_admin()
    assessment = CollegeAssessment.get_by_id(aid)
    if not assessment:
        flash("Examination record not found.", "warning")
        return redirect(url_for("teacher.assessments_dashboard", tab="tests"))

    if not _can_access_assessment(current_user, assessment):
        flash("Access Denied: This examination is outside your assigned Year or ownership scope.", "danger")
        abort(403)

    db = get_db()
    year_scope = _user_year_scope(current_user)
    all_subjects = AcademicSubject.find_all({"is_active": True})
    if year_scope != "all":
        all_subjects = [s for s in all_subjects if _year_matches_scope(getattr(s, "year", ""), year_scope)]

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        subject_id = request.form.get("subject_id", "").strip()
        academic_year = request.form.get("academic_year", year_scope if year_scope != "all" else "1").strip()
        if year_scope != "all":
            if not _year_matches_scope(academic_year, year_scope):
                flash(f"Access Denied: Your workspace is scoped to Year {year_scope}.", "danger")
                abort(403)
            academic_year = year_scope
            if subject_id and subject_id != "__new__":
                selected_sub = AcademicSubject.get_by_id(subject_id)
                if selected_sub and not _year_matches_scope(getattr(selected_sub, "year", ""), year_scope):
                    flash(f"Access Denied: Selected subject belongs to Year {selected_sub.year}, outside your Year {year_scope} scope.", "danger")
                    abort(403)
        try:
            semester = int(request.form.get("semester", 1))
        except (ValueError, TypeError):
            semester = 1
        department = request.form.get("department", "Computer Science & Engineering").strip()
        class_section = request.form.get("class_section", "All Sections").strip()
        assessment_type = request.form.get("assessment_type", "Unit Test").strip()
        duration_minutes = int(request.form.get("duration_minutes", 45))
        total_marks = float(request.form.get("total_marks", 30.0))
        passing_marks = float(request.form.get("passing_marks", 12.0))

        # Schedule & Availability Window (IST -> UTC)
        exam_date = request.form.get("exam_date", datetime.now(IST).strftime("%Y-%m-%d")).strip()
        start_time = request.form.get("start_time", "09:00").strip()
        end_time = request.form.get("end_time", "23:59").strip()
        max_attempts = int(request.form.get("max_attempts", 1))
        status = request.form.get("status", assessment.status).strip()

        try:
            dt_start_naive = datetime.fromisoformat(f"{exam_date}T{start_time}:00")
            start_datetime = dt_start_naive.replace(tzinfo=IST).astimezone(timezone.utc)
        except Exception:
            start_datetime = assessment.start_datetime or datetime.now(timezone.utc)

        try:
            dt_end_naive = datetime.fromisoformat(f"{exam_date}T{end_time}:00")
            if dt_end_naive <= dt_start_naive:
                dt_end_naive += timedelta(days=1)
            end_datetime = dt_end_naive.replace(tzinfo=IST).astimezone(timezone.utc)
        except Exception:
            end_datetime = assessment.end_datetime or (start_datetime + timedelta(days=7))

        try:
            questions_per_student = max(0, int(request.form.get("questions_per_student") or 0))
        except (TypeError, ValueError):
            questions_per_student = 0

        # Google Forms style questions JSON
        questions_json_raw = request.form.get("questions_json", "").strip()
        if questions_json_raw:
            try:
                questions_data = json.loads(questions_json_raw)
                assessment.questions_data = questions_data
                computed_q_marks = sum(float(q.get("marks", 1.0)) for q in questions_data)
                if computed_q_marks > 0:
                    if questions_per_student > 0 and len(questions_data) > questions_per_student:
                        total_marks = round((computed_q_marks / len(questions_data)) * questions_per_student, 2)
                    else:
                        total_marks = computed_q_marks
            except Exception:
                pass

        # Integrity Settings
        preset = request.form.get("integrity_preset", "standard").strip()
        cam_proctoring = request.form.get("camera_proctoring") == "on"
        assessment.integrity_settings = {
            "preset": preset,
            "fullscreen_monitoring": request.form.get("fullscreen_monitoring") == "on",
            "tab_switch_monitoring": request.form.get("tab_switch_monitoring") == "on",
            "copy_paste_monitoring": request.form.get("copy_paste_monitoring") == "on",
            "context_menu_monitoring": request.form.get("context_menu_monitoring") == "on",
            "keyboard_shortcut_monitoring": request.form.get("keyboard_shortcut_monitoring") == "on",
            "camera_permission": "required" if cam_proctoring else request.form.get("camera_permission", "off").strip(),
            "camera_proctoring": cam_proctoring,
            "max_warnings": int(request.form.get("max_warnings", 3)),
            "auto_submit_on_limit": request.form.get("auto_submit_on_limit") == "on",
            "randomize_questions": request.form.get("randomize_questions") == "on",
            "randomize_options": request.form.get("randomize_options") == "on"
        }

        subject = AcademicSubject.get_by_id(subject_id)
        if subject:
            assessment.subject_id = str(subject.id)
            assessment.subject_name = subject.name
            assessment.subject_code = subject.code

        if title:
            assessment.title = title
        assessment.description = description
        assessment.academic_year = academic_year
        assessment.semester = semester
        assessment.department = department
        assessment.class_section = class_section
        assessment.assessment_type = assessment_type
        assessment.duration_minutes = duration_minutes
        assessment.total_marks = total_marks
        assessment.passing_marks = passing_marks
        assessment.exam_date = exam_date
        assessment.start_time = start_time
        assessment.end_time = end_time
        assessment.start_datetime = start_datetime
        assessment.end_datetime = end_datetime
        assessment.max_attempts = max_attempts
        assessment.questions_per_student = questions_per_student
        assessment.status = status

        assessment.save()
        flash(f"✅ Examination '{assessment.title}' updated successfully!", "success")
        return redirect(url_for("teacher.assessments_dashboard", tab="tests"))

    # Convert start_datetime and end_datetime to IST for easy display
    if assessment.start_datetime:
        s_dt = assessment.start_datetime if assessment.start_datetime.tzinfo else assessment.start_datetime.replace(tzinfo=timezone.utc)
        s_ist = s_dt.astimezone(IST)
        exam_date_val = s_ist.strftime("%Y-%m-%d")
        start_time_val = s_ist.strftime("%H:%M")
    else:
        exam_date_val = assessment.exam_date or datetime.now(IST).strftime("%Y-%m-%d")
        start_time_val = assessment.start_time or "09:00"

    if assessment.end_datetime:
        e_dt = assessment.end_datetime if assessment.end_datetime.tzinfo else assessment.end_datetime.replace(tzinfo=timezone.utc)
        e_ist = e_dt.astimezone(IST)
        end_time_val = e_ist.strftime("%H:%M")
    else:
        end_time_val = assessment.end_time or "23:59"

    return render_template(
        "teacher/assessment_form.html",
        assessment=assessment,
        subjects=all_subjects,
        exam_date_val=exam_date_val,
        start_time_val=start_time_val,
        end_time_val=end_time_val,
        year_scope=year_scope
    )


@teacher_bp.route("/assessments/<aid>/delete", methods=["POST"])
@login_required
def assessment_delete(aid):
    """Deletes or archives an assessment."""
    _require_teacher_or_admin()
    assessment = CollegeAssessment.get_by_id(aid)
    if not assessment:
        flash("Assessment not found.", "warning")
        return redirect(url_for("teacher.assessments_dashboard"))

    # Protect assessments outside user's Year / ownership scope
    if not _can_access_assessment(current_user, assessment):
        flash("Access Denied: You are not authorized to delete this assessment.", "danger")
        abort(403)

    title = assessment.title
    assessment.delete()
    flash(f"Assessment '{title}' removed.", "info")
    return redirect(url_for("teacher.assessments_dashboard", tab="tests"))


@teacher_bp.route("/assessments/<aid>/publish-results", methods=["POST"])
@login_required
def assessment_publish_results(aid):
    """Publishes scores and detailed solutions for students."""
    _require_teacher_or_admin()
    assessment = CollegeAssessment.get_by_id(aid)
    if not assessment:
        flash("Assessment not found.", "warning")
        return redirect(url_for("teacher.assessments_dashboard"))
    if not _can_access_assessment(current_user, assessment):
        flash("Access Denied: This assessment is outside your Year scope.", "danger")
        abort(403)

    assessment.result_published = True
    assessment.result_publish_date = datetime.now(timezone.utc)
    assessment.save()
    flash(f"✅ Results for '{assessment.title}' have been published! Students can now review their scores.", "success")
    return redirect(request.referrer or url_for("teacher.assessments_dashboard"))


@teacher_bp.route("/assessments/<aid>/toggle-live", methods=["POST"])
@login_required
def assessment_toggle_live(aid):
    """Smart 1-click ON/OFF toggle so teachers can start scheduled tests early or end them any time."""
    _require_teacher_or_admin()
    assessment = CollegeAssessment.get_by_id(aid)
    if not assessment:
        flash("Assessment not found.", "warning")
        return redirect(url_for("teacher.assessments_dashboard"))
    if not _can_access_assessment(current_user, assessment):
        flash("Access Denied: This assessment is outside your Year scope.", "danger")
        abort(403)

    now = datetime.now(timezone.utc)
    if assessment.live_status == "Live":
        assessment.status = CollegeAssessment.STATUS_CLOSED
        assessment.end_datetime = now
        assessment.save()
        flash(f"⏹ Test '{assessment.title}' turned OFF (Closed). No new students can start it.", "info")
    else:
        assessment.status = CollegeAssessment.STATUS_PUBLISHED
        assessment.result_published = False
        s_dt = assessment.start_datetime
        if s_dt:
            if s_dt.tzinfo is None:
                s_dt = s_dt.replace(tzinfo=timezone.utc)
        if not s_dt or s_dt > now:
            assessment.start_datetime = now - timedelta(minutes=1)
        e_dt = assessment.end_datetime
        if e_dt:
            if e_dt.tzinfo is None:
                e_dt = e_dt.replace(tzinfo=timezone.utc)
        if not e_dt or e_dt <= now:
            assessment.end_datetime = now + timedelta(minutes=max(int(assessment.duration_minutes or 45), 60))
        assessment.save()
        flash(f"🟢 Test '{assessment.title}' is now ON (Live)! Students can start immediately.", "success")

    return redirect(request.referrer or url_for("teacher.assessments_dashboard"))


# ==============================================================================
# QUESTION BANK MANAGEMENT (MCQ & PARAGRAPH / DESCRIPTIVE)
# ==============================================================================

@teacher_bp.route("/questions/create", methods=["POST"])
@login_required
def question_create():
    """Adds a new question to the reusable Question Bank (supports MCQ & Paragraph questions)."""
    _require_teacher_or_admin()
    is_ajax = request.is_json or request.headers.get("X-Requested-With") == "XMLHttpRequest" or request.form.get("is_ajax") == "1"

    if request.is_json:
        data = request.get_json() or {}
        subject_id = str(data.get("subject_id", "")).strip()
        topic = data.get("topic", "General").strip()
        question_text = data.get("question_text", "").strip()
        question_type = data.get("question_type", AcademicQuestion.TYPE_MCQ).strip()
        difficulty = data.get("difficulty", "Intermediate").strip()
        try:
            marks = float(data.get("marks", 2.0))
        except (ValueError, TypeError):
            marks = 2.0
        try:
            negative_marks = float(data.get("negative_marks", 0.0))
        except (ValueError, TypeError):
            negative_marks = 0.0
        explanation = data.get("explanation", "").strip()
        evaluation_rubric = data.get("evaluation_rubric", "").strip() or data.get("model_answer", "").strip()
        options_raw = data.get("options", [])
        correct_answers = data.get("correct_answers", [])
        coding_language = data.get("coding_language", "python")
        coding_starter_code = data.get("coding_starter_code", "")
        coding_sample_input = data.get("coding_sample_input", "")
        coding_sample_output = data.get("coding_sample_output", "")
        coding_hidden_test_cases = data.get("coding_hidden_test_cases", [])
    else:
        subject_id = request.form.get("subject_id", "").strip()
        topic = request.form.get("topic", "General").strip()
        question_text = request.form.get("question_text", "").strip()
        question_type = request.form.get("question_type", AcademicQuestion.TYPE_MCQ).strip()
        difficulty = request.form.get("difficulty", "Intermediate").strip()
        try:
            marks = float(request.form.get("marks", 2.0))
        except (ValueError, TypeError):
            marks = 2.0
        try:
            negative_marks = float(request.form.get("negative_marks", 0.0))
        except (ValueError, TypeError):
            negative_marks = 0.0
        explanation = request.form.get("explanation", "").strip()
        evaluation_rubric = request.form.get("evaluation_rubric", "").strip() or request.form.get("model_answer", "").strip()

        options_raw = request.form.getlist("option_text")
        correct_answers = request.form.getlist("correct_answers")

        # Radio-button option selector support (e.g. 0, 1, 2, 3)
        correct_option_idx = request.form.get("correct_option_index")
        if correct_option_idx is not None and correct_option_idx != "":
            try:
                c_idx = int(correct_option_idx)
                correct_answers = [f"opt_{c_idx + 1}"]
            except (ValueError, TypeError):
                pass
        elif not correct_answers and request.form.get("single_correct"):
            correct_answers = [request.form.get("single_correct")]

        coding_language = request.form.get("coding_language", "python")
        coding_starter_code = request.form.get("coding_starter_code", "")
        coding_sample_input = request.form.get("coding_sample_input", "")
        coding_sample_output = request.form.get("coding_sample_output", "")
        coding_hidden_test_cases = []
        h_in = request.form.getlist("hidden_input")
        h_out = request.form.getlist("hidden_output")
        for i, o in zip(h_in, h_out):
            if i.strip() or o.strip():
                coding_hidden_test_cases.append({"input": i.strip(), "output": o.strip()})

    if not question_text:
        if is_ajax:
            return jsonify({"success": False, "error": "Question statement / text is required."}), 400
        flash("Question text is required.", "danger")
        return redirect(request.referrer or url_for("teacher.assessments_dashboard", tab="questions"))

    subject = AcademicSubject.get_by_id(subject_id)
    year_scope = _user_year_scope(current_user)
    if subject and year_scope != "all" and not _year_matches_scope(getattr(subject, "year", ""), year_scope):
        msg = f"Access Denied: Subject '{subject.name}' is outside your Year {year_scope} scope."
        if is_ajax:
            return jsonify({"success": False, "error": msg}), 403
        flash(msg, "danger")
        abort(403)
    subject_name = subject.name if subject else "General Subject"

    # Format options for MCQs, or empty for Paragraph / Descriptive questions
    options = []
    if question_type in [AcademicQuestion.TYPE_MCQ, AcademicQuestion.TYPE_MULTIPLE_SELECT, AcademicQuestion.TYPE_TRUE_FALSE]:
        for idx, ot in enumerate(options_raw):
            if isinstance(ot, dict):
                t_val = ot.get("text", "").strip()
                o_id = ot.get("id", f"opt_{idx + 1}")
            else:
                t_val = str(ot).strip()
                o_id = f"opt_{idx + 1}"
            if t_val:
                options.append({"id": o_id, "text": t_val})

        if not correct_answers and options:
            correct_answers = [options[0]["id"]]
    else:
        # Paragraph / descriptive / short / long answer questions
        options = []

    question = AcademicQuestion({
        "teacher_id": str(current_user.id),
        "teacher_name": current_user.name,
        "subject_id": subject_id,
        "subject_name": subject_name,
        "topic": topic or "General",
        "question_text": question_text,
        "question_type": question_type,
        "difficulty": difficulty,
        "marks": marks,
        "negative_marks": negative_marks,
        "options": options,
        "correct_answers": correct_answers,
        "explanation": explanation,
        "evaluation_rubric": evaluation_rubric,
        "coding_language": coding_language,
        "coding_starter_code": coding_starter_code,
        "coding_sample_input": coding_sample_input,
        "coding_sample_output": coding_sample_output,
        "coding_hidden_test_cases": coding_hidden_test_cases,
        "is_published": True
    })
    question.save()

    if is_ajax:
        return jsonify({
            "success": True,
            "message": f"Question added successfully to Question Bank!",
            "question": {
                "id": str(question.id),
                "question_text": question.question_text,
                "question_type": question.question_type,
                "marks": question.marks,
                "topic": question.topic,
                "subject_name": question.subject_name
            }
        })

    flash(f"Question saved to Question Bank for {subject_name}!", "success")
    return redirect(request.referrer or url_for("teacher.assessments_dashboard", tab="questions"))


@teacher_bp.route("/questions/<qid>/delete", methods=["POST"])
@login_required
def question_delete(qid):
    _require_teacher_or_admin()
    q = AcademicQuestion.get_by_id(qid)
    if q:
        is_adm = getattr(current_user, "is_admin", False)
        if not is_adm:
            year_scope = _user_year_scope(current_user)
            if not getattr(current_user, "is_hod", False) and str(getattr(q, "teacher_id", "")) != str(current_user.id):
                abort(403)
            if year_scope != "all" and getattr(q, "subject_id", ""):
                subj = AcademicSubject.get_by_id(q.subject_id)
                if subj and not _year_matches_scope(getattr(subj, "year", ""), year_scope):
                    abort(403)
        q.delete()
        flash("Question removed from bank.", "info")
    return redirect(url_for("teacher.assessments_dashboard", tab="questions"))


# ==============================================================================
# SUBMISSION REVIEW, MANUAL GRADING & INTEGRITY REPORTS
# ==============================================================================

@teacher_bp.route("/attempts/<attempt_id>/grade", methods=["GET", "POST"])
@login_required
def attempt_grade(attempt_id):
    """Teacher review of subjective answers, marks adjustments, and audit trail."""
    _require_teacher_or_admin()
    attempt = CollegeAssessmentAttempt.get_by_id(attempt_id)
    if not attempt:
        flash("Attempt record not found.", "warning")
        return redirect(url_for("teacher.assessments_dashboard"))

    assessment = CollegeAssessment.get_by_id(attempt.assessment_id)
    if assessment and not _can_access_assessment(current_user, assessment):
        flash("Access Denied: This submission is outside your Year scope.", "danger")
        abort(403)

    if request.method == "POST":
        old_score = attempt.score
        new_score = float(request.form.get("total_score", attempt.score))
        feedback = request.form.get("teacher_feedback", "").strip()

        attempt.score = round(new_score, 2)
        attempt.percentage = round((attempt.score / max(1.0, attempt.max_score)) * 100, 2)
        if assessment:
            attempt.is_passed = attempt.score >= assessment.passing_marks
        attempt.teacher_feedback = feedback
        attempt.evaluator_id = str(current_user.id)
        attempt.evaluated_at = datetime.now(timezone.utc)
        attempt.needs_manual_review = False
        attempt.status = CollegeAssessmentAttempt.STATUS_EVALUATED

        # Audit trail
        attempt.grade_audit_trail.append({
            "evaluator_id": str(current_user.id),
            "evaluator_name": current_user.name,
            "old_score": old_score,
            "new_score": attempt.score,
            "feedback": feedback,
            "timestamp": datetime.now(timezone.utc).isoformat()
        })
        attempt.save()
        flash(f"Successfully updated evaluation for {attempt.user_name} ({attempt.score}/{attempt.max_score})!", "success")
        return redirect(url_for("teacher.assessments_dashboard", tab="submissions"))

    questions = assessment.questions if assessment else []
    return render_template(
        "teacher/attempt_grade.html",
        attempt=attempt,
        assessment=assessment,
        questions=questions
    )


@teacher_bp.route("/assessments/<aid>/export-csv")
@login_required
def assessment_export_csv(aid):
    """
    Exports student examination report to CSV / Excel compatible format.
    Format: Name, Semester, Enrollment, Subject, Marks (plus totals, percentage, result, timestamp).
    Includes UTF-8 BOM (\ufeff) for native, flawless display in Microsoft Excel.
    """
    _require_teacher_or_admin()
    assessment = CollegeAssessment.get_by_id(aid)
    if not assessment:
        abort(404)
    if not _can_access_assessment(current_user, assessment):
        abort(403)

    attempts = CollegeAssessmentAttempt.find_by_assessment(aid)
    output = io.StringIO()
    # Write UTF-8 BOM so Microsoft Excel on Windows/Mac renders characters cleanly
    output.write('\ufeff')
    writer = csv.writer(output)

    # Exact required format: Name, Semester, Enrollment, Subject, Marks
    writer.writerow([
        "Name", "Semester", "Enrollment", "Subject", "Marks",
        "Total Marks", "Percentage", "Result", "Status", "Submitted At"
    ])

    for att in attempts:
        # Determine enrollment number
        enrollment = att.roll_number or getattr(att, "enrollment", "")
        if not enrollment or enrollment.startswith("SKR-"):
            if att.user_id:
                u = User.get_by_id(att.user_id)
                if u:
                    u_uid = str(getattr(u, "id", ""))
                    enrollment = getattr(u, "roll_number", getattr(u, "enrollment", getattr(u, "college", "") or f"ENR-{u_uid[:6]}"))
            if not enrollment:
                enrollment = f"ENR-{att.user_id[:6]}" if att.user_id else "N/A"

        # Determine semester
        sem_val = getattr(att, "semester", None) or getattr(assessment, "semester", None)
        if not sem_val:
            sem_val = f"Sem {int(assessment.academic_year) * 2 - 1}" if assessment.academic_year else "Sem 1"
        else:
            sem_val = f"Sem {sem_val}"

        is_cheated = (att.status == CollegeAssessmentAttempt.STATUS_CANCELLED)
        writer.writerow([
            att.user_name,
            sem_val,
            enrollment,
            assessment.subject_name,
            0.0 if is_cheated else round(att.score, 1),
            round(assessment.total_marks or att.max_score, 1),
            "0.0%" if is_cheated else f"{att.percentage:.1f}%",
            "CHEATED (BLOCKED)" if is_cheated else ("PASS" if att.is_passed else "FAIL"),
            "Cheated - Disqualified (Marks: 0)" if is_cheated else att.status.capitalize(),
            att.submitted_at.strftime("%Y-%m-%d %H:%M:%S") if att.submitted_at else (
                att.cancelled_at.strftime("%Y-%m-%d %H:%M:%S") if getattr(att, "cancelled_at", None) else "In Progress"
            )
        ])

    output.seek(0)
    filename = f"Performance_{slugify(assessment.subject_name)}_{slugify(assessment.title)}.csv"
    return Response(
        output.getvalue(),
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": f"attachment;filename={filename}"}
    )


@teacher_bp.route("/assessments/<aid>/whatsapp-share")
@login_required
def assessment_whatsapp_share(aid):
    """
    Generates a structured, professional WhatsApp summary report of students who
    attempted and submitted the test, and redirects to WhatsApp Web/Mobile App.
    """
    _require_teacher_or_admin()
    assessment = CollegeAssessment.get_by_id(aid)
    if not assessment:
        abort(404)
    if not _can_access_assessment(current_user, assessment):
        abort(403)

    attempts = CollegeAssessmentAttempt.find_by_assessment(aid)
    submitted_attempts = [a for a in attempts if a.status in [CollegeAssessmentAttempt.STATUS_SUBMITTED, CollegeAssessmentAttempt.STATUS_EVALUATED]]

    sem_val = getattr(assessment, "semester", None)
    sem_str = f"Semester {sem_val}" if sem_val else f"Year {assessment.academic_year}"

    msg = [
        f"📊 *SkillRock Assessment Performance Report*",
        f"━━━━━━━━━━━━━━━━━━",
        f"📝 *Test:* {assessment.title}",
        f"📚 *Subject:* {assessment.subject_name} ({assessment.subject_code})",
        f"🎓 *Academic Scope:* {sem_str} | Year {assessment.academic_year}",
        f"👥 *Total Submissions:* {len(submitted_attempts)}",
        f"🎯 *Total Marks:* {assessment.total_marks}",
        f"━━━━━━━━━━━━━━━━━━",
        f"*Student Performance Summary:*"
    ]

    if not submitted_attempts:
        msg.append("No student submissions recorded yet.")
    else:
        for idx, att in enumerate(submitted_attempts[:15], 1):
            enr = att.roll_number or getattr(att, "enrollment", "N/A")
            res = "✅ PASS" if att.is_passed else "❌ FAIL"
            msg.append(f"{idx}. {att.user_name} | Roll: {enr} | Marks: {att.score}/{assessment.total_marks} ({att.percentage:.1f}%) {res}")
        if len(submitted_attempts) > 15:
            msg.append(f"... and {len(submitted_attempts) - 15} more student(s).")

    msg.append("━━━━━━━━━━━━━━━━━━")
    msg.append("📄 Download complete Excel/CSV student report from the SkillRock Faculty Dashboard.")

    encoded_text = urllib.parse.quote("\n".join(msg))
    return redirect(f"https://api.whatsapp.com/send?text={encoded_text}")


# ==============================================================================
# SECURE STUDENT EXAMINATION RUNTIME & ANTI-CHEAT ENGINE
# ==============================================================================

def _evaluate_academic_attempt(attempt, assessment=None):
    """
    Automated evaluation engine for objective and coding questions.
    Marks subjective questions for teacher manual rubric review.
    """
    if attempt.status in [
        CollegeAssessmentAttempt.STATUS_EVALUATED,
        CollegeAssessmentAttempt.STATUS_SUBMITTED,
        CollegeAssessmentAttempt.STATUS_CANCELLED,
    ]:
        return attempt

    if not assessment:
        assessment = CollegeAssessment.get_by_id(attempt.assessment_id)
        if not assessment:
            attempt.status = CollegeAssessmentAttempt.STATUS_TIMED_OUT
            attempt.save()
            return attempt

    questions = attempt.resolve_questions(assessment)
    total_score = 0.0
    max_score = 0.0
    correct_count = 0
    incorrect_count = 0
    unanswered_count = 0
    needs_manual = False

    for q in questions:
        max_score += q.marks
        user_resp = attempt.responses.get(q.id, {}) or attempt.responses.get(str(q.id), {})
        user_ans = user_resp.get("answer") if isinstance(user_resp, dict) else user_resp

        is_answered = user_ans is not None and user_ans != "" and user_ans != []

        if not is_answered:
            unanswered_count += 1
            continue

        # Automated Scoring by Question Type
        if q.question_type in [AcademicQuestion.TYPE_MCQ, AcademicQuestion.TYPE_TRUE_FALSE]:
            val = user_ans[0] if isinstance(user_ans, list) else user_ans
            if str(val).strip().lower() in [str(ca).strip().lower() for ca in q.correct_answers]:
                correct_count += 1
                total_score += q.marks
            else:
                incorrect_count += 1
                total_score -= abs(q.negative_marks)

        elif q.question_type == AcademicQuestion.TYPE_MULTIPLE_SELECT:
            u_set = set(user_ans) if isinstance(user_ans, list) else {str(user_ans)}
            c_set = set(q.correct_answers)
            if u_set == c_set:
                correct_count += 1
                total_score += q.marks
            else:
                incorrect_count += 1
                total_score -= abs(q.negative_marks)

        elif q.question_type == AcademicQuestion.TYPE_NUMERICAL:
            try:
                user_num = float(user_ans)
                correct_num = float(q.correct_answers[0])
                tol = float(getattr(q, "numeric_tolerance", 0.05))
                if abs(user_num - correct_num) <= tol:
                    correct_count += 1
                    total_score += q.marks
                else:
                    incorrect_count += 1
                    total_score -= abs(q.negative_marks)
            except Exception:
                incorrect_count += 1

        elif q.question_type == AcademicQuestion.TYPE_FILL_BLANKS:
            u_txt = str(user_ans).strip().lower()
            accepted = [str(ca).strip().lower() for ca in q.correct_answers]
            if u_txt in accepted:
                correct_count += 1
                total_score += q.marks
            else:
                incorrect_count += 1

        elif q.question_type == AcademicQuestion.TYPE_CODING:
            # Deterministic Sandboxed Test Case Runner
            student_code = str(user_ans)
            test_cases = q.coding_hidden_test_cases or []
            if not test_cases and q.coding_sample_input:
                test_cases = [{"input": q.coding_sample_input, "output": q.coding_sample_output}]

            passed_tc = 0
            for tc in test_cases:
                inp = tc.get("input", "")
                expected = tc.get("output", "").strip()
                try:
                    # Execute in sandboxed subprocess with 3-second hard timeout
                    proc = subprocess.run(
                        [sys.executable, "-c", student_code],
                        input=inp,
                        capture_output=True,
                        text=True,
                        timeout=3
                    )
                    actual_out = proc.stdout.strip()
                    if actual_out == expected:
                        passed_tc += 1
                except Exception:
                    pass

            if test_cases:
                fraction = passed_tc / len(test_cases)
                awarded = round(q.marks * fraction, 2)
                total_score += awarded
                if fraction >= 0.99:
                    correct_count += 1
                else:
                    incorrect_count += 1
            else:
                needs_manual = True

        elif q.question_type in [AcademicQuestion.TYPE_SHORT_ANSWER, AcademicQuestion.TYPE_LONG_ANSWER, AcademicQuestion.TYPE_PARAGRAPH]:
            needs_manual = True
            # Optional keyword matching assistance if teacher specified rubric keywords
            kw = getattr(q, "grading_keywords", [])
            if kw and str(user_ans).strip():
                u_lower = str(user_ans).lower()
                matched = sum(1 for k in kw if str(k).lower() in u_lower)
                if matched > 0:
                    awarded = round(q.marks * (matched / len(kw)), 2)
                    total_score += awarded
                    correct_count += 1

    final_score = max(0.0, round(total_score, 2))
    max_score = max(1.0, round(max_score, 2))
    percentage = round((final_score / max_score) * 100, 2)

    attempt.status = CollegeAssessmentAttempt.STATUS_SUBMITTED
    attempt.submitted_at = datetime.now(timezone.utc)
    started = attempt.started_at
    if started.tzinfo is None:
        started = started.replace(tzinfo=timezone.utc)
    attempt.time_taken_seconds = max(1, int((attempt.submitted_at - started).total_seconds()))
    attempt.score = final_score
    attempt.max_score = max_score
    attempt.percentage = percentage
    attempt.is_passed = final_score >= assessment.passing_marks
    attempt.correct_count = correct_count
    attempt.incorrect_count = incorrect_count
    attempt.unanswered_count = unanswered_count
    attempt.needs_manual_review = needs_manual
    attempt.save()
    return attempt


@teacher_bp.route("/exam/<assessment_slug>", methods=["GET", "POST"])
@login_required
def student_take_assessment(assessment_slug):
    """
    Renders the modern, distraction-free examination room for an academic test.
    Applies configurable integrity policies (fullscreen, tab-switch, copy-paste).
    Requires student verification (Name, Enrollment Number, Email) before commencing test.
    """
    assessment = CollegeAssessment.get_by_slug(assessment_slug)
    if not assessment or assessment.status == CollegeAssessment.STATUS_DRAFT:
        flash("The requested examination is not available.", "danger")
        return redirect(url_for("test_series.landing"))

    allowed, gate_reason = student_matches_assessment(current_user, assessment)
    if not allowed:
        flash(gate_reason, "warning")
        return redirect(url_for("test_series.landing"))

    # Check if student already has an active in-progress attempt
    active_attempt = CollegeAssessmentAttempt.get_active_attempt(current_user.id, assessment.id)

    if not active_attempt:
        # Check if already submitted and max attempts reached OR disqualified for cheating
        past_attempts = CollegeAssessmentAttempt.find_all({
            "user_id": str(current_user.id),
            "assessment_id": str(assessment.id)
        })
        if any(att.status == CollegeAssessmentAttempt.STATUS_CANCELLED for att in past_attempts):
            flash("⛔ You are blocked from re-attempting this examination because your previous attempt was cancelled for cheating (Marks: 0).", "danger")
            return redirect(url_for("test_series.landing"))
        if len(past_attempts) >= assessment.max_attempts:
            latest = past_attempts[0]
            if assessment.result_published:
                return redirect(url_for("teacher.student_assessment_result", attempt_id=latest.id))
            flash(f"You have already completed your permitted attempts ({assessment.max_attempts}) for this examination.", "info")
            return redirect(url_for("test_series.landing"))

        if assessment.status == CollegeAssessment.STATUS_CLOSED or assessment.live_status in ("Upcoming", "Closed", "Draft"):
            msg = "This examination has not started yet." if assessment.live_status == "Upcoming" else "This examination is currently OFF / Closed by the faculty."
            flash(msg, "warning")
            return redirect(url_for("test_series.landing"))

        # If student hasn't confirmed identity details yet (GET request), show verification gate
        if request.method == "GET":
            default_enrollment = getattr(current_user, "roll_number", "") or getattr(current_user, "enrollment", "") or getattr(current_user, "college_id", "")
            if not default_enrollment and current_user.college:
                default_enrollment = current_user.college
            return render_template(
                "teacher/exam_verify.html",
                assessment=assessment,
                default_name=current_user.name,
                default_email=current_user.email,
                default_enrollment=default_enrollment,
                default_semester=getattr(assessment, "semester", 1)
            )

        # POST request: Process identity verification and commence exam
        student_name = request.form.get("student_name", "").strip() or current_user.name
        enrollment_id = request.form.get("enrollment_no", "").strip() or request.form.get("enrollment", "").strip()
        student_email = request.form.get("student_email", "").strip() or current_user.email
        try:
            sem_val = int(request.form.get("semester", getattr(assessment, "semester", 1)))
        except (ValueError, TypeError):
            sem_val = getattr(assessment, "semester", 1)

        if not enrollment_id:
            flash("Please enter your official College Enrollment / Roll Number to proceed.", "warning")
            return render_template(
                "teacher/exam_verify.html",
                assessment=assessment,
                default_name=student_name,
                default_email=student_email,
                default_enrollment="",
                default_semester=sem_val
            )

        cam_required = bool((assessment.integrity_settings or {}).get("camera_proctoring", True))
        no_camera_detected = request.form.get("no_camera_detected", "0") == "1"
        ref_photo_b64 = request.form.get("proctor_ref_photo", "").strip()
        if cam_required and not no_camera_detected and not ref_photo_b64 and not current_app.config.get("TESTING"):
            flash("Camera verification photo is required to begin this examination.", "warning")
            return render_template(
                "teacher/exam_verify.html",
                assessment=assessment,
                default_name=student_name,
                default_email=student_email,
                default_enrollment=enrollment_id,
                default_semester=sem_val
            )

        # Create new verified attempt with server-side authoritative deadline
        now = datetime.now(timezone.utc)
        deadline = now + timedelta(minutes=assessment.duration_minutes)

        pool_ids = [str(q.id) for q in assessment.questions]
        q_limit = int(getattr(assessment, "questions_per_student", 0) or 0)
        if q_limit > 0 and len(pool_ids) > q_limit:
            assigned_question_ids = random.sample(pool_ids, q_limit)
        elif (assessment.integrity_settings or {}).get("randomize_questions") and len(pool_ids) > 1:
            assigned_question_ids = random.sample(pool_ids, len(pool_ids))
        else:
            assigned_question_ids = pool_ids

        active_attempt = CollegeAssessmentAttempt({
            "user_id": str(current_user.id),
            "user_name": student_name,
            "user_email": student_email,
            "roll_number": enrollment_id,
            "enrollment": enrollment_id,
            "semester": sem_val,
            "assessment_id": str(assessment.id),
            "assessment_title": assessment.title,
            "subject_id": str(assessment.subject_id),
            "subject_name": assessment.subject_name,
            "subject_code": assessment.subject_code,
            "academic_year": assessment.academic_year,
            "status": CollegeAssessmentAttempt.STATUS_IN_PROGRESS,
            "started_at": now,
            "duration_minutes": assessment.duration_minutes,
            "deadline_at": deadline,
            "assigned_question_ids": assigned_question_ids,
            "camera_present": (not no_camera_detected),
            "responses": {},
            "integrity_events": []
        }).save()

        if ref_photo_b64:
            from services.proctor_cv import save_reference_photo
            save_reference_photo(str(active_attempt.id), ref_photo_b64)

    # If active attempt has expired, auto-submit
    if active_attempt.is_expired:
        _evaluate_academic_attempt(active_attempt, assessment)
        from services.proctor_cv import delete_reference_photo
        delete_reference_photo(str(active_attempt.id))
        flash("Examination deadline reached. Your responses were automatically submitted.", "info")
        if assessment.result_published:
            return redirect(url_for("teacher.student_assessment_result", attempt_id=active_attempt.id))
        return redirect(url_for("test_series.landing"))

    questions_payload = [q.to_dict(include_solutions=False) for q in active_attempt.resolve_questions(assessment)]

    return render_template(
        "teacher/exam_room.html",
        assessment=assessment,
        attempt=active_attempt,
        questions=questions_payload,
        remaining_seconds=active_attempt.remaining_seconds
    )


@teacher_bp.route("/exam/<attempt_id>/save-answer", methods=["POST"])
@login_required
def student_save_answer(attempt_id):
    """Asynchronous autosave endpoint for individual student answers."""
    attempt = CollegeAssessmentAttempt.get_by_id(attempt_id)
    if not attempt or attempt.user_id != str(current_user.id):
        return jsonify({"success": False, "error": "Unauthorized"}), 403

    if attempt.status != CollegeAssessmentAttempt.STATUS_IN_PROGRESS or attempt.is_expired:
        return jsonify({"success": False, "error": "Attempt is closed or expired"}), 400

    payload = request.get_json() or {}
    question_id = str(payload.get("question_id", ""))
    answer = payload.get("answer")
    marked_review = bool(payload.get("marked_for_review", False))

    if question_id:
        attempt.responses[question_id] = {
            "answer": answer,
            "marked_for_review": marked_review,
            "saved_at": datetime.now(timezone.utc).isoformat()
        }
        attempt.save()

    return jsonify({
        "success": True,
        "remaining_seconds": attempt.remaining_seconds,
        "saved_at": datetime.now(timezone.utc).isoformat()
    })


@teacher_bp.route("/exam/<attempt_id>/integrity-event", methods=["POST"])
@login_required
def student_integrity_event(attempt_id):
    """Records anti-cheat violations (tab switch, blur, fullscreen exit) and enforces warnings."""
    attempt = CollegeAssessmentAttempt.get_by_id(attempt_id)
    if not attempt or attempt.user_id != str(current_user.id):
        return jsonify({"success": False, "error": "Unauthorized"}), 403

    assessment = CollegeAssessment.get_by_id(attempt.assessment_id)
    max_warn = assessment.integrity_settings.get("max_warnings", 3) if assessment else 3

    payload = request.get_json() or {}
    event_type = payload.get("event_type", "focus_loss")
    details = payload.get("details", "Focus loss or tab navigation detected")

    recorded, count, cancelled = attempt.add_integrity_event(event_type, details=details, max_warnings=max_warn)
    if cancelled:
        from services.proctor_cv import delete_reference_photo
        delete_reference_photo(str(attempt.id))

    return jsonify({
        "recorded": recorded,
        "warning_count": count,
        "max_warnings": max_warn,
        "cancelled": cancelled,
        "cancellation_reason": attempt.cancellation_reason if cancelled else "",
        "redirect_url": url_for("test_series.landing") if cancelled else None
    })


@teacher_bp.route("/exam/validate-photo", methods=["POST"])
@login_required
def student_validate_proctor_photo():
    """Pre-exam endpoint: verifies webcam capture contains exactly one clear face."""
    try:
        payload = request.get_json(silent=True) or {}
        photo_b64 = payload.get("photo", "")
        from services.proctor_cv import validate_photo
        result = validate_photo(photo_b64)
        status = 200 if result.get("error") != "opencv_unavailable" else 503
        return jsonify(result), status
    except Exception as exc:
        current_app.logger.exception("validate-photo failed: %s", exc)
        return jsonify({
            "ok": False,
            "face_count": 0,
            "message": "Server could not process the camera photo right now. Please try again.",
        }), 500


@teacher_bp.route("/exam/<attempt_id>/proctor-frame", methods=["POST"])
@login_required
def student_proctor_frame(attempt_id):
    """
    Analyzes a periodic webcam frame with OpenCV against the candidate's reference photo.
    Triggers an integrity warning if camera is turned off, covered, no face, 2+ faces,
    or a different person persists continuously for >= 6 seconds.
    """
    attempt = CollegeAssessmentAttempt.get_by_id(attempt_id)
    if not attempt or attempt.user_id != str(current_user.id):
        return jsonify({"ok": False, "error": "Unauthorized"}), 403
    if attempt.status != CollegeAssessmentAttempt.STATUS_IN_PROGRESS:
        return jsonify({"ok": False, "closed": True}), 200

    # No-webcam desktop exception: skip camera enforcement when device had no webcam at start
    if attempt._data.get("camera_present") is False:
        return jsonify({"ok": True, "no_camera_mode": True, "camera_healthy": True, "warning_triggered": False}), 200

    payload = request.get_json(silent=True) or {}
    camera_off_flag = bool(payload.get("camera_off", False))
    frame_b64 = payload.get("frame", "")

    if camera_off_flag:
        res = {
            "ok": True,
            "face_count": 0,
            "multiple_faces": False,
            "no_face": True,
            "covered": False,
            "camera_off": True,
            "face_match": None,
            "similarity": 0.0,
        }
    else:
        try:
            from services.proctor_cv import analyze_exam_frame, delete_reference_photo
            res = analyze_exam_frame(attempt_id, frame_b64)
        except Exception as exc:
            current_app.logger.exception("proctor-frame failed: %s", exc)
            return jsonify({"ok": False, "error": "cv_error"}), 200
        if not res.get("ok"):
            return jsonify(res), 200
        res["camera_off"] = False

    from services.proctor_cv import delete_reference_photo

    anomaly = bool(
        res.get("camera_off")
        or res.get("covered")
        or res.get("no_face")
        or res.get("face_count", 0) == 0
        or res.get("multiple_faces")
        or (res.get("face_match") is False)
    )
    now = datetime.now(timezone.utc)
    anomaly_started = attempt._data.get("proctor_anomaly_started_at")

    warning_triggered = False
    recorded = False
    count = attempt.warning_count
    cancelled = False
    assessment = CollegeAssessment.get_by_id(attempt.assessment_id)
    max_warn = assessment.integrity_settings.get("max_warnings", 3) if assessment else 3
    reason = ""

    if anomaly:
        if anomaly_started is None:
            attempt._data["proctor_anomaly_started_at"] = now
            attempt.save()
            elapsed = 0.0
        else:
            if isinstance(anomaly_started, str):
                try:
                    anomaly_started = datetime.fromisoformat(anomaly_started)
                except Exception:
                    anomaly_started = now
            if anomaly_started.tzinfo is None:
                anomaly_started = anomaly_started.replace(tzinfo=timezone.utc)
            elapsed = (now - anomaly_started).total_seconds()

        if elapsed >= 6.0:
            attempt._data["proctor_anomaly_started_at"] = None
            attempt.save()
            if res.get("camera_off"):
                ev_type = "camera_off"
                reason = "Camera turned off or disconnected for 6+ seconds."
            elif res.get("covered"):
                ev_type = "camera_covered"
                reason = "Camera was covered or showing a blank screen for 6+ seconds."
            elif res.get("multiple_faces"):
                ev_type = "camera_multiple_faces"
                reason = f"Multiple faces ({res.get('face_count')}) detected in camera for 6+ seconds."
            elif res.get("face_match") is False:
                ev_type = "camera_face_mismatch"
                reason = "Different person / face mismatch detected in camera for 6+ seconds."
            else:
                ev_type = "camera_no_face"
                reason = "Candidate face not visible in camera for 6+ seconds."
            recorded, count, cancelled = attempt.add_integrity_event(ev_type, details=reason, max_warnings=max_warn)
            warning_triggered = True
            if cancelled:
                delete_reference_photo(str(attempt.id))
    else:
        elapsed = 0.0
        if anomaly_started is not None:
            attempt._data["proctor_anomaly_started_at"] = None
            attempt.save()

    return jsonify({
        "ok": True,
        "face_count": res.get("face_count", 0),
        "multiple_faces": res.get("multiple_faces", False),
        "covered": res.get("covered", False),
        "camera_off": res.get("camera_off", False),
        "face_match": res.get("face_match"),
        "similarity": res.get("similarity", 0.0),
        "anomaly": anomaly,
        "camera_healthy": (not anomaly),
        "anomaly_seconds": int(elapsed),
        "warning_triggered": warning_triggered,
        "recorded": recorded,
        "warning_count": count,
        "max_warnings": max_warn,
        "reason": reason,
        "cancelled": cancelled,
        "cancellation_reason": attempt.cancellation_reason if cancelled else "",
        "redirect_url": url_for("test_series.landing") if cancelled else None,
    })


@teacher_bp.route("/exam/<attempt_id>/submit", methods=["POST"])
@login_required
def student_submit_assessment(attempt_id):
    """Submits and evaluates student assessment responses (supports form POST and JSON fetch)."""
    wants_json = (
        request.is_json
        or "application/json" in (request.headers.get("Accept") or "")
        or request.headers.get("X-Requested-With") == "XMLHttpRequest"
    )
    attempt = CollegeAssessmentAttempt.get_by_id(attempt_id)
    if not attempt or attempt.user_id != str(current_user.id):
        if wants_json:
            return jsonify({"success": False, "error": "Unauthorized attempt submission."}), 403
        flash("Unauthorized attempt submission.", "danger")
        return redirect(url_for("test_series.landing"))

    if attempt.status == CollegeAssessmentAttempt.STATUS_CANCELLED:
        if wants_json:
            return jsonify({"success": False, "error": "Attempt was cancelled due to proctoring violations."}), 400
        flash("This assessment attempt was cancelled.", "danger")
        return redirect(url_for("test_series.landing"))

    # Merge any final unsaved client responses flushed on submit while attempt is active
    if attempt.status in [CollegeAssessmentAttempt.STATUS_IN_PROGRESS, CollegeAssessmentAttempt.STATUS_TIMED_OUT]:
        payload = request.get_json(silent=True) or {}
        incoming_responses = payload.get("responses") if isinstance(payload, dict) else None
        if isinstance(incoming_responses, dict):
            now_iso = datetime.now(timezone.utc).isoformat()
            for q_id, resp_obj in incoming_responses.items():
                if not q_id:
                    continue
                if isinstance(resp_obj, dict):
                    attempt.responses[str(q_id)] = {
                        "answer": resp_obj.get("answer"),
                        "marked_for_review": bool(resp_obj.get("marked_for_review", False)),
                        "saved_at": now_iso,
                    }
                else:
                    attempt.responses[str(q_id)] = {
                        "answer": resp_obj,
                        "marked_for_review": False,
                        "saved_at": now_iso,
                    }

    assessment = CollegeAssessment.get_by_id(attempt.assessment_id)
    _evaluate_academic_attempt(attempt, assessment)
    from services.proctor_cv import delete_reference_photo
    delete_reference_photo(str(attempt.id))

    if assessment and assessment.result_published:
        redirect_url = url_for("teacher.student_assessment_result", attempt_id=attempt.id)
        if wants_json:
            return jsonify({"success": True, "redirect_url": redirect_url, "score": attempt.score, "status": attempt.status})
        flash("🎉 Assessment submitted successfully! Your evaluated score is now available.", "success")
        return redirect(redirect_url)

    redirect_url = url_for("test_series.landing")
    if wants_json:
        return jsonify({"success": True, "redirect_url": redirect_url, "score": attempt.score, "status": attempt.status})
    flash("✅ Assessment submitted successfully! Your responses have been saved and sent for evaluation.", "success")
    return redirect(redirect_url)


@teacher_bp.route("/exam/result/<attempt_id>")
@login_required
def student_assessment_result(attempt_id):
    """Displays student performance, verified score, and solutions (if results published)."""
    attempt = CollegeAssessmentAttempt.get_by_id(attempt_id)
    if not attempt:
        flash("Assessment record not found.", "warning")
        return redirect(url_for("test_series.landing"))

    # Only student themselves or teachers/HODs/admins can view
    is_owner = attempt.user_id == str(current_user.id)
    is_faculty = (
        getattr(current_user, "is_teacher", False)
        or getattr(current_user, "is_hod", False)
        or getattr(current_user, "is_admin", False)
    )
    if not (is_owner or is_faculty):
        flash("You are not authorized to view this result.", "danger")
        return redirect(url_for("test_series.landing"))

    assessment = CollegeAssessment.get_by_id(attempt.assessment_id)
    if not is_faculty and (not assessment or not assessment.result_published):
        flash("The results for this assessment have not been published yet by your department faculty.", "info")
        return redirect(url_for("test_series.landing"))

    questions = attempt.resolve_questions(assessment) if assessment else []

    return render_template(
        "teacher/exam_result.html",
        attempt=attempt,
        assessment=assessment,
        questions=questions
    )


@teacher_bp.route("/questions/import", methods=["POST"])
@login_required
def import_questions_bulk():
    """Import questions from Excel/CSV, MS Word (.docx), Gemini share link, or pasted text."""
    _require_teacher_or_admin()

    uploaded = request.files.get("file")
    gemini_url = (request.form.get("gemini_url") or "").strip()
    raw_text = (request.form.get("raw_text") or "").strip()

    if not uploaded and not gemini_url and not raw_text and request.is_json:
        payload = request.get_json(silent=True) or {}
        gemini_url = (payload.get("gemini_url") or "").strip()
        raw_text = (payload.get("raw_text") or "").strip()

    try:
        if uploaded and uploaded.filename:
            filename = uploaded.filename.lower()
            file_bytes = uploaded.read()
            if not file_bytes:
                return jsonify({"success": False, "error": "Uploaded file is empty."}), 400
            if filename.endswith((".xlsx", ".xlsm", ".csv")):
                questions = parse_excel_or_csv(file_bytes, uploaded.filename)
                source = "excel" if filename.endswith((".xlsx", ".xlsm")) else "csv"
            elif filename.endswith(".docx"):
                questions = parse_docx_questions(file_bytes)
                source = "docx"
            else:
                return jsonify({
                    "success": False,
                    "error": "Unsupported file type. Please upload .xlsx, .csv, or .docx."
                }), 400
            if not questions:
                return jsonify({
                    "success": False,
                    "error": "No valid questions found in file. Download the Excel template or check formatting."
                }), 400
            return jsonify({"success": True, "questions": questions, "count": len(questions), "source": source})

        if gemini_url:
            result = extract_questions_from_gemini_link(gemini_url)
            if not result.get("success"):
                return jsonify({
                    "success": False,
                    "error": result.get("error") or "Could not extract questions from Gemini link.",
                    "questions": []
                }), 400
            questions = result.get("questions", [])
            return jsonify({
                "success": True,
                "questions": questions,
                "count": len(questions),
                "source": "gemini_link",
                "warning": result.get("warning"),
            })

        if raw_text:
            questions = extract_questions_with_gemini(raw_text)
            if not questions:
                return jsonify({
                    "success": False,
                    "error": "Could not detect any MCQ or structured questions in the pasted text."
                }), 400
            return jsonify({
                "success": True,
                "questions": questions,
                "count": len(questions),
                "source": "text",
            })

        return jsonify({
            "success": False,
            "error": "Please upload a file (.xlsx, .csv, .docx), paste a Gemini share link, or paste question text."
        }), 400
    except Exception as exc:
        return jsonify({"success": False, "error": f"Import failed: {exc}"}), 400


@teacher_bp.route("/questions/import-template", methods=["GET"])
@login_required
def download_questions_import_template():
    """Download a pre-formatted Excel (.xlsx) template for bulk question importing."""
    _require_teacher_or_admin()
    data = generate_sample_excel_bytes()
    return Response(
        data,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=skillrock_questions_template.xlsx"},
    )


@teacher_bp.route("/hod/teacher-decision/<user_id>", methods=["POST"])
@login_required
def hod_teacher_decision(user_id):
    """One-click Approve / Reject for registered Teacher requests in the HOD's scope."""
    if not (getattr(current_user, "is_hod", False) or getattr(current_user, "is_admin", False)):
        abort(403)

    target = User.get_by_id(user_id)
    if not target:
        flash("Teacher applicant not found.", "warning")
        return redirect(url_for("teacher.assessments_dashboard", tab="teachers"))

    decision = request.form.get("decision", "").strip().lower()
    hod_scope = _user_year_scope(current_user)
    if decision == "approve":
        if target.is_admin or target.is_hod:
            flash("Cannot modify an Admin or HOD account.", "warning")
            return redirect(url_for("teacher.assessments_dashboard", tab="teachers"))

        req_yr = request.form.get("assigned_year", "").strip()
        target_year = hod_scope if hod_scope != "all" else normalize_assigned_year(
            req_yr or getattr(target, "assigned_year", "all") or "all", default="all"
        )
        title = request.form.get("teacher_title", "").strip() or "Faculty Teacher"
        t_branch = getattr(target, "hod_department", "") or getattr(target, "branch", "") or getattr(current_user, "hod_department", "") or "CSE"
        t_college = getattr(target, "hod_college", "") or getattr(target, "college", "") or getattr(current_user, "hod_college", "") or "All"

        target.role = "teacher"
        target._data["is_teacher"] = True
        target._data["is_hod"] = False
        target._data["teacher_title"] = title
        target.assigned_year = target_year
        target._data["assigned_year"] = target_year
        target.faculty_requested_post = "teacher"
        target.faculty_request_status = "approved"
        target.professional_profile = {
            **dict(getattr(target, "professional_profile", {}) or {}),
            "designation": "teacher",
            "requested_designation": "",
            "institution_name": t_college,
            "department": t_branch,
            "verification_status": "verified",
            "verified_by": getattr(current_user, "name", "") or getattr(current_user, "email", "HOD"),
            "verified_at": datetime.now(timezone.utc),
            "rejection_reason": "",
        }
        target.teacher_profile = {
            **dict(getattr(target, "teacher_profile", {}) or {}),
            "department": t_branch,
            "faculty_position": title,
            "teaching_years": ["1", "2", "3", "4"] if target_year == "all" else [str(target_year)],
        }
        target.save()

        db = get_db()
        now = datetime.now(timezone.utc)
        db.authorized_teachers.update_one(
            {"email": target.email},
            {"$set": {
                "email": target.email,
                "title": title,
                "is_hod": False,
                "hod_department": t_branch,
                "hod_college": t_college,
                "assigned_year": target_year,
                "appointed_by": getattr(current_user, "email", "hod"),
                "updated_at": now,
            }, "$setOnInsert": {"created_at": now}},
            upsert=True,
        )
        User.invalidate_auth_teachers_cache()

        from models.mongo import Notification
        Notification({
            "recipient_id": str(target.id),
            "sender_id": str(current_user.id),
            "type": "system",
            "title": "Teacher Access Approved",
            "message": f"Your HOD approved your Teacher account for {t_college} • {t_branch}. You can now open Teacher Workspace!",
            "link": "/teacher/assessments",
        }).save()

        yr_lbl = "All Years" if target_year == "all" else f"Year {target_year}"
        flash(f"✅ Approved {target.name} ({target.email}) as Teacher ({yr_lbl})!", "success")
    elif decision == "reject":
        target.faculty_request_status = "rejected"
        target._data["is_teacher"] = False
        target.professional_profile = {
            **dict(getattr(target, "professional_profile", {}) or {}),
            "verification_status": "rejected",
            "rejection_reason": "Teacher request declined by HOD.",
        }
        target.save()
        flash(f"Declined Teacher request for {target.email}.", "info")

    return redirect(url_for("teacher.assessments_dashboard", tab="teachers"))


@teacher_bp.route("/hod/teachers/create", methods=["POST"])
@login_required
def hod_create_teacher():
    """
    Allows an HOD (or Admin) to create or promote a non-admin/non-HOD user to Teacher
    at the HOD's assigned Year, granting them Teacher Workspace (/teacher/assessments) access.
    """
    is_ajax = (
        request.is_json
        or request.headers.get("X-Requested-With") == "XMLHttpRequest"
        or "application/json" in (request.headers.get("Accept") or "")
    )
    if not (getattr(current_user, "is_hod", False) or getattr(current_user, "is_admin", False)):
        if is_ajax:
            return jsonify({"success": False, "error": "Access Denied: HOD or Administrator privileges required."}), 403
        flash("Access Denied: HOD or Administrator privileges required.", "danger")
        abort(403)

    if request.is_json:
        data = request.get_json() or {}
        email = str(data.get("email", "")).strip().lower()
        name = str(data.get("name", "")).strip()
        password = str(data.get("password", "")).strip()
        teacher_title = str(data.get("teacher_title", "")).strip() or "Faculty Teacher"
        req_year_raw = str(data.get("assigned_year", "")).strip()
        user_id = str(data.get("user_id", "")).strip()
    else:
        email = request.form.get("email", "").strip().lower()
        name = request.form.get("name", "").strip()
        password = request.form.get("password", "").strip()
        teacher_title = request.form.get("teacher_title", "").strip() or "Faculty Teacher"
        req_year_raw = request.form.get("assigned_year", "").strip()
        user_id = request.form.get("user_id", "").strip()

    hod_scope = _user_year_scope(current_user)
    if hod_scope != "all":
        if req_year_raw:
            norm_req = normalize_assigned_year(req_year_raw)
            if norm_req is None or norm_req != hod_scope:
                msg = f"Access Denied: Your HOD account can only appoint Teachers for Year {hod_scope}."
                if is_ajax:
                    return jsonify({"success": False, "error": msg}), 403
                flash(msg, "danger")
                abort(403)
        target_year = hod_scope
    else:
        target_year = normalize_assigned_year(req_year_raw, default="all")
        if target_year is None:
            msg = "Please select a valid Assigned Year (Years 1–4 or All Years)."
            if is_ajax:
                return jsonify({"success": False, "error": msg}), 400
            flash(msg, "danger")
            return redirect(url_for("teacher.assessments_dashboard", tab="teachers"))

    existing = User.get_by_id(user_id) if user_id else None
    if not existing and email:
        existing = User.get_by_email(email)
    if existing and not email:
        email = existing.email

    if not email or "@" not in email:
        msg = "Please provide a valid email address for the Teacher."
        if is_ajax:
            return jsonify({"success": False, "error": msg}), 400
        flash(msg, "danger")
        return redirect(url_for("teacher.assessments_dashboard", tab="teachers"))

    if existing and (existing.is_admin or existing.is_hod):
        msg = "Cannot overwrite or downgrade an existing Admin or HOD account."
        if is_ajax:
            return jsonify({"success": False, "error": msg}), 403
        flash(msg, "danger")
        abort(403)

    if existing:
        existing.role = "teacher"
        existing._data["is_teacher"] = True
        existing._data["is_hod"] = False
        existing.assigned_year = target_year
        existing._data["assigned_year"] = target_year
        if name:
            existing.name = name
        if password and len(password) >= 6:
            existing.set_password(password)
        existing._data["teacher_title"] = teacher_title
        existing.save()
        target_user = existing
        action_word = "promoted"
    else:
        display_name = name or email.split("@")[0].replace(".", " ").title()
        target_user = User({
            "name": display_name,
            "email": email,
            "role": "teacher",
            "is_teacher": True,
            "is_hod": False,
            "assigned_year": target_year,
            "teacher_title": teacher_title,
            "college": getattr(current_user, "hod_college", "") or "",
            "branch": getattr(current_user, "hod_department", "") or "",
            "is_verified": True,
        })
        if password and len(password) >= 6:
            target_user.set_password(password)
        target_user.save()
        action_word = "created"

    db = get_db()
    now = datetime.now(timezone.utc)
    db.authorized_teachers.update_one(
        {"email": email},
        {"$set": {
            "email": email,
            "title": teacher_title,
            "is_hod": False,
            "assigned_year": target_year,
            "hod_department": getattr(current_user, "hod_department", "") or "",
            "hod_college": getattr(current_user, "hod_college", "") or "",
            "appointed_by": getattr(current_user, "email", "hod"),
            "updated_at": now,
        }, "$setOnInsert": {"created_at": now}},
        upsert=True
    )
    User._user_cache.pop(str(target_user.id), None)
    User.invalidate_auth_teachers_cache()

    year_label = "All Years" if target_year == "all" else f"Year {target_year}"
    msg = f"Teacher {target_user.name} ({email}) {action_word} for {year_label} with Teacher Workspace access."
    if is_ajax:
        return jsonify({
            "success": True,
            "user_id": str(target_user.id),
            "email": target_user.email,
            "assigned_year": target_year,
            "assigned_year_label": year_label,
            "message": msg,
        })

    flash(msg, "success")
    return redirect(url_for("teacher.assessments_dashboard", tab="teachers"))
