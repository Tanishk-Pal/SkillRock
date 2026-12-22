"""
Skill Rock — Learn & Build Blueprint
Core Learning Platform: Free curated video courses, real-world project assignments,
student submission workflow, project review tracking, and tamper-proof certificate generation.
"""

import re
import logging
from urllib.parse import urlparse
from datetime import datetime, timezone
from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    jsonify,
    abort,
    current_app
)
from flask_login import login_required, current_user
from models import (
    get_db,
    User,
    Course,
    Assignment,
    Enrollment,
    Submission,
    Review,
    Certificate,
    SwapRequest,
    Connection,
    extract_youtube_id,
    slugify
)
from models.mongo import _to_obj_id
from services.quiz_evaluator import sanitize_for_student, evaluate_quiz_submission

logger = logging.getLogger(__name__)

learning_bp = Blueprint("learning", __name__, url_prefix="/learning")


# ==============================================================================
# Helper Functions & URL Validation
# ==============================================================================

def is_valid_url(url):
    """Validates if a URL is well-formed with http/https scheme and a valid network domain."""
    if not url or not isinstance(url, str):
        return False
    url = url.strip()
    try:
        parsed = urlparse(url)
        return parsed.scheme in ["http", "https"] and bool(parsed.netloc) and ("." in parsed.netloc or parsed.hostname == "localhost")
    except Exception:
        return False


def is_valid_github_url(url):
    """Validates that a URL is a legitimate public GitHub repository link."""
    if not is_valid_url(url):
        return False
    pattern = r"^https?:\/\/(www\.)?github\.com\/[a-zA-Z0-9_\-\.]+\/[a-zA-Z0-9_\-\.]+(\/.*)?$"
    return bool(re.match(pattern, url.strip()))


# ==============================================================================
# Curated Study Interests (Bubble Selection for Students)
# ==============================================================================

AVAILABLE_INTERESTS = [
    {
        "id": "Programming",
        "name": "Programming",
        "icon": "code",
        "emoji": "💻",
        "description": "Python, C++, Java, Object-Oriented Design & Scripting"
    },
    {
        "id": "Web Development",
        "name": "Web Development",
        "icon": "globe",
        "emoji": "🌐",
        "description": "HTML5, CSS3, JavaScript ES6+, React & Full-Stack Apps"
    },
    {
        "id": "AI & Machine Learning",
        "name": "AI & Machine Learning",
        "icon": "cpu",
        "emoji": "🤖",
        "description": "Data Modeling, Neural Networks, Computer Vision & LLMs"
    },
    {
        "id": "Data Science",
        "name": "Data Science",
        "icon": "bar-chart-2",
        "emoji": "📊",
        "description": "SQL, Pandas, NumPy, Data Cleaning & Analytics Dashboards"
    },
    {
        "id": "Mobile App Development",
        "name": "Mobile Apps",
        "icon": "smartphone",
        "emoji": "📱",
        "description": "Flutter, Dart, Android & Cross-Platform Mobile Applications"
    },
    {
        "id": "Cloud & DevOps",
        "name": "Cloud & DevOps",
        "icon": "cloud",
        "emoji": "☁️",
        "description": "Docker, Linux, Production Deployments, CI/CD & Cloud APIs"
    },
    {
        "id": "Cybersecurity",
        "name": "Cybersecurity",
        "icon": "shield-check",
        "emoji": "🛡️",
        "description": "Network Security, Web Pentesting, Safe Auth & Defense"
    },
    {
        "id": "UI/UX Design",
        "name": "UI/UX Design",
        "icon": "layout",
        "emoji": "🎨",
        "description": "Figma, User Research, Wireframes, Responsive Design Systems"
    },
    {
        "id": "Database Engineering",
        "name": "Databases",
        "icon": "database",
        "emoji": "🗄️",
        "description": "PostgreSQL, MongoDB, Redis, Schema Design & Performance"
    },
    {
        "id": "Tech Fundamentals & DSA",
        "name": "Tech & DSA",
        "icon": "terminal",
        "emoji": "⚡",
        "description": "Data Structures, Algorithms, Problem Solving & System Design"
    }
]


# ==============================================================================
# 0. Student Study Interests Onboarding (Interactive Bubble Form)
# ==============================================================================

@learning_bp.route("/onboarding", methods=["GET", "POST"])
@learning_bp.route("/interests", methods=["GET", "POST"])
@login_required
def onboarding_interests():
    """
    Interactive bubble selection onboarding for student interests.
    Allows students to pick up to 3 topics (Programming, Web Dev, AI, etc.)
    that automatically personalize their course feed and project recommendations.
    """
    if request.method == "POST":
        if request.is_json:
            data = request.get_json() or {}
            selected = data.get("interests", [])
        else:
            selected = request.form.getlist("interests")
            if not selected and request.form.get("interests"):
                selected = [s.strip() for s in request.form.get("interests").split(",") if s.strip()]

        clean = [str(x).strip() for x in selected if str(x).strip()][:3]
        if not clean:
            if request.is_json:
                return jsonify({"success": False, "error": "Please select at least 1 study interest."}), 400
            flash("Please choose at least 1 topic to customize your learning journey.", "warning")
            return redirect(url_for("learning.onboarding_interests"))

        current_user.set_interests(clean)
        logger.info(f"Student {current_user.email} updated study interests: {clean}")

        if request.is_json:
            return jsonify({
                "success": True,
                "interests": clean,
                "redirect": url_for("learning.courses_list")
            })

        flash(f"Your learning journey is customized for: {', '.join(clean)}! Explore curated courses below.", "success")
        return redirect(url_for("learning.courses_list"))

    return render_template(
        "learning/onboarding_interests.html",
        available_interests=AVAILABLE_INTERESTS,
        user_interests=current_user.interests
    )


# ==============================================================================
# 1. Course Catalogue (Browse & Discover Free Courses)
# ==============================================================================

@learning_bp.route("")
@learning_bp.route("/")
@learning_bp.route("/courses")
def courses_list():
    """
    Public Course Catalogue.
    Allows students to browse curated free learning courses with category,
    difficulty, and search filtering. Personalizes ranking based on student's
    selected interest bubbles.
    """
    try:
        category = request.args.get("category", "").strip()
        difficulty = request.args.get("difficulty", "").strip()
        language = request.args.get("language", "").strip()
        search = request.args.get("q", "").strip()

        query = {"is_published": True}
        if category and category != "All":
            query["category"] = category
        if difficulty and difficulty != "All":
            query["difficulty"] = difficulty
        if language and language != "All":
            query["language"] = {"$regex": f"^{re.escape(language)}$", "$options": "i"}
        if search:
            safe_search = re.escape(search)
            query["$or"] = [
                {"title": {"$regex": safe_search, "$options": "i"}},
                {"description": {"$regex": safe_search, "$options": "i"}},
                {"category": {"$regex": safe_search, "$options": "i"}},
                {"instructor": {"$regex": safe_search, "$options": "i"}},
                {"language": {"$regex": safe_search, "$options": "i"}}
            ]

        if (not category or category == "All") and not difficulty and not language and not search:
            courses = Course.get_published_courses() or []
        else:
            courses = Course.find_all(query=query, sort=[("created_at", -1)]) or []
            if courses:
                course_ids = [str(c.id) for c in courses]
                asg_map = Assignment.get_by_courses(course_ids)
                from collections import Counter
                try:
                    db = get_db()
                    enrollment_counts = Counter(
                        str(e.get("course_id"))
                        for e in db.enrollments.find({"course_id": {"$in": course_ids}}, {"course_id": 1, "_id": 0})
                    )
                except Exception:
                    enrollment_counts = {}
                for c in courses:
                    c._cached_assignment = asg_map.get(str(c.id))
                    c._cached_enrolled_count = enrollment_counts.get(str(c.id), 0)

        # Collect enrolled course IDs and certified course IDs for the logged-in user
        enrolled_course_ids = set()
        completed_course_ids = set()
        user_interests = []
        recommended_courses = []
        other_courses = []

        if current_user.is_authenticated:
            try:
                user_enrollments = Enrollment.find_by_user(current_user.id) or []
                for e in user_enrollments:
                    enrolled_course_ids.add(str(getattr(e, "course_id", "")))
                    if getattr(e, "status", "") == "completed":
                        completed_course_ids.add(str(getattr(e, "course_id", "")))
            except Exception as e_enr:
                logger.warning(f"Could not load enrollments for user {current_user.id}: {e_enr}")

            try:
                user_interests = [str(i).strip() for i in (current_user.interests or []) if str(i).strip()]
            except Exception as e_int:
                logger.warning(f"Could not read user interests: {e_int}")
                user_interests = []

        # Personalized Recommendation Algorithm:
        # If the user has selected interests and hasn't explicitly applied a narrow category filter,
        # partition courses into recommended (matching chosen interests) and others.
        if user_interests and (not category or category == "All") and not search:
            norm_interests = [str(i).lower() for i in user_interests if i]
            for c in courses:
                c_cat = str(getattr(c, "category", "") or "").lower()
                c_title = str(getattr(c, "title", "") or "").lower()
                # Check match against user's interest bubbles
                matched = any(
                    interest in c_cat or c_cat in interest or interest in c_title
                    for interest in norm_interests
                )
                if matched:
                    recommended_courses.append(c)
                else:
                    other_courses.append(c)
        else:
            other_courses = list(courses)

        # Distinct categories for filter pills (in-memory extraction when viewing all courses, avoiding remote roundtrip)
        available_categories = []
        try:
            if not category or category == "All":
                cat_set = set(str(getattr(c, "category", "")).strip() for c in courses if getattr(c, "category", None))
                available_categories = sorted(list(cat_set))
            if not available_categories:
                db = get_db()
                raw_cats = db.courses.distinct("category", {"is_published": True}) or []
                available_categories = [str(c).strip() for c in raw_cats if c and str(c).strip()]
        except Exception as e_cat:
            logger.warning(f"Could not fetch distinct categories: {e_cat}")
            available_categories = ["Programming", "Web Development", "AI & Machine Learning", "Data Science", "Mobile Apps"]

        active_challenges = []
        try:
            from models.challenge import MonthlyChallenge
            active_challenges = MonthlyChallenge.get_all_active() or []
        except Exception as e_ch:
            logger.warning(f"Could not fetch active challenges: {e_ch}")

        # 4 Random Suggested Campus Peers (Instagram-Style Study Buddies)
        suggested_peers = []
        try:
            connected_user_ids = set()
            pending_outgoing_ids = set()
            pending_incoming_ids = set()

            if current_user.is_authenticated and current_user.id:
                my_id_str = str(current_user.id)
                user_conns = Connection.find_by_user(current_user.id) or []
                for c in user_conns:
                    u1 = str(getattr(c, "user1_id", ""))
                    u2 = str(getattr(c, "user2_id", ""))
                    connected_user_ids.add(u2 if u1 == my_id_str else u1)

                user_sent = SwapRequest.find_by_sender(current_user.id) or []
                pending_outgoing_ids = {
                    str(getattr(r, "receiver_id", ""))
                    for r in user_sent
                    if getattr(r, "status", "") == "pending"
                }

                user_rec = SwapRequest.find_by_receiver(current_user.id) or []
                pending_incoming_ids = {
                    str(getattr(r, "sender_id", ""))
                    for r in user_rec
                    if getattr(r, "status", "") == "pending"
                }

            peer_query = {}
            if current_user.is_authenticated and current_user.id:
                peer_query["_id"] = {"$ne": _to_obj_id(current_user.id)}

            # Bounded projected query instead of scanning every user in MongoDB
            from models import get_db
            peer_docs = list(
                get_db().users.find(
                    peer_query,
                    {
                        "name": 1,
                        "branch": 1,
                        "college": 1,
                        "year": 1,
                        "avatar_seed": 1,
                        "google_picture": 1,
                        "teaching_skills": 1,
                        "learning_skills": 1,
                        "created_at": 1,
                    },
                )
                .sort("created_at", -1)
                .limit(24)
            )
            all_candidates = [User(d) for d in peer_docs]
            if all_candidates:
                import random
                # Instant in-memory filter (0ms)
                unconnected = [u for u in all_candidates if str(u.id) not in connected_user_ids]
                pool = unconnected if len(unconnected) >= 4 else all_candidates
                sample_users = random.sample(pool, min(4, len(pool)))

                for u in sample_users:
                    score = 85
                    if current_user.is_authenticated and current_user.id:
                        try:
                            from services.matching import calculate_match_score
                            m_data = calculate_match_score(current_user, u)
                            score = m_data.get("score", 85)
                        except Exception:
                            score = 85
                    else:
                        score = random.randint(86, 98)

                    uid_str = str(u.id)
                    is_conn = uid_str in connected_user_ids
                    is_pending_out = uid_str in pending_outgoing_ids if not is_conn else False
                    is_pending_in = uid_str in pending_incoming_ids if not is_conn else False

                    top_skill = "Python & DSA"
                    if u.teaching_skills and len(u.teaching_skills) > 0:
                        top_skill = u.teaching_skills[0].name

                    suggested_peers.append({
                        "user": u,
                        "score": score,
                        "teach_skill": top_skill,
                        "is_connected": is_conn,
                        "is_pending_outgoing": is_pending_out,
                        "is_pending_incoming": is_pending_in
                    })
        except Exception as e_peers:
            logger.warning(f"Could not load suggested peers: {e_peers}")
            suggested_peers = []

        return render_template(
            "learning/courses.html",
            courses=courses,
            recommended_courses=recommended_courses,
            other_courses=other_courses,
            active_challenges=active_challenges,
            user_interests=user_interests,
            available_interests=AVAILABLE_INTERESTS,
            selected_category=category,
            selected_difficulty=difficulty,
            selected_language=language,
            search_query=search,
            available_categories=available_categories,
            enrolled_course_ids=enrolled_course_ids,
            completed_course_ids=completed_course_ids,
            suggested_peers=suggested_peers,
            total_courses=len(courses)
        )
    except Exception as e:
        logger.exception(f"Unhandled error in courses_list: {e}")
        flash("An error occurred while loading the courses catalogue. Please refresh or try again.", "danger")
        return render_template(
            "learning/courses.html",
            courses=[],
            recommended_courses=[],
            other_courses=[],
            active_challenges=[],
            user_interests=[],
            available_interests=AVAILABLE_INTERESTS,
            selected_category="",
            selected_difficulty="",
            selected_language="",
            search_query="",
            available_categories=["Programming", "Web Development", "AI & Machine Learning", "Data Science"],
            enrolled_course_ids=set(),
            completed_course_ids=set(),
            total_courses=0
        )


# ==============================================================================
# 2. Course Details & Learning Player Page
# ==============================================================================
# Auto-Enrollment Helper
# ==============================================================================

def auto_enroll_student_in_course(user, target_ref):
    """
    Auto-enrolls a user in a course specified by slug, ID, or course URL.
    Idempotent: if already enrolled, preserves existing progress and returns course.
    """
    if not user or not user.is_authenticated or not target_ref:
        return None

    slug_or_id = str(target_ref).strip()
    if "/courses/" in slug_or_id:
        match = re.search(r'/courses/([^/?#]+)', slug_or_id)
        if match:
            slug_or_id = match.group(1).strip()

    course = Course.get_by_slug(slug_or_id)
    if not course:
        try:
            course = Course.get_by_id(slug_or_id)
        except Exception:
            course = None

    if not course:
        return None

    user_id_str = str(user.id)
    course_id_str = str(course.id)

    enrollment = Enrollment.get_by_user_course(user_id_str, course_id_str)
    if not enrollment:
        try:
            enrollment = Enrollment({
                "user_id": user_id_str,
                "course_id": course_id_str,
                "status": "enrolled",
                "created_at": datetime.now(timezone.utc)
            })
            enrollment.save()
            Course.invalidate_published_cache()
        except Exception:
            enrollment = Enrollment.get_by_user_course(user_id_str, course_id_str)

    return course


# ==============================================================================
# 2. Course Details & Learning Player Page
# ==============================================================================

@learning_bp.route("/courses/<slug>/start")
def start_course(slug):
    """
    One-click Start Learning endpoint.
    - If unauthenticated: redirects to /register?next=/learning/courses/<slug>.
    - If authenticated: auto-enrolls student and redirects directly to the course player.
    """
    course = Course.get_by_slug(slug)
    if not course:
        try:
            course = Course.get_by_id(slug)
        except Exception:
            course = None

    if not course:
        flash("The requested course could not be found.", "warning")
        return redirect(url_for("learning.courses_list"))

    course_slug = course.slug or slug

    if not current_user.is_authenticated:
        return redirect(url_for("auth.register", next=url_for("learning.course_detail", slug=course_slug)))

    # Premium payment check
    if getattr(course, "is_paid", False) and getattr(course, "price", 0) > 0:
        from services.payment_service import verify_student_unlock
        if not verify_student_unlock(current_user, "course", str(course.id)):
            flash(f"'{course.title}' is a premium course (₹{int(course.price)}). Please complete checkout to unlock your lectures & certificate.", "info")
            return redirect(url_for("payment.checkout", item_type="course", item_id=str(course.id)))

    # Auto-enroll student if not yet enrolled
    auto_enroll_student_in_course(current_user, course.id)

    return redirect(url_for("learning.course_detail", slug=course_slug, player=1, _anchor="skillrockPlayerFrame"))


@learning_bp.route("/courses/<slug>")
def course_detail(slug):
    """
    Dedicated Course Page.
    Features YouTube video embed, course objectives, syllabus,
    practical project assignment briefing, and enrolment trigger.
    """
    course = Course.get_by_slug(slug)
    if not course:
        # Fallback check by MongoDB ObjectId
        course = Course.get_by_id(slug)
    if not course or (not course.is_published and not getattr(current_user, "is_admin", False)):
        flash("The requested course could not be found or is not yet published.", "warning")
        return redirect(url_for("learning.courses_list"))

    assignment = course.assignment
    enrollment = None
    submission = None
    certificate = None

    if current_user.is_authenticated:
        # Auto-enrollment via query parameter (e.g. ?start=1 or ?enrol=1)
        is_start_request = request.args.get("start") in ["1", "true", "True"] or request.args.get("enrol") in ["1", "true", "True"]
        if is_start_request:
            from services.payment_service import verify_student_unlock
            if verify_student_unlock(current_user, "course", str(course.id)):
                existing = Enrollment.get_by_user_course(current_user.id, course.id)
                if not existing:
                    auto_enroll_student_in_course(current_user, course.id)
                    flash(f"🎉 Enrolled in {course.title}! Your learning session has started.", "success")
            else:
                flash(f"'{course.title}' is a premium course (₹{int(course.price)}). Please complete checkout to unlock access.", "info")
                return redirect(url_for("payment.checkout", item_type="course", item_id=str(course.id)))

        enrollment = Enrollment.get_by_user_course(current_user.id, course.id)
        if assignment:
            submission = Submission.get_latest(current_user.id, assignment.id)
        certificate = Certificate.get_by_user_course(current_user.id, course.id)

    # 6-Module Educational Architecture (Syllabus, Practice, Build, Interview, Career, Cert)
    from models.course_modules import get_course_modules_data
    modules_data = get_course_modules_data(course.slug or slug, course.title)

    return render_template(
        "learning/course_detail.html",
        course=course,
        assignment=assignment,
        enrollment=enrollment,
        submission=submission,
        certificate=certificate,
        modules_data=modules_data
    )


# ==============================================================================
# 3. Free Course Enrolment
# ==============================================================================

@learning_bp.route("/enrol/<course_id>", methods=["POST"])
@login_required
def enrol_course(course_id):
    """
    Free Enrolment Endpoint.
    Guarantees idempotency via unique compound index (user_id, course_id).
    """
    course = Course.get_by_id(course_id)
    if not course:
        flash("Course not found.", "danger")
        return redirect(url_for("learning.courses_list"))

    existing = Enrollment.get_by_user_course(current_user.id, course.id)
    if existing:
        flash(f"You are already enrolled in {course.title}.", "info")
        return redirect(url_for("learning.course_detail", slug=course.slug))

    enrollment = Enrollment({
        "user_id": str(current_user.id),
        "course_id": str(course.id),
        "status": "enrolled",
        "created_at": datetime.now(timezone.utc)
    })
    enrollment.save()

    flash(f"🎉 Enrolment successful! Welcome to '{course.title}'. Watch the course and build your project to earn your certificate.", "success")
    return redirect(url_for("learning.course_detail", slug=course.slug))


@learning_bp.route("/progress/save", methods=["POST"])
@learning_bp.route("/save-progress", methods=["POST"])
@login_required
def save_course_progress():
    """
    Saves student lecture watch progress for resume capability
    and validates the 80% course completion gate for project certification.
    """
    data = request.get_json(silent=True) or {}
    course_id = data.get("course_id")
    if not course_id:
        return jsonify({"success": False, "error": "course_id is required"}), 400

    course = Course.get_by_id(course_id)
    if not course:
        return jsonify({"success": False, "error": "Course not found"}), 404

    # Strict server guard: Paid courses require active student unlock
    if getattr(course, "is_paid", False) and getattr(course, "price", 0) > 0:
        from services.payment_service import verify_student_unlock
        if not verify_student_unlock(current_user, "course", str(course.id)):
            return jsonify({"success": False, "error": "Premium access required"}), 403

    enrollment = Enrollment.get_by_user_course(current_user.id, course.id)
    if not enrollment:
        enrollment = Enrollment({
            "user_id": str(current_user.id),
            "course_id": str(course.id),
            "status": "in_progress",
            "created_at": datetime.now(timezone.utc)
        })

    try:
        watch_seconds = int(float(data.get("watch_seconds", 0)))
    except (ValueError, TypeError):
        watch_seconds = 0

    try:
        video_duration = int(float(data.get("video_duration", 0)))
    except (ValueError, TypeError):
        video_duration = 0

    lesson_id = str(data.get("lesson_id", "") or "").strip()
    effective_lessons = getattr(course, "effective_lessons", []) or []
    is_multi_lesson = len(getattr(course, "lessons", []) or []) > 1
    lesson_start_seconds = 0
    if lesson_id and effective_lessons:
        for les in effective_lessons:
            if str(les.get("id", "")) == lesson_id:
                try:
                    lesson_start_seconds = max(0, int(les.get("start_seconds") or 0))
                except (ValueError, TypeError):
                    lesson_start_seconds = 0
                break

    now = datetime.now(timezone.utc)
    lesson_progress = dict(getattr(enrollment, "lesson_progress", {}) or {})
    if lesson_id:
        existing_lp = dict(lesson_progress.get(lesson_id, {}) or {})
        stored_max = int(existing_lp.get("max_watch_seconds", 0) or 0)
        lp_completed = bool(existing_lp.get("completed", False))
    else:
        stored_max = int(getattr(enrollment, "max_watch_seconds", 0) or 0)
        lp_completed = bool(getattr(enrollment, "video_completed", False))

    last_ping = getattr(enrollment, "last_progress_ping", None)

    if last_ping:
        if isinstance(last_ping, str):
            try:
                last_ping = datetime.fromisoformat(last_ping.replace("Z", "+00:00"))
            except Exception:
                last_ping = None
        if last_ping and last_ping.tzinfo is None:
            last_ping = last_ping.replace(tzinfo=timezone.utc)

    # Time-dilation anti-cheat verification:
    # A student watching naturally cannot advance faster than wall-clock time * max playback rate (1.5x) + network jitter allowance
    baseline_max = max(stored_max, lesson_start_seconds)
    if last_ping and stored_max > 0:
        wall_elapsed = max(0.0, (now - last_ping).total_seconds())
        max_allowed_delta = (wall_elapsed * 1.5 * 1.25) + 5.0
    else:
        max_allowed_delta = 30.0

    if not lp_completed and watch_seconds > baseline_max + max_allowed_delta:
        logger.warning(
            f"Anti-skip clamp triggered for student {current_user.id} on course {course_id}: "
            f"attempted {watch_seconds}s, stored {baseline_max}s, allowed delta {max_allowed_delta:.1f}s"
        )
        watch_seconds = baseline_max + int(max_allowed_delta)

    if lesson_id:
        existing_lp = dict(lesson_progress.get(lesson_id, {}) or {})
        new_max = max(stored_max, max(0, watch_seconds))
        dur = video_duration if video_duration > 0 else int(existing_lp.get("video_duration", 0) or 0)
        l_pct = min(100, int(round((new_max / dur) * 100))) if dur > 0 else int(existing_lp.get("watch_percent", 0) or 0)
        l_done = bool(existing_lp.get("completed", False) or l_pct >= 80)
        lesson_progress[lesson_id] = {
            "watch_seconds": max(0, watch_seconds),
            "max_watch_seconds": new_max,
            "video_duration": dur,
            "watch_percent": l_pct,
            "completed": l_done,
        }
        enrollment.lesson_progress = lesson_progress
        enrollment.last_lesson_id = lesson_id

    if is_multi_lesson and effective_lessons:
        total_pct = 0
        for les in effective_lessons:
            lid = str(les.get("id", ""))
            total_pct += min(100, int((lesson_progress.get(lid, {}) or {}).get("watch_percent", 0) or 0))
        overall_pct = min(100, int(round(total_pct / len(effective_lessons))))
        enrollment.watch_seconds = max(0, watch_seconds)
        enrollment.max_watch_seconds = max(int(getattr(enrollment, "max_watch_seconds", 0) or 0), max(0, watch_seconds))
        if video_duration > 0:
            enrollment.video_duration = video_duration
        enrollment.watch_percent = overall_pct
        if overall_pct >= 80:
            enrollment.video_completed = True
    else:
        if watch_seconds > 0:
            enrollment.watch_seconds = watch_seconds
            enrollment.max_watch_seconds = max(int(getattr(enrollment, "max_watch_seconds", 0) or 0), watch_seconds)

        if video_duration > 0:
            enrollment.video_duration = video_duration

        if enrollment.video_duration > 0:
            pct = min(100, int(round((enrollment.max_watch_seconds / enrollment.video_duration) * 100)))
            enrollment.watch_percent = pct
            if pct >= 80:
                enrollment.video_completed = True

    enrollment.last_progress_ping = now

    if enrollment.status == "enrolled":
        enrollment.status = "in_progress"

    enrollment.save()

    return jsonify({
        "success": True,
        "watch_seconds": enrollment.watch_seconds,
        "max_watch_seconds": enrollment.max_watch_seconds,
        "video_duration": enrollment.video_duration,
        "watch_percent": enrollment.watch_percent,
        "video_completed": enrollment.video_completed,
        "lesson_progress": enrollment.lesson_progress,
        "last_lesson_id": enrollment.last_lesson_id,
        "formatted_resume_time": enrollment.formatted_resume_time
    })


# ==============================================================================
# 4. Student Hub: My Learning Dashboard
# ==============================================================================

@learning_bp.route("/my-learning")
@login_required
def my_learning():
    """
    Student's Personal Learning Command Center.
    Tracks enrolled courses, active project submissions, review feedback,
    and verified earned certificates.
    """
    try:
        enrollments = Enrollment.find_by_user(current_user.id) or []
        submissions = Submission.find_by_user(current_user.id) or []
        certificates = Certificate.find_by_user(current_user.id) or []

        # Batch lookups in memory to eliminate N+1 MongoDB queries across enrollments & submissions
        certs_by_course = {str(getattr(c, "course_id", "")): c for c in certificates}
        subs_by_asg = {}
        for sub in submissions:
            asg_key = str(getattr(sub, "assignment_id", ""))
            if asg_key and asg_key not in subs_by_asg:
                subs_by_asg[asg_key] = sub
            sub.certificate = certs_by_course.get(str(getattr(sub, "course_id", "")))

        courses_map = {str(c.id): c for c in (Course.get_published_courses() or [])}
        missing_course_ids = [
            str(getattr(enr, "course_id", ""))
            for enr in enrollments
            if getattr(enr, "course_id", None) and str(enr.course_id) not in courses_map
        ]
        if missing_course_ids:
            from models import get_db
            missing_oids = [_to_obj_id(cid) for cid in missing_course_ids if _to_obj_id(cid) is not None]
            if missing_oids:
                for doc in get_db().courses.find({"_id": {"$in": missing_oids}}):
                    c_obj = Course(doc)
                    courses_map[str(c_obj.id)] = c_obj
            extra_asgs = Assignment.get_by_courses(missing_course_ids)
            for cid, asg_obj in extra_asgs.items():
                if cid in courses_map:
                    courses_map[cid]._cached_assignment = asg_obj

        # Attach courses and assignments to enrollments without per-item round-trips
        enrolled_items = []
        for enr in enrollments:
            try:
                crs = courses_map.get(str(getattr(enr, "course_id", "")))
                if crs:
                    asg = getattr(crs, "assignment", None)
                    sub = subs_by_asg.get(str(asg.id)) if asg else None
                    cert = certs_by_course.get(str(crs.id))
                    enrolled_items.append({
                        "enrollment": enr,
                        "course": crs,
                        "assignment": asg,
                        "submission": sub,
                        "certificate": cert
                    })
            except Exception as e_item:
                logger.warning(f"Error parsing enrollment item: {e_item}")

        # Summary metrics
        total_enrolled = len(enrolled_items)
        total_completed = len([item for item in enrolled_items if getattr(item.get("enrollment"), "status", "") == "completed"])
        pending_submissions = len([s for s in submissions if getattr(s, "status", "") == Submission.STATUS_PENDING])
        total_certificates = len(certificates)

        return render_template(
            "learning/my_learning.html",
            enrolled_items=enrolled_items,
            submissions=submissions,
            certificates=certificates,
            Certificate=Certificate,
            total_enrolled=total_enrolled,
            total_completed=total_completed,
            pending_submissions=pending_submissions,
            total_certificates=total_certificates
        )
    except Exception as e:
        logger.exception(f"Unhandled error in my_learning: {e}")
        flash("Could not load your learning dashboard. Please browse available courses below.", "warning")
        return redirect(url_for("learning.courses_list"))


# ==============================================================================
# 5. Assignment Briefing Page
# ==============================================================================

@learning_bp.route("/assignment/<assignment_id>")
def assignment_detail(assignment_id):
    """
    Dedicated Assignment & Milestone Briefing.
    Displays problem statement, test cases, progressive milestone stepper,
    and requirements based on whether the step is automated or human-reviewed.
    """
    assignment = Assignment.get_by_id(assignment_id)
    if not assignment:
        flash("Milestone assignment not found.", "warning")
        return redirect(url_for("learning.courses_list"))

    course = assignment.course
    enrollment = None
    submission = None
    certificate = None
    all_milestones = []
    user_submissions = {}
    is_unlocked = True

    if course:
        all_milestones = Assignment.get_all_by_course(course.id)

    if current_user.is_authenticated and course:
        enrollment = Enrollment.get_by_user_course(current_user.id, course.id)
        submission = Submission.get_latest(current_user.id, assignment.id)
        certificate = Certificate.get_by_user_course(current_user.id, course.id)
        user_submissions = Submission.get_all_for_course(current_user.id, course.id)

        # Check progressive prerequisite lock
        step_num = getattr(assignment, "step_number", 1)
        if step_num > 1:
            is_unlocked = Submission.is_step_approved(current_user.id, course.id, step_num - 1)

    watch_pct = getattr(enrollment, "watch_percent", 0) if enrollment else 0
    is_lecture_qualified = (watch_pct >= 80) or getattr(current_user, "is_admin", False)

    return render_template(
        "learning/assignment_detail.html",
        assignment=assignment,
        course=course,
        all_milestones=all_milestones,
        user_submissions=user_submissions,
        enrollment=enrollment,
        submission=submission,
        certificate=certificate,
        is_unlocked=is_unlocked,
        is_lecture_qualified=is_lecture_qualified
    )


# ==============================================================================
# 6. Progressive Milestone Submission (Automated & Human Verified)
# ==============================================================================

@learning_bp.route("/submit/<assignment_id>", methods=["GET", "POST"])
@login_required
def submit_project(assignment_id):
    """
    Project & Milestone Submission Portal.
    - Interim Milestones: Evaluated automatically by Algorithmic or Dual-Engine AI evaluator.
    - Final Capstone: Validates GitHub repo + live deployment, strictly reviewed by human.
    """
    assignment = Assignment.get_by_id(assignment_id)
    if not assignment:
        flash("Milestone assignment not found.", "danger")
        return redirect(url_for("learning.courses_list"))

    course = assignment.course
    if not course:
        flash("Associated course not found.", "danger")
        return redirect(url_for("learning.courses_list"))

    # If this assignment is quiz-based, route to the dedicated assessment interface
    if assignment.is_quiz_based:
        return redirect(url_for("learning.quiz_assessment", assignment_id=assignment.id))

    # Auto-enrol student if they haven't enrolled yet
    enrollment = Enrollment.get_by_user_course(current_user.id, course.id)
    if not enrollment:
        enrollment = Enrollment({
            "user_id": str(current_user.id),
            "course_id": str(course.id),
            "status": "in_progress",
            "created_at": datetime.now(timezone.utc)
        })
        enrollment.save()

    # Prerequisite verification: cannot submit Milestone N without Milestone N-1 approved
    step_num = getattr(assignment, "step_number", 1)
    if step_num > 1:
        prev_approved = Submission.is_step_approved(current_user.id, course.id, step_num - 1)
        if not prev_approved:
            flash(f"🔒 Prerequisite Required: You must complete and pass Milestone {step_num - 1} before accessing Milestone {step_num}.", "warning")
            prev_asg = Assignment.get_by_course_and_step(course.id, step_num - 1)
            if prev_asg:
                return redirect(url_for("learning.assignment_detail", assignment_id=prev_asg.id))
            return redirect(url_for("learning.course_detail", slug=course.slug))

    existing_sub = Submission.get_latest(current_user.id, assignment.id)

    # If already approved
    if existing_sub and existing_sub.status == Submission.STATUS_APPROVED:
        flash(f"You have already passed Milestone {step_num}! Great job.", "success")
        next_asg = Assignment.get_by_course_and_step(course.id, step_num + 1)
        if next_asg:
            return redirect(url_for("learning.assignment_detail", assignment_id=next_asg.id))
        cert = Certificate.get_by_user_course(current_user.id, course.id)
        if cert and getattr(cert, "certificate_id", None):
            return redirect(url_for("learning.view_certificate", cert_id=cert.certificate_id))
        return redirect(url_for("learning.my_learning"))

    is_project = assignment.is_project_based
    is_capstone = assignment.is_final_capstone

    # For Final Capstone, verify 80% video lecture gate
    if is_capstone:
        watch_pct = getattr(enrollment, "watch_percent", 0)
        video_completed = getattr(enrollment, "video_completed", False) or (watch_pct >= 80)
        if not video_completed and not getattr(current_user, "is_admin", False):
            flash(f"Course Requirement: You must watch at least 80% of the course lecture video before submitting your capstone project for evaluation. Your current watch progress is {watch_pct}%.", "warning")
            return redirect(url_for("learning.course_detail", slug=course.slug))

    if request.method == "POST":
        # =====================================================================
        # PATH A: DEDICATED PROJECT-BASED ASSIGNMENT (GitHub + Live URL Review)
        # =====================================================================
        if is_project:
            title = request.form.get("title", "").strip() or assignment.title
            description = request.form.get("description", "").strip()
            github_url = request.form.get("github_url", "").strip()
            deployment_url = request.form.get("deployment_url", "").strip()
            tech_stack = request.form.get("tech_stack", "").strip()

            errors = []
            if not title:
                errors.append("Please enter a descriptive project title.")
            if not github_url:
                errors.append("Public GitHub repository URL is required.")
            elif not is_valid_github_url(github_url):
                errors.append("Please provide a valid GitHub repository URL (e.g., https://github.com/username/project-repo).")

            # Validate live deployment URL (required for all project-based assignments)
            if not deployment_url:
                errors.append("Live deployment URL (e.g. Render, Vercel, Netlify, GitHub Pages) is required for this project.")
            elif not is_valid_url(deployment_url):
                errors.append("Please provide a valid live deployment URL starting with http:// or https://")

            if not description or len(description) < 30:
                errors.append("Please provide a meaningful description of your project (at least 30 characters) explaining what you built.")

            if errors:
                for err in errors:
                    flash(err, "danger")
                return render_template(
                    "learning/submit_project.html",
                    assignment=assignment,
                    course=course,
                    submission=existing_sub,
                    form_data={
                        "title": title,
                        "description": description,
                        "github_url": github_url,
                        "deployment_url": deployment_url,
                        "tech_stack": tech_stack
                    }
                )

            # Security: enforce student ownership
            if existing_sub and str(existing_sub.user_id) != str(current_user.id):
                abort(403)

            if existing_sub:
                sub = existing_sub
                sub.title = title
                sub.description = description
                sub.github_url = github_url
                sub.deployment_url = deployment_url
                sub.tech_stack = tech_stack
                sub.evaluation_type = assignment.evaluation_type or Assignment.TYPE_PROJECT_BASED
                sub.status = Submission.STATUS_PENDING
                sub.reviewer_id = ""
                sub.review_feedback = ""
                sub.reviewed_at = None
                sub.save()
                flash("🚀 Project resubmission received! Your updated code and live deployment are now Under Review.", "success")
            else:
                sub = Submission({
                    "assignment_id": str(assignment.id),
                    "course_id": str(course.id),
                    "user_id": str(current_user.id),
                    "step_number": step_num,
                    "evaluation_type": assignment.evaluation_type or Assignment.TYPE_PROJECT_BASED,
                    "title": title,
                    "description": description,
                    "github_url": github_url,
                    "deployment_url": deployment_url,
                    "tech_stack": tech_stack,
                    "status": Submission.STATUS_PENDING,
                    "created_at": datetime.now(timezone.utc)
                })
                sub.save()
                flash("🚀 Project submitted successfully! Your submission is now Under Review by our evaluation team.", "success")

            # Asynchronously notify admin via Gmail
            try:
                from services.email_service import send_admin_assignment_notification
                send_admin_assignment_notification(current_user, course, assignment, sub)
            except Exception as e:
                logger.warning(f"Could not dispatch admin assignment notification: {e}")

            if enrollment.status == "enrolled":
                enrollment.status = "in_progress"
                enrollment.save()

            return redirect(url_for("learning.assignment_detail", assignment_id=assignment.id))

        # =====================================================================
        # PATH B: ALGORITHMIC TEST RUNNER (Automated Python Unit Tests)
        # =====================================================================
        code_snippet = request.form.get("code_snippet", "").strip()
        student_notes = request.form.get("student_notes", "").strip()

        from services.assignment_evaluator import AssignmentEvaluator
        eval_result = AssignmentEvaluator.evaluate(assignment, code_snippet, student_notes)

        # Record or update submission
        if existing_sub:
            sub = existing_sub
            sub.code_snippet = code_snippet
            sub.description = student_notes
            sub.automated_score = eval_result["score"]
            sub.automated_feedback = eval_result["feedback"]
            sub.test_results = eval_result["test_results"]
            sub.status = Submission.STATUS_APPROVED if eval_result["decision"] == "approved" else Submission.STATUS_REJECTED
            sub.reviewed_at = datetime.now(timezone.utc)
            sub.reviewer_id = "automated_engine"
            sub.save()
        else:
            sub = Submission({
                "assignment_id": str(assignment.id),
                "course_id": str(course.id),
                "user_id": str(current_user.id),
                "title": f"Milestone {step_num}: {assignment.title}",
                "code_snippet": code_snippet,
                "description": student_notes,
                "step_number": step_num,
                "evaluation_type": getattr(assignment, "evaluation_type", Assignment.TYPE_ALGORITHMIC),
                "automated_score": eval_result["score"],
                "automated_feedback": eval_result["feedback"],
                "test_results": eval_result["test_results"],
                "status": Submission.STATUS_APPROVED if eval_result["decision"] == "approved" else Submission.STATUS_REJECTED,
                "reviewed_at": datetime.now(timezone.utc),
                "reviewer_id": "automated_engine",
                "created_at": datetime.now(timezone.utc)
            })
            sub.save()

        if eval_result["decision"] == "approved":
            flash(f"🎉 Milestone {step_num} Approved! Automated Score: {eval_result['score']}%. Next step unlocked!", "success")
            next_asg = Assignment.get_by_course_and_step(course.id, step_num + 1)
            if next_asg:
                return redirect(url_for("learning.assignment_detail", assignment_id=next_asg.id))
            return redirect(url_for("learning.course_detail", slug=course.slug))
        else:
            flash(f"⚠️ Milestone {step_num} Needs Revision (Score: {eval_result['score']}%). Review the diagnostic feedback below and try again.", "warning")
            return render_template(
                "learning/submit_project.html",
                assignment=assignment,
                course=course,
                submission=sub,
                eval_result=eval_result,
                form_data={"code_snippet": code_snippet, "student_notes": student_notes}
            )

    # GET request
    form_data = {}
    if existing_sub:
        form_data = {
            "title": existing_sub.title,
            "description": existing_sub.description,
            "github_url": existing_sub.github_url,
            "deployment_url": existing_sub.deployment_url,
            "tech_stack": existing_sub.tech_stack,
            "code_snippet": getattr(existing_sub, "code_snippet", ""),
            "student_notes": existing_sub.description
        }
    elif not is_project and getattr(assignment, "starter_code", ""):
        form_data = {
            "code_snippet": getattr(assignment, "starter_code", "")
        }

    return render_template(
        "learning/submit_project.html",
        assignment=assignment,
        course=course,
        submission=existing_sub,
        form_data=form_data
    )


@learning_bp.route("/api/evaluate-milestone/<assignment_id>", methods=["POST"])
@login_required
def api_evaluate_milestone(assignment_id):
    """
    Instant in-browser algorithmic/AI evaluation for intermediate milestones.
    Returns JSON results immediately with test case breakdown.
    """
    assignment = Assignment.get_by_id(assignment_id)
    if not assignment:
        return jsonify({"status": "error", "message": "Assignment not found"}), 404

    data = request.get_json(silent=True) or request.form
    code_snippet = (data.get("code_snippet") or "").strip()
    student_notes = (data.get("student_notes") or "").strip()

    from services.assignment_evaluator import AssignmentEvaluator
    eval_result = AssignmentEvaluator.evaluate(assignment, code_snippet, student_notes)

    # Save or update submission state
    sub = Submission.get_latest(current_user.id, assignment.id) or Submission({
        "assignment_id": str(assignment.id),
        "course_id": str(assignment.course_id),
        "user_id": str(current_user.id),
        "step_number": getattr(assignment, "step_number", 1),
        "evaluation_type": getattr(assignment, "evaluation_type", "algorithmic"),
        "created_at": datetime.now(timezone.utc)
    })
    sub.title = f"Milestone {getattr(assignment, 'step_number', 1)}: {assignment.title}"
    sub.code_snippet = code_snippet
    sub.description = student_notes
    sub.automated_score = eval_result["score"]
    sub.automated_feedback = eval_result["feedback"]
    sub.test_results = eval_result["test_results"]
    sub.status = Submission.STATUS_APPROVED if eval_result["decision"] == "approved" else Submission.STATUS_REJECTED
    sub.reviewed_at = datetime.now(timezone.utc)
    sub.reviewer_id = "automated_engine"
    sub.save()

    return jsonify({
        "status": "ok",
        "decision": eval_result["decision"],
        "score": eval_result["score"],
        "feedback": eval_result["feedback"],
        "test_results": eval_result["test_results"],
        "evaluator_type": eval_result.get("evaluator_type")
    })


# ==============================================================================
# 7. Official Certificate Presentation View
# ==============================================================================

def _resolve_certificate_or_challenge(cert_id):
    """
    Resolves certificate from primary Certificate ledger or Monthly Challenge enrollments.
    """
    cert_id = cert_id.strip() if isinstance(cert_id, str) else ""
    if not cert_id:
        return None
    certificate = Certificate.get_by_cert_id(cert_id)
    if not certificate:
        certificate = Certificate.get_by_id(cert_id)
    if not certificate:
        try:
            from models.challenge import ChallengeEnrollment, MonthlyChallenge
            enrollment = ChallengeEnrollment.get_by_certificate_id(cert_id)
            if enrollment and str(getattr(enrollment, "certificate_id", "") or "").strip():
                enr_user = User.get_by_id(enrollment.user_id) if enrollment.user_id else None
                challenge = MonthlyChallenge.get_by_slug(enrollment.challenge_slug) or MonthlyChallenge.get_by_id(enrollment.challenge_id)
                certificate = Certificate.build_challenge_certificate(
                    enrollment,
                    challenge=challenge,
                    user=enr_user,
                )
        except Exception as e:
            logger.error(f"Error resolving challenge certificate {cert_id}: {e}")
    return certificate


@learning_bp.route("/certificate/<cert_id>")
def view_certificate(cert_id):
    """
    Official Certificate Presentation View.
    Allows public viewing of official verified credentials by students, recruiters, and institutions.
    One-time legal name verification and locking remains strictly restricted to the certificate owner.
    """
    certificate = _resolve_certificate_or_challenge(cert_id)
    if not certificate:
        flash("Certificate record not found.", "warning")
        return redirect(url_for("learning.courses_list"))

    # Security check for name editing capabilities: only owner or admin can edit name
    is_owner = current_user.is_authenticated and (
        str(certificate.user_id) == str(current_user.id)
        or getattr(current_user, "is_admin", False)
        or getattr(current_user, "role", "") == "admin"
    )

    student = certificate.user
    course = certificate.course
    submission = certificate.submission
    site_url = current_app.config.get("SITE_URL", "https://skillrock.in").rstrip("/")
    if request.host.startswith("localhost") or request.host.startswith("127.0.0.1"):
        verification_url = url_for("learning.verify_certificate", cert_id=certificate.certificate_id, _external=True)
    else:
        verification_url = f"{site_url}/verify/{certificate.certificate_id}"

    return render_template(
        "learning/certificate.html",
        certificate=certificate,
        student=student,
        course=course,
        submission=submission,
        verification_url=verification_url,
        is_owner=is_owner
    )


@learning_bp.route("/certificate/<cert_id>/lock-name", methods=["POST"])
@login_required
def lock_certificate_name(cert_id):
    """
    Allows a student to verify and permanently lock their official legal name
    on their certificate (one-time opportunity before download/print).
    """
    cert_id = cert_id.strip() if isinstance(cert_id, str) else ""
    certificate = Certificate.get_by_cert_id(cert_id)
    if not certificate:
        certificate = Certificate.get_by_id(cert_id)
    if not certificate:
        if request.is_json:
            return jsonify({"success": False, "error": "Certificate not found."}), 404
        flash("Certificate record not found.", "warning")
        return redirect(url_for("learning.my_learning"))

    # Security check: must be owner or admin
    if str(certificate.user_id) != str(current_user.id) and not getattr(current_user, "is_admin", False):
        if request.is_json:
            return jsonify({"success": False, "error": "Unauthorized."}), 403
        flash("Access Denied: You cannot modify another student's certificate.", "danger")
        return redirect(url_for("learning.my_learning"))

    if request.is_json:
        data = request.get_json() or {}
        new_name = data.get("legal_name", "")
    else:
        new_name = request.form.get("legal_name", "")

    success, msg = certificate.lock_legal_name(new_name)
    if not success:
        if request.is_json:
            return jsonify({"success": False, "error": msg}), 400
        flash(msg, "warning")
        return redirect(url_for("learning.view_certificate", cert_id=certificate.certificate_id))

    if request.is_json:
        return jsonify({
            "success": True,
            "message": msg,
            "updated_name": certificate.user_name,
            "verification_hash": certificate.verification_hash
        })

    flash(msg, "success")
    return redirect(url_for("learning.view_certificate", cert_id=certificate.certificate_id))


# ==============================================================================
# 8. Public Certificate Verification Endpoint
# ==============================================================================

@learning_bp.route("/verify/<cert_id>")
def verify_certificate(cert_id):
    """
    Public Certificate Verification Portal.
    Allows recruiters, colleges, and peers to verify authenticity
    without exposing confidential student credentials.
    """
    certificate = _resolve_certificate_or_challenge(cert_id)
    is_valid = certificate is not None
    return render_template(
        "verify_certificate.html",
        certificate=certificate,
        is_valid=is_valid,
        cert_id=cert_id
    )


# ==============================================================================
# 9. Quiz-Based Assessment & Evaluation Endpoints
# ==============================================================================

@learning_bp.route("/assignments/<assignment_id>/quiz", methods=["GET"])
@login_required
def quiz_assessment(assignment_id):
    """
    Dedicated Student Quiz Assessment Interface.
    Serves sanitized question payload (no answers or explanations leaked),
    handles time tracking, attempt validation, and progressive unlock gates.
    """
    assignment = Assignment.get_by_id(assignment_id)
    if not assignment:
        flash("Quiz assignment not found.", "danger")
        return redirect(url_for("learning.courses_list"))

    if not assignment.is_quiz_based:
        return redirect(url_for("learning.submit_project", assignment_id=assignment.id))

    course = assignment.course
    if not course:
        flash("Associated course not found.", "danger")
        return redirect(url_for("learning.courses_list"))

    # Auto-enrol student if needed
    enrollment = Enrollment.get_by_user_course(current_user.id, course.id)
    if not enrollment:
        enrollment = Enrollment({
            "user_id": str(current_user.id),
            "course_id": str(course.id),
            "status": "in_progress",
            "created_at": datetime.now(timezone.utc)
        })
        enrollment.save()

    # Progressive milestone unlock verification
    step_num = getattr(assignment, "step_number", 1)
    if step_num > 1:
        prev_approved = Submission.is_step_approved(current_user.id, course.id, step_num - 1)
        if not prev_approved and not getattr(current_user, "is_admin", False):
            flash(f"🔒 Prerequisite Required: You must complete and pass Milestone {step_num - 1} before taking this assessment.", "warning")
            prev_asg = Assignment.get_by_course_and_step(course.id, step_num - 1)
            if prev_asg:
                return redirect(url_for("learning.assignment_detail", assignment_id=prev_asg.id))
            return redirect(url_for("learning.course_detail", slug=course.slug))

    # For capstones, verify 80% video gate
    if assignment.is_final_capstone:
        watch_pct = getattr(enrollment, "watch_percent", 0)
        video_completed = getattr(enrollment, "video_completed", False) or (watch_pct >= 80)
        if not video_completed and not getattr(current_user, "is_admin", False):
            flash(f"Course Requirement: You must watch at least 80% of the course lecture video before attempting the final assessment. Your current watch progress is {watch_pct}%.", "warning")
            return redirect(url_for("learning.course_detail", slug=course.slug))

    # Check attempt limit
    attempts = Submission.get_user_attempts(current_user.id, assignment.id)
    max_attempts = assignment.quiz_max_attempts
    has_passed = any(a.status == Submission.STATUS_APPROVED for a in attempts)

    # If student has already passed, allow reviewing results unless retake requested
    if has_passed and request.args.get("retake") != "1":
        flash("You have already passed this quiz assessment! You can review your results below.", "success")
        return redirect(url_for("learning.quiz_result", assignment_id=assignment.id))

    if max_attempts > 0 and len(attempts) >= max_attempts and not has_passed:
        flash(f"You have reached the maximum allowed attempts ({max_attempts}) for this quiz.", "danger")
        return redirect(url_for("learning.quiz_result", assignment_id=assignment.id))

    # Sanitize payload for student client (never leak answer keys or explanations)
    sanitized_quiz = sanitize_for_student(
        assignment.quiz_data,
        shuffle_questions=assignment.quiz_shuffle_questions
    )

    attempt_number = len(attempts) + 1

    return render_template(
        "learning/quiz_assessment.html",
        assignment=assignment,
        course=course,
        enrollment=enrollment,
        sanitized_quiz=sanitized_quiz,
        attempt_number=attempt_number,
        max_attempts=max_attempts
    )


@learning_bp.route("/assignments/<assignment_id>/quiz/submit", methods=["POST"])
@login_required
def quiz_submit(assignment_id):
    """
    Evaluates submitted quiz answers, calculates score and partial credit,
    records the submission attempt, and unlocks subsequent milestones or certificate.
    """
    assignment = Assignment.get_by_id(assignment_id)
    if not assignment or not assignment.is_quiz_based:
        return jsonify({"success": False, "error": "Invalid quiz assignment."}), 400

    course = assignment.course
    if not course:
        return jsonify({"success": False, "error": "Associated course not found."}), 404

    # Extract answers from JSON or Form
    if request.is_json:
        data = request.get_json() or {}
        submitted_answers = data.get("answers", {})
        time_spent_seconds = int(data.get("time_spent_seconds", 0) or 0)
    else:
        submitted_answers = {}
        for key in request.form:
            if key.startswith("q_"):
                q_id = key[2:]
                val_list = request.form.getlist(key)
                if len(val_list) > 1:
                    submitted_answers[q_id] = val_list
                elif val_list:
                    submitted_answers[q_id] = val_list[0]
        time_spent_seconds = int(request.form.get("time_spent_seconds", 0) or 0)

    # Validate attempt limit
    attempts = Submission.get_user_attempts(current_user.id, assignment.id)
    max_attempts = assignment.quiz_max_attempts
    if max_attempts > 0 and len(attempts) >= max_attempts:
        if request.is_json:
            return jsonify({"success": False, "error": f"Maximum attempts ({max_attempts}) reached."}), 400
        flash(f"Maximum attempts ({max_attempts}) reached for this quiz.", "danger")
        return redirect(url_for("learning.quiz_result", assignment_id=assignment.id))

    # Evaluate on the server
    eval_result = evaluate_quiz_submission(
        quiz_data=assignment.quiz_data,
        submitted_answers=submitted_answers,
        passing_score=assignment.passing_score
    )

    attempt_number = len(attempts) + 1
    sub_status = eval_result["status"]

    submission = Submission({
        "assignment_id": str(assignment.id),
        "course_id": str(course.id),
        "user_id": str(current_user.id),
        "step_number": int(getattr(assignment, "step_number", 1)),
        "evaluation_type": Assignment.TYPE_QUIZ_BASED,
        "automated_score": int(eval_result["percentage"]),
        "automated_feedback": f"Scored {eval_result['marks_obtained']}/{eval_result['total_marks']} marks ({eval_result['percentage']}%).",
        "quiz_answers": submitted_answers,
        "quiz_results": eval_result,
        "attempt_number": attempt_number,
        "time_spent_seconds": time_spent_seconds,
        "status": sub_status,
        "created_at": datetime.now(timezone.utc)
    })
    submission.save()

    # If passed and capstone or quiz-based milestone, automatically issue certificate without manual review
    cert_issued = False
    if sub_status == Submission.STATUS_APPROVED:
        next_asg = Assignment.get_by_course_and_step(course.id, int(getattr(assignment, "step_number", 1)) + 1)
        if not next_asg or assignment.is_final_capstone or getattr(assignment, "is_quiz_based", False):
            cert = Certificate.issue(current_user, course, assignment, submission, bypass_video=True)
            cert_issued = bool(cert)

    if request.is_json:
        return jsonify({
            "success": True,
            "submission_id": str(submission.id),
            "percentage": eval_result["percentage"],
            "is_passed": eval_result["is_passed"],
            "status": sub_status,
            "cert_issued": cert_issued,
            "redirect_url": url_for("learning.quiz_result", assignment_id=assignment.id)
        })

    return redirect(url_for("learning.quiz_result", assignment_id=assignment.id))


@learning_bp.route("/assignments/<assignment_id>/quiz/result", methods=["GET"])
@login_required
def quiz_result(assignment_id):
    """
    Displays the student's latest quiz submission results,
    score gauge, question breakdown (if allowed), and next steps.
    """
    assignment = Assignment.get_by_id(assignment_id)
    if not assignment:
        flash("Quiz assignment not found.", "danger")
        return redirect(url_for("learning.courses_list"))

    course = assignment.course
    submission = Submission.get_latest(current_user.id, assignment.id)
    if not submission:
        flash("No submission record found for this quiz.", "warning")
        return redirect(url_for("learning.quiz_assessment", assignment_id=assignment.id))

    all_milestones = Assignment.get_all_by_course(course.id) if course else []
    certificate = Certificate.get_by_user_course(current_user.id, course.id) if course else None

    # Automatic certificate unlocking for approved quiz assessments
    if not certificate and submission and submission.status == Submission.STATUS_APPROVED and course:
        next_asg = Assignment.get_by_course_and_step(course.id, int(getattr(assignment, "step_number", 1)) + 1)
        if not next_asg or assignment.is_final_capstone or getattr(assignment, "is_quiz_based", False):
            certificate = Certificate.issue(current_user, course, assignment, submission, bypass_video=True)

    attempts = Submission.get_user_attempts(current_user.id, assignment.id)
    max_attempts = assignment.quiz_max_attempts
    attempts_remaining = max(0, max_attempts - len(attempts)) if max_attempts > 0 else 999

    return render_template(
        "learning/quiz_result.html",
        assignment=assignment,
        course=course,
        submission=submission,
        quiz_results=submission.quiz_results,
        all_milestones=all_milestones,
        certificate=certificate,
        attempts=attempts,
        attempts_remaining=attempts_remaining,
        max_attempts=max_attempts
    )


# ==============================================================================
# Standalone Career & Communication Centre Routes
# ==============================================================================

@learning_bp.route("/english-academy")
def english_academy():
    """
    SkillRock English & Communication Academy.
    10 structured lessons covering introductions, tech explanations, standup updates,
    HR interviews, group discussions, and email writing in dual English-Hindi format.
    """
    from models.course_modules import ENGLISH_ACADEMY_LESSONS
    return render_template(
        "learning/english_academy.html",
        lessons=ENGLISH_ACADEMY_LESSONS
    )


@learning_bp.route("/internships")
def internships():
    """
    SkillRock Opportunity & Internship Centre.
    Verified student internships, open-source mentorships (GSoC, LFX), and hackathons.
    """
    from models.course_modules import INTERNSHIP_OPPORTUNITIES
    return render_template(
        "learning/internships.html",
        opportunities=INTERNSHIP_OPPORTUNITIES
    )


@learning_bp.route("/career-guide")
def career_guide():
    """
    SkillRock Career & Portfolio Development Toolkit.
    ATS resume optimization, Google XYZ bullet points, and LinkedIn/GitHub checklists.
    """
    from models.course_modules import CAREER_DEVELOPMENT_RESOURCES
    return render_template(
        "learning/career_guide.html",
        resources=CAREER_DEVELOPMENT_RESOURCES
    )

