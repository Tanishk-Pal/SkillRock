"""
SkillSwap Campus — MongoDB Database & Model Layer
Provides real MongoDB collections, models, indexes, validation,
and duplicate prevention for:
- Users
- Skills
- Swap Requests
- Connections
- Sessions (with Google Calendar & Meet link info)
- Ratings
- Badges
"""

import os
import re
import uuid
import hashlib
import logging
from datetime import datetime, timezone
from bson import ObjectId
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin

logger = logging.getLogger(__name__)

# Global MongoDB Client & Database instance
_mongo_client = None
_db = None


def _is_testing_mode():
    if os.getenv("TESTING", "").strip().lower() in ("true", "1", "yes"):
        return True
    try:
        from config import Config
        if bool(getattr(Config, "TESTING", False)):
            return True
    except Exception:
        pass
    try:
        from flask import current_app, has_app_context
        if has_app_context() and bool(current_app.config.get("TESTING")):
            return True
    except Exception:
        pass
    return False


def get_db():
    """
    Initializes and returns the MongoDB database.
    When TESTING is enabled, strictly returns an isolated mongomock database.
    If MONGODB_URI is configured and reachable, connects to MongoDB.
    Otherwise, falls back to mongomock for local testing.
    """
    global _mongo_client, _db
    testing_mode = _is_testing_mode()
    if _db is not None:
        if (
            testing_mode
            and _mongo_client is not None
            and not type(_mongo_client).__module__.startswith("mongomock")
        ):
            _mongo_client = None
            _db = None
        else:
            return _db

    from config import Config
    db_name = Config.MONGODB_DB_NAME or "skillswap_campus"

    if testing_mode:
        import mongomock
        logger.info("[MONGODB TESTING] Using isolated mongomock in-memory database.")
        _mongo_client = mongomock.MongoClient()
        _db = _mongo_client[db_name]
        init_indexes(_db)
        return _db

    uri = Config.MONGODB_URI

    if uri and "YOUR_MONGODB" not in uri:
        try:
            from pymongo import MongoClient
            client = MongoClient(uri, serverSelectionTimeoutMS=8000)
            # Test connection
            client.admin.command('ping')
            _mongo_client = client
            _db = client[db_name]
            logger.info(f"[MONGODB] Connected successfully to MongoDB database: {db_name}")
            init_indexes(_db)
            return _db
        except Exception as e:
            logger.warning(f"[MONGODB WARNING] Could not connect to real MongoDB ({e}). Falling back to local mongomock instance.")

    # Fallback to mongomock for local environment or unit testing
    try:
        import mongomock
        logger.info("[MONGODB NOTICE] MONGODB_URI not set or unreachable. Using mongomock in-memory database. MANUAL CONFIGURATION REQUIRED: Set MONGODB_URI in your .env file for production persistence.")
        _mongo_client = mongomock.MongoClient()
        _db = _mongo_client[db_name]
        init_indexes(_db)
        return _db
    except ImportError:
        from pymongo import MongoClient
        _mongo_client = MongoClient("mongodb://127.0.0.1:27017/", serverSelectionTimeoutMS=2000)
        _db = _mongo_client[db_name]
        init_indexes(_db)
        return _db


def _safe_create_index(collection, keys, **kwargs):
    try:
        collection.create_index(keys, **kwargs)
    except Exception as e:
        logger.debug(f"Index creation note on {getattr(collection, 'name', collection)}: {e}")


def init_indexes(db):
    """Creates proper MongoDB indexes and enforces uniqueness."""
    # Users
    _safe_create_index(db.users, "email", unique=True)
    _safe_create_index(db.users, "google_id", sparse=True)
    _safe_create_index(db.users, [("created_at", -1)])

    # Skills
    _safe_create_index(db.skills, "name", unique=True)

    # Swap Requests
    _safe_create_index(db.swap_requests, [("sender_id", 1), ("receiver_id", 1), ("status", 1)])
    _safe_create_index(db.swap_requests, [("receiver_id", 1), ("status", 1)])
    _safe_create_index(db.swap_requests, "receiver_id")
    _safe_create_index(db.swap_requests, "sender_id")

    # Connections (unique pair of users)
    _safe_create_index(db.connections, [("user1_id", 1), ("user2_id", 1)], unique=True)

    # Sessions
    _safe_create_index(db.sessions, "connection_id")
    _safe_create_index(db.sessions, "teacher_id")
    _safe_create_index(db.sessions, "learner_id")
    _safe_create_index(db.sessions, "scheduled_date")
    _safe_create_index(db.sessions, "calendar_event_id", sparse=True)

    # Ratings (single rating per session per reviewer)
    _safe_create_index(db.ratings, [("session_id", 1), ("reviewer_id", 1)], unique=True)

    # Badges
    _safe_create_index(db.badges, "slug", unique=True)

    # Messages (direct chat)
    _safe_create_index(db.messages, [("sender_id", 1), ("receiver_id", 1), ("created_at", 1)])
    _safe_create_index(db.messages, [("receiver_id", 1), ("sender_id", 1), ("created_at", -1)])
    _safe_create_index(db.messages, [("receiver_id", 1), ("is_read", 1)])
    _safe_create_index(db.messages, [("created_at", -1)])

    # Notifications
    _safe_create_index(db.notifications, [("recipient_id", 1), ("is_read", 1), ("created_at", -1)])
    _safe_create_index(db.notifications, [("recipient_id", 1), ("created_at", -1)])

    # Tanx StudyHub (study_materials)
    _safe_create_index(db.study_materials, [("is_published", 1), ("semester", 1), ("subject_id", 1), ("created_at", -1)])
    _safe_create_index(db.study_materials, [("subject_id", 1), ("is_published", 1)])
    _safe_create_index(db.study_materials, [("material_type", 1), ("is_published", 1)])
    _safe_create_index(db.study_materials, [("uploaded_by", 1), ("created_at", -1)])
    _safe_create_index(db.study_materials, [("created_at", -1)])
    _safe_create_index(db.study_materials, [("college", 1), ("visibility", 1), ("is_published", 1)])
    _safe_create_index(db.study_materials, [("expires_at", 1)])
    _safe_create_index(db.study_materials, [("cleanup_last_error", 1)])
    _safe_create_index(db.studyhub_retention_logs, [("deleted_at", -1)])

    # Tanx Smart Storage Manager
    _safe_create_index(db.storage_academic_years, "year_id", unique=True)
    _safe_create_index(db.storage_academic_years, [("is_active", 1), ("is_archived", 1)])
    _safe_create_index(db.storage_reservations, [("status", 1), ("expires_at", 1)])
    _safe_create_index(db.storage_reservations, [("teacher_id", 1), ("status", 1)])
    _safe_create_index(db.storage_audit_logs, [("created_at", -1)])
    _safe_create_index(db.storage_audit_logs, [("event_type", 1), ("created_at", -1)])
    _safe_create_index(db.storage_teacher_quotas, "teacher_id", unique=True)
    _safe_create_index(db.storage_providers, "provider_id", unique=True)

    # Courses & Learning Platform
    _safe_create_index(db.courses, "slug", unique=True)
    _safe_create_index(db.courses, "category")
    _safe_create_index(db.courses, "is_published")
    _safe_create_index(db.courses, [("is_published", 1), ("category", 1)])

    # Assignments
    _safe_create_index(db.assignments, "course_id")
    _safe_create_index(db.assignments, [("course_id", 1), ("step_number", 1)])

    # Enrollments (unique student per course)
    _safe_create_index(db.enrollments, [("user_id", 1), ("course_id", 1)], unique=True)
    _safe_create_index(db.enrollments, "user_id")
    _safe_create_index(db.enrollments, [("user_id", 1), ("status", 1)])

    # Submissions
    _safe_create_index(db.submissions, [("user_id", 1), ("assignment_id", 1)])
    _safe_create_index(db.submissions, [("user_id", 1), ("course_id", 1), ("step_number", 1)])
    _safe_create_index(db.submissions, [("user_id", 1), ("created_at", -1)])
    _safe_create_index(db.submissions, "status")
    _safe_create_index(db.submissions, "created_at")

    # Reviews
    _safe_create_index(db.reviews, "submission_id")

    # Certificates (tamper-proof uniqueness)
    _safe_create_index(db.certificates, "certificate_id", unique=True)
    _safe_create_index(db.certificates, [("user_id", 1), ("course_id", 1)], unique=True)

    # Platform Settings
    _safe_create_index(db.platform_settings, "key", unique=True)

    # Payments & Dynamic UPI Access Control
    _safe_create_index(db.payments, "utr_number", unique=True, sparse=True)
    _safe_create_index(db.payments, "payment_id", unique=True, sparse=True)
    _safe_create_index(db.payments, "status")
    _safe_create_index(db.payments, [("user_id", 1), ("item_type", 1), ("item_id", 1)])
    _safe_create_index(db.payments, [("status", 1), ("created_at", -1)])

    # Student User Access (One authoritative access record per user per item)
    _safe_create_index(db.user_access, [("user_id", 1), ("item_type", 1), ("item_id", 1)], unique=True)
    _safe_create_index(db.user_access, [("user_id", 1), ("is_active", 1)])

    # Monthly Challenges & 100% Refund System
    _safe_create_index(db.challenges, "slug", unique=True)
    _safe_create_index(db.challenges, "is_active")
    _safe_create_index(db.challenge_enrollments, [("user_id", 1), ("challenge_id", 1)], unique=True)
    _safe_create_index(db.challenge_enrollments, "user_id")
    _safe_create_index(db.challenge_refund_claims, "enrollment_id", unique=True)
    _safe_create_index(db.challenge_refund_claims, "user_id")
    _safe_create_index(db.challenge_refund_claims, "status")
    _safe_create_index(db.challenge_submissions, [("user_id", 1), ("challenge_id", 1)])

    # College Academic Assessment System
    _safe_create_index(db.academic_subjects, "code", unique=True, sparse=True)
    _safe_create_index(db.academic_subjects, [("year", 1), ("is_active", 1)])
    _safe_create_index(db.college_assessments, "slug", unique=True)
    _safe_create_index(db.college_assessments, [("academic_year", 1), ("status", 1)])
    _safe_create_index(db.college_assessments, "subject_id")
    _safe_create_index(db.college_assessments, "teacher_id")
    _safe_create_index(db.academic_questions, [("subject_id", 1), ("question_type", 1)])
    _safe_create_index(db.college_assessment_attempts, [("user_id", 1), ("assessment_id", 1)])
    _safe_create_index(db.college_assessment_attempts, [("assessment_id", 1), ("status", 1)])


def _to_obj_id(val):
    if isinstance(val, ObjectId):
        return val
    try:
        return ObjectId(str(val))
    except Exception:
        return val


class _ModelQueryDescriptor:
    """Provides backward-compatibility shim for legacy SQLAlchemy-style .query calls."""
    def __get__(self, instance, owner):
        class _QueryShim:
            def __init__(self, model_cls):
                self.model_cls = model_cls
            def order_by(self, *args, **kwargs):
                return self
            def filter_by(self, **kwargs):
                return self
            def all(self):
                return self.model_cls.find_all()
            def first(self):
                items = self.model_cls.find_all(limit=1)
                return items[0] if items else None
            def count(self):
                return self.model_cls.count()
        return _QueryShim(owner)


# ==============================================================================
# 1. Skill & SkillItem Models
# ==============================================================================

class Skill:
    collection_name = "skills"
    query = _ModelQueryDescriptor()

    def __init__(self, data=None):
        self._data = data or {}
        self.id = str(self._data.get("_id", ""))
        self.name = self._data.get("name", "")
        self.category = self._data.get("category", "General")
        self.icon = self._data.get("icon", "code")
        self.description = self._data.get("description", "")

    def to_dict(self):
        return self._data

    @classmethod
    def get_by_id(cls, skill_id):
        db = get_db()
        doc = db[cls.collection_name].find_one({"_id": _to_obj_id(skill_id)})
        return cls(doc) if doc else None

    @classmethod
    def get_by_name(cls, name):
        if not name:
            return None
        db = get_db()
        pattern = f"^{re.escape(name.strip())}$"
        doc = db[cls.collection_name].find_one({"name": {"$regex": pattern, "$options": "i"}})
        return cls(doc) if doc else None

    @classmethod
    def create_or_get(cls, name, category="General", icon="code", description=""):
        existing = cls.get_by_name(name)
        if existing:
            return existing
        db = get_db()
        doc = {
            "name": name.strip(),
            "category": category.strip(),
            "icon": icon,
            "description": description.strip(),
            "created_at": datetime.now(timezone.utc)
        }
        res = db[cls.collection_name].insert_one(doc)
        doc["_id"] = res.inserted_id
        return cls(doc)

    @classmethod
    def create(cls, **kwargs):
        return cls.create_or_get(
            name=kwargs.get("name", ""),
            category=kwargs.get("category", "General"),
            icon=kwargs.get("icon", "code"),
            description=kwargs.get("description", "")
        )

    @classmethod
    def find_all(cls, limit=None):
        db = get_db()
        cursor = db[cls.collection_name].find().sort("name", 1)
        if limit:
            cursor = cursor.limit(limit)
        return [cls(doc) for doc in cursor]

    @classmethod
    def count(cls, query=None):
        db = get_db()
        return db[cls.collection_name].count_documents(query or {})


class SkillItem:
    """Represents a skill attached to a user's profile."""
    def __init__(self, name, category="General", proficiency="Intermediate", skill_type="teach", id=None):
        self.name = name
        self.category = category
        self.proficiency = proficiency
        self.skill_type = skill_type
        self.id = id or name

    @property
    def skill(self):
        return self

    def __repr__(self):
        return f"<SkillItem {self.name} ({self.skill_type})>"


# ==============================================================================
# 2. Badge Model
# ==============================================================================

class Badge:
    collection_name = "badges"

    STANDARD_BADGES = [
        {
            "name": "First Swap",
            "slug": "first-swap",
            "description": "Completed first skill exchange on campus",
            "icon": "zap",
            "color": "#2563EB"
        },
        {
            "name": "Knowledge Sharer",
            "slug": "knowledge-sharer",
            "description": "Taught 5 or more peer learning sessions",
            "icon": "book-open",
            "color": "#4F46E5"
        },
        {
            "name": "Fast Learner",
            "slug": "fast-learner",
            "description": "Completed 5 or more student learning sessions",
            "icon": "award",
            "color": "#10B981"
        },
        {
            "name": "Community Builder",
            "slug": "community-builder",
            "description": "Connected and swapped skills with 10+ students",
            "icon": "users",
            "color": "#8B5CF6"
        },
        {
            "name": "Skill Mentor",
            "slug": "skill-mentor",
            "description": "Reached 1000+ XP in skill exchanges",
            "icon": "crown",
            "color": "#F59E0B"
        }
    ]

    def __init__(self, data=None):
        self._data = data or {}
        self.id = str(self._data.get("_id", self._data.get("slug", "")))
        self.name = self._data.get("name", "")
        self.slug = self._data.get("slug", "")
        self.description = self._data.get("description", "")
        self.icon = self._data.get("icon", "award")
        self.color = self._data.get("color", "#2563EB")

    _badges_cache = None
    _badges_cache_time = 0

    @classmethod
    def get_by_slug(cls, slug):
        if not slug:
            return None
        all_badges = cls.get_all()
        for b in all_badges:
            if b.slug == slug:
                return b
        for b in cls.STANDARD_BADGES:
            if b["slug"] == slug:
                return cls(b)
        return None

    @classmethod
    def get_all(cls):
        import time
        now = time.time()
        if cls._badges_cache is not None and (now - cls._badges_cache_time < 60):
            return cls._badges_cache

        db = get_db()
        docs = list(db[cls.collection_name].find())
        if not docs:
            # Seed standard badges
            for b in cls.STANDARD_BADGES:
                try:
                    db[cls.collection_name].update_one({"slug": b["slug"]}, {"$set": b}, upsert=True)
                except Exception:
                    pass
            docs = list(db[cls.collection_name].find())
        result = [cls(d) for d in docs] if docs else [cls(b) for b in cls.STANDARD_BADGES]
        cls._badges_cache = result
        cls._badges_cache_time = now
        return result


# ==============================================================================
# 3. User Model (Flask-Login compatible)
# ==============================================================================

def normalize_assigned_year(val, default=""):
    """
    Normalizes a faculty/HOD assigned_year value to canonical:
      - '1', '2', '3', '4'
      - 'all'
      - default (when val is None or empty string)
      - None (when non-empty value is invalid)
    """
    if val is None:
        return default
    raw = str(val).strip().lower()
    if not raw:
        return default
    if raw in ("all", "all years", "all_years", "0"):
        return "all"
    word_map = {
        "first": "1",
        "first year": "1",
        "second": "2",
        "second year": "2",
        "third": "3",
        "third year": "3",
        "fourth": "4",
        "fourth year": "4",
    }
    if raw in word_map:
        return word_map[raw]
    m = re.match(r"^(?:year\s*)?([1-4])(?:st|nd|rd|th)?(?:\s*year)?$", raw)
    if m:
        return m.group(1)
    return None


VALID_DESIGNATIONS = ("student", "teacher", "hod", "director", "principal", "admin")
PRIVILEGED_DESIGNATIONS = ("teacher", "hod", "director", "principal", "admin")
DESIGNATION_LABELS = {
    "student": "Student",
    "teacher": "Teacher / Faculty",
    "hod": "HOD",
    "director": "Director",
    "principal": "Principal",
    "admin": "Admin",
}
VERIFICATION_STATUSES = ("unverified", "pending", "verified", "rejected")


def _slugify_institution(name):
    import re as _re
    cleaned = _re.sub(r"[^a-z0-9]+", "-", str(name or "").strip().lower()).strip("-")
    return cleaned


class User(UserMixin):
    collection_name = "users"
    query = _ModelQueryDescriptor()

    def __init__(self, data=None):
        self._data = data or {}
        self._id = self._data.get("_id")
        self.id = str(self._id) if self._id else ""
        self.email = self._data.get("email", "").lower()
        self.name = self._data.get("name", "")
        self.google_id = self._data.get("google_id")
        self.google_picture = self._data.get("google_picture", "")
        self.google_access_token = self._data.get("google_access_token")
        self.google_refresh_token = self._data.get("google_refresh_token")
        self.google_token_expiry = self._data.get("google_token_expiry")
        self.password_hash = self._data.get("password_hash")
        self.college = self._data.get("college", "")
        self.branch = self._data.get("branch", "")
        self.year = self._data.get("year", "")
        norm_assigned = normalize_assigned_year(self._data.get("assigned_year"), default="")
        self.assigned_year = norm_assigned if norm_assigned is not None else ""
        try:
            raw_sem = self._data.get("semester")
            self.semester = int(raw_sem) if raw_sem not in (None, "", 0, "0") else None
        except Exception:
            self.semester = None
        self.assigned_hod_id = str(self._data.get("assigned_hod_id", "") or "")
        self.assigned_hod_name = self._data.get("assigned_hod_name", "") or ""
        self.hod_approval_status = self._data.get("hod_approval_status", "not_submitted") or "not_submitted"
        self.hod_department = self._data.get("hod_department", "") or ""
        self.hod_college = self._data.get("hod_college", "") or ""
        self.hod_reviewed_at = self._data.get("hod_reviewed_at")
        self.hod_rejection_reason = self._data.get("hod_rejection_reason", "") or ""
        self.director_college = self._data.get("director_college", "") or ""
        self.director_approval_status = self._data.get("director_approval_status", "not_submitted") or "not_submitted"
        self.faculty_profile_completed = bool(self._data.get("faculty_profile_completed", False))
        self.faculty_requested_post = self._data.get("faculty_requested_post", "") or ""
        self.faculty_request_status = self._data.get("faculty_request_status", "not_submitted") or "not_submitted"
        self.professional_profile = dict(self._data.get("professional_profile") or {})
        self.student_profile = dict(self._data.get("student_profile") or {})
        self.teacher_profile = dict(self._data.get("teacher_profile") or {})
        self.institutional_profile = dict(self._data.get("institutional_profile") or {})
        self.bio = self._data.get("bio", "")
        self.avatar_seed = self._data.get("avatar_seed", "")
        try:
            self.xp = int(self._data.get("xp", 0) or 0)
        except Exception:
            self.xp = 0
        try:
            self.rating = float(self._data.get("rating", 0.0) or 0.0)
        except Exception:
            self.rating = 0.0
        try:
            self.rating_count = int(self._data.get("rating_count", 0) or 0)
        except Exception:
            self.rating_count = 0
        self.role = self._data.get("role", "admin" if self.email == "palt51419@gmail.com" else "student")
        self.is_banned = bool(self._data.get("is_banned", False))
        self.ban_reason = self._data.get("ban_reason", "")
        self.created_at = self._data.get("created_at") or datetime.now(timezone.utc)
        self.last_active_at = self._data.get("last_active_at") or self.created_at

    def get_id(self):
        return str(self.id)

    @property
    def is_admin(self):
        return self.role == "admin" or self.email.lower() == "palt51419@gmail.com" or bool(self._data.get("is_admin", False))

    @property
    def is_teacher(self):
        return (
            self.role in ["teacher", "hod", "admin"]
            or self.is_admin
            or self.is_hod
            or bool(self._data.get("is_teacher", False))
        )

    @property
    def is_hod(self):
        return self.role == "hod" or bool(self._data.get("is_hod", False))

    @property
    def is_principal(self):
        inst_desig = str((getattr(self, "institutional_profile", {}) or {}).get("official_designation") or "").strip().lower()
        prof_desig = str((getattr(self, "professional_profile", {}) or {}).get("designation") or "").strip().lower()
        return (
            self.role == "principal"
            or bool(self._data.get("is_principal", False))
            or (bool(self._data.get("is_director", False) or self.role == "director") and (inst_desig == "principal" or prof_desig == "principal"))
        )

    @property
    def is_director(self):
        return (
            self.role in ("director", "principal")
            or bool(self._data.get("is_director", False))
            or bool(self._data.get("is_principal", False))
        )

    @property
    def can_manage_courses(self):
        return self.is_admin or self.is_teacher or self.is_hod or self.is_director

    @property
    def effective_year_scope(self):
        """Canonical workspace Year scope: 'all' for Admins or unset/'all', else '1'..'4'."""
        if self.is_admin:
            return "all"
        norm = normalize_assigned_year(getattr(self, "assigned_year", ""), default="")
        if norm in ("1", "2", "3", "4"):
            return norm
        return "all"

    @property
    def assigned_year_label(self):
        """Human-readable label for assigned Year (empty string for unassigned students)."""
        norm = normalize_assigned_year(getattr(self, "assigned_year", ""), default="")
        if norm in ("1", "2", "3", "4"):
            return f"Year {norm}"
        if norm == "all" or self.is_teacher or self.is_hod or self.is_admin:
            return "All Years"
        return ""

    @property
    def effective_designation(self):
        """Authoritative verified designation derived from backend permissions (never trusts unverified form claims)."""
        if self.is_admin:
            return "admin"
        if self.is_principal:
            return "principal"
        if self.is_director:
            return "director"
        if self.is_hod:
            return "hod"
        if self.is_teacher:
            return "teacher"
        return "student"

    @property
    def designation_label(self):
        return DESIGNATION_LABELS.get(self.effective_designation, "Student")

    @property
    def requested_designation(self):
        prof = getattr(self, "professional_profile", {}) or {}
        req = str(prof.get("requested_designation") or self.faculty_requested_post or "").strip().lower()
        if req in VALID_DESIGNATIONS and req != self.effective_designation:
            return req
        if self.director_approval_status in ("pending", "rejected") and not self.is_director:
            return "principal" if str((getattr(self, "institutional_profile", {}) or {}).get("official_designation") or "").strip().lower() == "principal" else "director"
        return ""

    @property
    def effective_verification_status(self):
        """Canonical verification status ('verified' | 'pending' | 'rejected' | 'unverified')."""
        desig = self.effective_designation
        prof = getattr(self, "professional_profile", {}) or {}
        prof_status = str(prof.get("verification_status") or "").strip().lower()
        if desig == "admin":
            return "verified"
        if desig in ("director", "principal"):
            if self.director_approval_status == "rejected":
                return "rejected"
            if self.director_approval_status == "pending":
                return "pending"
            return "verified"
        if desig in ("hod", "teacher"):
            if prof_status in ("pending", "rejected") and self.faculty_request_status in ("pending", "rejected"):
                return prof_status
            return "verified"
        # Student
        if self.hod_approval_status == "approved":
            return "verified"
        if self.hod_approval_status == "pending":
            return "pending"
        if self.hod_approval_status == "rejected":
            return "rejected"
        if prof_status in VERIFICATION_STATUSES:
            return prof_status
        return "unverified"

    @property
    def pending_request_status(self):
        """Status of a pending/rejected elevation request when a user requests a privileged designation."""
        req = self.requested_designation
        if not req:
            return ""
        prof = getattr(self, "professional_profile", {}) or {}
        if req in ("director", "principal"):
            if self.director_approval_status in ("pending", "rejected"):
                return self.director_approval_status
        if self.faculty_request_status in ("pending", "rejected"):
            return self.faculty_request_status
        p_stat = str(prof.get("verification_status") or "").strip().lower()
        if p_stat in ("pending", "rejected"):
            return p_stat
        return ""

    def get_identity_summary(self):
        """Returns a complete, backward-compatible academic & professional identity summary."""
        desig = self.effective_designation
        req_desig = self.requested_designation
        ver_status = self.effective_verification_status
        req_status = self.pending_request_status
        prof = getattr(self, "professional_profile", {}) or {}
        stu = getattr(self, "student_profile", {}) or {}
        tch = getattr(self, "teacher_profile", {}) or {}
        inst = getattr(self, "institutional_profile", {}) or {}

        institution_name = (
            prof.get("institution_name")
            or (self.director_college if desig in ("director", "principal") else "")
            or (self.hod_college if desig in ("hod", "teacher") else "")
            or self.college
            or ""
        )
        department = (
            prof.get("department")
            or (inst.get("department") if desig in ("hod", "director", "principal") else "")
            or (tch.get("department") if desig == "teacher" else "")
            or (self.hod_department if desig in ("hod", "teacher") else "")
            or self.branch
            or ""
        )
        academic_session = prof.get("academic_session") or inst.get("academic_session") or tch.get("academic_session") or ""

        degree = stu.get("degree") or ""
        branch = stu.get("branch") or self.branch or department
        year = stu.get("year") or self.year or ""
        semester = stu.get("semester") if stu.get("semester") not in (None, "", 0) else self.semester
        admission_year = stu.get("admission_year") or None
        graduation_year = stu.get("graduation_year") or None

        faculty_position = tch.get("faculty_position") or self._data.get("teacher_title") or ("Faculty" if desig == "teacher" else "")
        subjects = list(tch.get("subjects") or [])
        teaching_years = list(tch.get("teaching_years") or [])
        if not teaching_years and desig in ("teacher", "hod") and self.assigned_year:
            teaching_years = ["1", "2", "3", "4"] if self.assigned_year == "all" else [str(self.assigned_year)]
        teaching_semesters = list(tch.get("teaching_semesters") or [])

        default_official = {
            "hod": "Head of Department",
            "director": "Director",
            "principal": "Principal",
            "admin": "Platform Administrator",
        }.get(desig, "")
        official_designation = inst.get("official_designation") or default_official
        responsibilities = inst.get("responsibilities") or ""

        def _yr_fmt(y_list):
            if not y_list:
                return ""
            clean = [str(y).strip() for y in y_list if str(y).strip()]
            if set(["1", "2", "3", "4"]).issubset(set(clean)) or "all" in clean:
                return "All Years (1st–4th)"
            ords = {"1": "1st", "2": "2nd", "3": "3rd", "4": "4th"}
            return ", ".join(f"{ords.get(y, y)} Year" for y in clean)

        teaching_years_label = _yr_fmt(teaching_years)

        # Build executive headline
        if desig == "admin":
            headline = "Platform Administrator • SkillRock"
            role_bio_default = "Platform Administrator overseeing institutional onboarding, academic governance, and system quality."
        elif desig in ("director", "principal"):
            parts = [official_designation or DESIGNATION_LABELS[desig]]
            if institution_name:
                parts.append(institution_name)
            headline = " • ".join(parts)
            role_bio_default = f"{official_designation or DESIGNATION_LABELS[desig]} leading academic excellence and institutional governance."
        elif desig == "hod":
            parts = [official_designation or "Head of Department"]
            if department:
                parts.append(department)
            if institution_name:
                parts.append(institution_name)
            headline = " • ".join(parts)
            role_bio_default = f"Head of Department leading faculty coordination, curriculum assessments, and student verification."
        elif desig == "teacher":
            parts = [faculty_position or "Faculty"]
            if department:
                parts.append(department)
            if teaching_years_label:
                parts.append(f"Teaching {teaching_years_label}")
            headline = " • ".join(parts)
            role_bio_default = "Faculty educator conducting college assessments, mentoring students, and sharing study materials."
        else:
            parts = []
            if degree:
                parts.append(degree)
            if branch:
                parts.append(branch)
            if year:
                parts.append(year)
            if semester:
                parts.append(f"Sem {semester}")
            if not parts:
                parts.append("Academic Profile Incomplete")
            headline = " • ".join(parts)
            role_bio_default = "Student passionate about learning, building projects, and exchanging skills."

        ver_labels = {
            "verified": "Verified",
            "pending": "Pending Verification",
            "rejected": "Verification Rejected",
            "unverified": "Unverified",
        }
        verified_by = prof.get("verified_by") or self.assigned_hod_name or ""
        verified_at = prof.get("verified_at") or self.hod_reviewed_at
        rejection_reason = prof.get("rejection_reason") or self.hod_rejection_reason or ""

        return {
            "designation": desig,
            "designation_label": DESIGNATION_LABELS.get(desig, "Student"),
            "requested_designation": req_desig,
            "requested_designation_label": DESIGNATION_LABELS.get(req_desig, "") if req_desig else "",
            "request_status": req_status,
            "verification_status": ver_status,
            "verification_label": ver_labels.get(ver_status, "Unverified"),
            "verified_by": verified_by,
            "verified_at": verified_at,
            "rejection_reason": rejection_reason,
            "institution_name": institution_name,
            "institution_id": prof.get("institution_id") or _slugify_institution(institution_name),
            "department": department,
            "academic_session": academic_session,
            "degree": degree,
            "branch": branch,
            "year": year,
            "semester": semester,
            "admission_year": admission_year,
            "graduation_year": graduation_year,
            "faculty_position": faculty_position,
            "subjects": subjects,
            "teaching_years": teaching_years,
            "teaching_years_label": teaching_years_label,
            "teaching_semesters": teaching_semesters,
            "official_designation": official_designation,
            "responsibilities": responsibilities,
            "headline": headline,
            "role_bio_default": role_bio_default,
        }

    @property
    def academic_headline(self):
        return self.get_identity_summary()["headline"]

    @property
    def academic_year_num(self):
        import re as _re
        m = _re.search(r"([1-4])", str(self.year or ""))
        return int(m.group(1)) if m else None

    @property
    def needs_academic_onboarding(self):
        if self.is_admin or self.is_teacher or self.is_hod or self.is_director:
            return False
        return not (
            bool(str(self.name or "").strip())
            and bool(str(self.college or "").strip())
            and bool(self.academic_year_num)
            and bool(self.semester)
            and bool(str(self.branch or "").strip())
        )

    @property
    def is_authenticated(self):
        return True

    @property
    def is_active(self):
        return not self.is_banned

    @property
    def is_anonymous(self):
        return False

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
        self._data["password_hash"] = self.password_hash

    def check_password(self, password):
        if not self.password_hash:
            return False
        return check_password_hash(self.password_hash, password)

    # 5-Tier Progression Levels
    @property
    def level_name(self):
        if self.xp < 100:
            return "Beginner"
        elif self.xp < 250:
            return "Learner"
        elif self.xp < 500:
            return "Skill Builder"
        elif self.xp < 1000:
            return "Knowledge Sharer"
        else:
            return "Skill Mentor"

    @property
    def level_tier(self):
        if self.xp < 100:
            return 1
        elif self.xp < 250:
            return 2
        elif self.xp < 500:
            return 3
        elif self.xp < 1000:
            return 4
        else:
            return 5

    @property
    def next_level_xp(self):
        if self.xp < 100:
            return 100
        elif self.xp < 250:
            return 250
        elif self.xp < 500:
            return 500
        elif self.xp < 1000:
            return 1000
        else:
            return 1000

    @property
    def level_progress_percent(self):
        if self.xp < 100:
            return max(0, min(100, int((self.xp / 100) * 100)))
        elif self.xp < 250:
            return max(0, min(100, int(((self.xp - 100) / 150) * 100)))
        elif self.xp < 500:
            return max(0, min(100, int(((self.xp - 250) / 250) * 100)))
        elif self.xp < 1000:
            return max(0, min(100, int(((self.xp - 500) / 500) * 100)))
        else:
            return 100

    @property
    def level_progress_display(self):
        if self.xp >= 1000:
            return f"{self.xp} XP • Maximum level reached"
        return f"{self.xp} / {self.next_level_xp} XP"

    @property
    def rating_display(self):
        if not self.rating_count or self.rating_count == 0:
            return "New member • No ratings yet"
        return f"★ {self.rating:.1f} ({self.rating_count} ratings)"

    @property
    def has_ratings(self):
        return bool(self.rating_count and self.rating_count > 0)

    @property
    def initials(self):
        parts = self.name.strip().split()
        if not parts:
            return "S"
        if len(parts) == 1:
            return parts[0][:2].upper()
        return (parts[0][0] + parts[-1][0]).upper()

    @property
    def avatar_url(self):
        if getattr(self, "google_picture", None):
            return self.google_picture
        safe_name = (self.name or self.email or "student").replace(" ", "_")
        seed = self.avatar_seed or safe_name
        return f"https://api.dicebear.com/7.x/notionists/svg?seed={seed}&backgroundColor=e2e8f0,cbd5e1,f1f5f9"

    # User Appearance Theme Preference ("light" or "dark")
    @property
    def theme(self):
        val = self._data.get("theme", "dark")
        return val if val in ["light", "dark"] else "dark"

    @theme.setter
    def theme(self, value):
        if value in ["light", "dark"]:
            self._data["theme"] = value

    @property
    def has_google_connected(self):
        return bool(self.google_access_token)

    # Student Study Interests (Max 3 topics for personalized e-learning recommendations)
    @property
    def interests(self):
        raw = self._data.get("interests", [])
        if isinstance(raw, list):
            return [str(x).strip() for x in raw if str(x).strip()][:3]
        elif isinstance(raw, str):
            return [s.strip() for s in raw.split(",") if s.strip()][:3]
        return []

    @interests.setter
    def interests(self, value):
        if isinstance(value, list):
            self._data["interests"] = [str(x).strip() for x in value if str(x).strip()][:3]
        elif isinstance(value, str):
            self._data["interests"] = [s.strip() for s in value.split(",") if s.strip()][:3]
        else:
            self._data["interests"] = []

    @property
    def has_interests(self):
        return len(self.interests) > 0

    def set_interests(self, interest_list):
        if not isinstance(interest_list, (list, tuple)):
            interest_list = [interest_list]
        clean = [str(x).strip() for x in interest_list if str(x).strip()][:3]
        self._data["interests"] = clean
        self.save()
        return clean

    # Skills accessors
    @property
    def teaching_skills(self):
        raw = self._data.get("teaching_skills", [])
        return [SkillItem(s["name"], s.get("category", "General"), s.get("proficiency", "Intermediate"), "teach", s.get("id")) for s in raw]

    @property
    def learning_skills(self):
        raw = self._data.get("learning_skills", [])
        return [SkillItem(s["name"], s.get("category", "General"), s.get("proficiency", "Beginner"), "learn", s.get("id")) for s in raw]

    @property
    def badges(self):
        slugs = self._data.get("badges", [])
        badge_objs = []
        for slug in slugs:
            b = Badge.get_by_slug(slug)
            if b:
                badge_objs.append(b)
        return badge_objs

    # Compatibility shim for legacy user.user_skills.filter_by(...)
    @property
    def user_skills(self):
        class _UserSkillsProxy:
            def __init__(self, user):
                self.user = user
            def filter_by(self, skill_type="teach"):
                skills = self.user.teaching_skills if skill_type == "teach" else self.user.learning_skills
                class _ListWrapper(list):
                    def all(self):
                        return list(self)
                return _ListWrapper(skills)
        return _UserSkillsProxy(self)

    # Compatibility shim for legacy user.user_badges
    @property
    def user_badges(self):
        class _BadgeProxy:
            def __init__(self, badge):
                self.badge = badge
                self.badge_id = badge.slug
        return [_BadgeProxy(b) for b in self.badges]

    def add_skill(self, name, skill_type="teach", proficiency="Intermediate"):
        """Adds a skill ensuring no duplicates."""
        field = "teaching_skills" if skill_type == "teach" else "learning_skills"
        items = list(self._data.get(field, []))
        norm_name = name.strip()
        # Check duplicate
        for item in items:
            if item["name"].lower() == norm_name.lower():
                return False
        
        # Ensure registered in global skills collection
        Skill.create_or_get(norm_name)

        items.append({
            "name": norm_name,
            "category": "General",
            "proficiency": proficiency,
            "id": norm_name
        })
        self._data[field] = items
        self.save()
        return True

    def remove_skill(self, name_or_id, skill_type="teach"):
        """Removes a skill from user profile."""
        field = "teaching_skills" if skill_type == "teach" else "learning_skills"
        items = list(self._data.get(field, []))
        norm_target = str(name_or_id).lower()
        new_items = [it for it in items if it.get("name", "").lower() != norm_target and str(it.get("id", "")).lower() != norm_target]
        if len(new_items) != len(items):
            self._data[field] = new_items
            self.save()
            return True
        return False

    def add_badge(self, badge_slug):
        """Awards a badge if not already held."""
        current_badges = list(self._data.get("badges", []))
        if badge_slug not in current_badges:
            current_badges.append(badge_slug)
            self._data["badges"] = current_badges
            self.save()
            return True
        return False

    def save(self):
        db = get_db()
        self._data["updated_at"] = datetime.now(timezone.utc)
        self._data["xp"] = int(self.xp)
        self._data["rating"] = float(self.rating)
        self._data["rating_count"] = int(self.rating_count)
        self._data["name"] = self.name
        self._data["email"] = self.email.lower()
        self._data["college"] = self.college
        self._data["branch"] = self.branch
        self._data["year"] = self.year
        norm_assigned = normalize_assigned_year(getattr(self, "assigned_year", self._data.get("assigned_year", "")), default="")
        self.assigned_year = norm_assigned if norm_assigned is not None else ""
        self._data["assigned_year"] = self.assigned_year
        self._data["semester"] = self.semester
        self._data["assigned_hod_id"] = self.assigned_hod_id
        self._data["assigned_hod_name"] = self.assigned_hod_name
        self._data["hod_approval_status"] = self.hod_approval_status
        self._data["hod_department"] = self.hod_department
        self._data["hod_college"] = self.hod_college
        self._data["is_director"] = bool(self.role in ("director", "principal") or self._data.get("is_director", False) or self._data.get("is_principal", False))
        self._data["is_principal"] = bool(self.role == "principal" or self._data.get("is_principal", False))
        self._data["director_college"] = self.director_college
        self._data["director_approval_status"] = self.director_approval_status
        self._data["faculty_profile_completed"] = self.faculty_profile_completed
        self._data["faculty_requested_post"] = self.faculty_requested_post
        self._data["faculty_request_status"] = self.faculty_request_status
        self._data["professional_profile"] = dict(getattr(self, "professional_profile", {}) or {})
        self._data["student_profile"] = dict(getattr(self, "student_profile", {}) or {})
        self._data["teacher_profile"] = dict(getattr(self, "teacher_profile", {}) or {})
        self._data["institutional_profile"] = dict(getattr(self, "institutional_profile", {}) or {})
        self._data["hod_reviewed_at"] = self.hod_reviewed_at
        self._data["hod_rejection_reason"] = self.hod_rejection_reason
        self._data["bio"] = self.bio
        self._data["avatar_seed"] = self.avatar_seed
        self._data["google_id"] = self.google_id
        self._data["google_picture"] = self.google_picture
        self._data["google_access_token"] = self.google_access_token
        self._data["google_refresh_token"] = self.google_refresh_token
        self._data["google_token_expiry"] = self.google_token_expiry
        self._data["role"] = getattr(self, "role", "student")
        self._data["is_hod"] = bool(self.role == "hod" or self._data.get("is_hod", False))
        self._data["is_teacher"] = bool(
            self.role in ["teacher", "hod", "admin"]
            or self._data.get("is_teacher", False)
            or self._data["is_hod"]
        )
        self._data["teacher_title"] = getattr(self, "teacher_title", self._data.get("teacher_title", ""))
        self._data["is_banned"] = bool(getattr(self, "is_banned", False))
        self._data["ban_reason"] = getattr(self, "ban_reason", "")
        self._data["interests"] = self.interests
        self._data["last_active_at"] = getattr(self, "last_active_at", None) or datetime.now(timezone.utc)
        if self.password_hash:
            self._data["password_hash"] = self.password_hash

        if self._id:
            db[self.collection_name].update_one({"_id": self._id}, {"$set": self._data})
            User._user_cache.pop(str(self._id), None)
        else:
            self._data["created_at"] = getattr(self, "created_at", None) or datetime.now(timezone.utc)
            res = db[self.collection_name].insert_one(self._data)
            self._id = res.inserted_id
            self.id = str(self._id)
            User._user_cache.pop(str(self.id), None)
        return self

    def touch_activity(self):
        """Updates user last_active_at timestamp (throttled to avoid redundant writes)."""
        now = datetime.now(timezone.utc)
        last = getattr(self, "last_active_at", None)
        if not last or not isinstance(last, datetime) or (now - last).total_seconds() > 900:
            self.last_active_at = now
            self._data["last_active_at"] = now
            if self._id:
                db = get_db()
                db[self.collection_name].update_one(
                    {"_id": self._id},
                    {"$set": {"last_active_at": now}}
                )

    def delete(self):
        if self._id:
            User._user_cache.pop(str(self._id), None)
            User.delete_cascading(self.id)

    @classmethod
    def delete_cascading(cls, user_id):
        """Permanently deletes a user and cascades deletion to all their relations across all 11 collections."""
        if not user_id:
            return False
        cls._user_cache.pop(str(user_id), None)
        db = get_db()
        uid = str(user_id)
        oid = _to_obj_id(uid)
        user_query = {"$or": [{"user_id": uid}, {"user_id": oid}]}

        # 1. Delete user document
        db[cls.collection_name].delete_many({"$or": [{"_id": oid}, {"_id": uid}]})
        # 2. Delete campus exchange relations
        db.connections.delete_many({"$or": [{"user1_id": uid}, {"user2_id": uid}]})
        db.swap_requests.delete_many({"$or": [{"sender_id": uid}, {"receiver_id": uid}]})
        db.messages.delete_many({"$or": [{"sender_id": uid}, {"receiver_id": uid}]})
        db.sessions.delete_many({"$or": [{"teacher_id": uid}, {"learner_id": uid}]})
        db.ratings.delete_many({"$or": [{"reviewer_id": uid}, {"reviewee_id": uid}]})
        db.skills.delete_many({"user_id": uid})
        # 3. Delete learning platform records (reviews, submissions, enrollments, certificates)
        subs = list(db.submissions.find(user_query, {"_id": 1}))
        if subs:
            sub_ids = [s["_id"] for s in subs] + [str(s["_id"]) for s in subs]
            db.reviews.delete_many({"submission_id": {"$in": sub_ids}})
        db.submissions.delete_many(user_query)
        db.enrollments.delete_many(user_query)
        db.certificates.delete_many(user_query)
        return True

    _user_cache = {}
    _user_cache_ttl = 30  # seconds
    _auth_teachers_cache = None
    _auth_teachers_cache_time = 0.0
    _auth_teachers_cache_ttl = 60  # seconds

    @classmethod
    def invalidate_auth_teachers_cache(cls):
        cls._auth_teachers_cache = None
        cls._auth_teachers_cache_time = 0.0

    @classmethod
    def _get_auth_teachers_map(cls, db):
        """O(1) in-memory hash map of authorized_teachers keyed by lowercase email."""
        import time
        now = time.time()
        if cls._auth_teachers_cache is not None and (now - cls._auth_teachers_cache_time < cls._auth_teachers_cache_ttl):
            return cls._auth_teachers_cache
        docs = list(db.authorized_teachers.find({}))
        mapping = {}
        for d in docs:
            em = (d.get("email") or "").strip().lower()
            if em:
                mapping[em] = d
        cls._auth_teachers_cache = mapping
        cls._auth_teachers_cache_time = now
        return mapping

    @classmethod
    def create(cls, **kwargs):
        user = cls(kwargs)
        user.save()
        return user

    @classmethod
    def _sync_authorized_faculty_doc(cls, db, doc):
        """Auto-promotes a pre-authorized Teacher or HOD record using an O(1) cached map."""
        if not doc or doc.get("role") == "admin":
            return doc
        email_low = (doc.get("email") or "").strip().lower()
        if not email_low:
            return doc
        auth_t = cls._get_auth_teachers_map(db).get(email_low)
        if not auth_t:
            return doc
        is_hod_auth = bool(auth_t.get("is_hod")) or ("hod" in str(auth_t.get("title") or "").lower())
        auth_year = normalize_assigned_year(auth_t.get("assigned_year"), default="")
        if auth_year is None:
            auth_year = ""
        needs_sync = (
            (not doc.get("is_teacher"))
            or (is_hod_auth and not doc.get("is_hod"))
            or ("is_hod" in auth_t and not is_hod_auth and bool(doc.get("is_hod")))
            or (bool(auth_year) and doc.get("assigned_year") != auth_year)
        )
        if not needs_sync:
            return doc
        updates = {
            "role": "hod" if is_hod_auth else "teacher",
            "is_teacher": True,
            "is_hod": is_hod_auth,
        }
        if auth_year:
            updates["assigned_year"] = auth_year
        if auth_t.get("title"):
            updates["teacher_title"] = auth_t.get("title")
        if auth_t.get("hod_department"):
            updates["hod_department"] = auth_t.get("hod_department")
        if auth_t.get("hod_college"):
            updates["hod_college"] = auth_t.get("hod_college")
        doc.update(updates)
        if doc.get("_id"):
            db[cls.collection_name].update_one({"_id": doc["_id"]}, {"$set": updates})
            cls._user_cache.pop(str(doc["_id"]), None)
        return doc

    @classmethod
    def get_by_id(cls, user_id):
        if not user_id:
            return None
        import time
        now = time.time()
        uid_str = str(user_id)
        cached = cls._user_cache.get(uid_str)
        if cached and (now - cached[0] < cls._user_cache_ttl):
            return cached[1]

        db = get_db()
        doc = db[cls.collection_name].find_one({"_id": _to_obj_id(user_id)})
        doc = cls._sync_authorized_faculty_doc(db, doc)
        user_obj = cls(doc) if doc else None
        if user_obj:
            cls._user_cache[uid_str] = (now, user_obj)
            if len(cls._user_cache) > 200:
                cls._user_cache.clear()
        return user_obj

    @classmethod
    def get_by_ids(cls, user_ids, projection=None):
        """Batch-fetches users by IDs (supports ObjectId and string IDs) keyed by str(_id)."""
        if not user_ids:
            return {}
        lookup_ids = []
        seen = set()
        for uid in user_ids:
            if not uid:
                continue
            uid_str = str(uid).strip()
            if not uid_str:
                continue
            oid = _to_obj_id(uid_str)
            if oid is not None and oid not in seen:
                seen.add(oid)
                lookup_ids.append(oid)
            if uid_str not in seen:
                seen.add(uid_str)
                lookup_ids.append(uid_str)
        if not lookup_ids:
            return {}
        db = get_db()
        docs = db[cls.collection_name].find({"_id": {"$in": lookup_ids}}, projection)
        return {str(doc["_id"]): cls(doc) for doc in docs if doc.get("_id") is not None}

    @classmethod
    def get_by_email(cls, email):
        if not email:
            return None
        db = get_db()
        norm_email = email.strip().lower()
        doc = db[cls.collection_name].find_one({"email": norm_email})
        if not doc:
            return None
        doc = cls._sync_authorized_faculty_doc(db, doc)
        return cls(doc)

    @classmethod
    def get_by_google_id(cls, google_id):
        if not google_id:
            return None
        db = get_db()
        doc = db[cls.collection_name].find_one({"google_id": google_id})
        doc = cls._sync_authorized_faculty_doc(db, doc)
        return cls(doc) if doc else None

    @classmethod
    def find_all(cls, query=None, limit=None, projection=None, sort=None):
        db = get_db()
        sort_spec = sort if sort is not None else [("created_at", -1)]
        cursor = db[cls.collection_name].find(query or {}, projection)
        if sort_spec:
            cursor = cursor.sort(sort_spec)
        if limit:
            cursor = cursor.limit(limit)
        return [cls(doc) for doc in cursor]

    @classmethod
    def count(cls, query=None):
        db = get_db()
        return db[cls.collection_name].count_documents(query or {})


# ==============================================================================
# 4. SwapRequest Model
# ==============================================================================

class SwapRequest:
    collection_name = "swap_requests"

    def __init__(self, data=None):
        self._data = data or {}
        self._id = self._data.get("_id")
        self.id = str(self._id) if self._id else ""
        self.sender_id = str(self._data.get("sender_id", ""))
        self.receiver_id = str(self._data.get("receiver_id", ""))
        self.teach_skill_name = self._data.get("teach_skill_name", "")
        self.learn_skill_name = self._data.get("learn_skill_name", "")
        self.message = self._data.get("message", "")
        self.status = self._data.get("status", "pending")
        self.xp_awarded = bool(self._data.get("xp_awarded", False))
        self.created_at = self._data.get("created_at") or datetime.now(timezone.utc)

    @property
    def sender(self):
        return User.get_by_id(self.sender_id)

    @property
    def receiver(self):
        return User.get_by_id(self.receiver_id)

    @property
    def teach_skill(self):
        return SkillItem(self.teach_skill_name)

    @property
    def learn_skill(self):
        return SkillItem(self.learn_skill_name)

    @property
    def status_label(self):
        labels = {
            "pending": "Waiting",
            "accepted": "Accepted",
            "rejected": "Declined",
            "declined": "Declined",
            "cancelled": "Cancelled"
        }
        return labels.get(self.status, self.status.capitalize())

    def save(self):
        db = get_db()
        self._data["sender_id"] = str(self.sender_id)
        self._data["receiver_id"] = str(self.receiver_id)
        self._data["teach_skill_name"] = self.teach_skill_name
        self._data["learn_skill_name"] = self.learn_skill_name
        self._data["message"] = self.message
        self._data["status"] = self.status
        self._data["xp_awarded"] = bool(self.xp_awarded)
        self._data["updated_at"] = datetime.now(timezone.utc)

        if self._id:
            db[self.collection_name].update_one({"_id": self._id}, {"$set": self._data})
        else:
            self._data["created_at"] = datetime.now(timezone.utc)
            res = db[self.collection_name].insert_one(self._data)
            self._id = res.inserted_id
            self.id = str(self._id)
        return self

    def delete(self):
        if self._id:
            db = get_db()
            db[self.collection_name].delete_one({"_id": self._id})

    @classmethod
    def create(cls, **kwargs):
        req = cls(kwargs)
        req.save()
        return req

    @classmethod
    def get_by_id(cls, req_id):
        db = get_db()
        doc = db[cls.collection_name].find_one({"_id": _to_obj_id(req_id)})
        return cls(doc) if doc else None

    @classmethod
    def find_by_receiver(cls, receiver_id):
        db = get_db()
        docs = db[cls.collection_name].find({"receiver_id": str(receiver_id)}).sort("created_at", -1)
        return [cls(d) for d in docs]

    @classmethod
    def find_by_sender(cls, sender_id):
        db = get_db()
        docs = db[cls.collection_name].find({"sender_id": str(sender_id)}).sort("created_at", -1)
        return [cls(d) for d in docs]

    @classmethod
    def find_pending_between(cls, sender_id, receiver_id):
        db = get_db()
        doc = db[cls.collection_name].find_one({
            "sender_id": str(sender_id),
            "receiver_id": str(receiver_id),
            "status": "pending"
        })
        return cls(doc) if doc else None

    @classmethod
    def count(cls, query=None):
        db = get_db()
        return db[cls.collection_name].count_documents(query or {})


# ==============================================================================
# 5. Connection Model
# ==============================================================================

class Connection:
    collection_name = "connections"

    def __init__(self, data=None):
        self._data = data or {}
        self._id = self._data.get("_id")
        self.id = str(self._id) if self._id else ""
        self.user1_id = str(self._data.get("user1_id", ""))
        self.user2_id = str(self._data.get("user2_id", ""))
        self.swap_request_id = str(self._data.get("swap_request_id", ""))
        self.created_at = self._data.get("created_at") or datetime.now(timezone.utc)

    @property
    def user1(self):
        return User.get_by_id(self.user1_id)

    @property
    def user2(self):
        return User.get_by_id(self.user2_id)

    @property
    def swap_request(self):
        return SwapRequest.get_by_id(self.swap_request_id) if self.swap_request_id else None

    def get_other_user(self, current_user_id):
        return self.get_partner(current_user_id)

    def get_partner(self, current_user_id):
        curr_str = str(current_user_id)
        if self.user1_id == curr_str:
            return User.get_by_id(self.user2_id)
        return User.get_by_id(self.user1_id)

    @property
    def sessions(self):
        class _SessionCountProxy:
            def __init__(self, conn_id):
                self.conn_id = conn_id
            def count(self):
                db = get_db()
                return db["sessions"].count_documents({"connection_id": str(self.conn_id)})
            def all(self):
                db = get_db()
                docs = db["sessions"].find({"connection_id": str(self.conn_id)}).sort("scheduled_date", -1)
                return [Session(d) for d in docs]
        return _SessionCountProxy(self.id)

    def save(self):
        db = get_db()
        # Canonical order: user1_id < user2_id to prevent duplicates
        u1, u2 = sorted([str(self.user1_id), str(self.user2_id)])
        self.user1_id = u1
        self.user2_id = u2
        self._data["user1_id"] = u1
        self._data["user2_id"] = u2
        self._data["swap_request_id"] = str(self.swap_request_id)

        if self._id:
            db[self.collection_name].update_one({"_id": self._id}, {"$set": self._data})
        else:
            self._data["created_at"] = datetime.now(timezone.utc)
            res = db[self.collection_name].insert_one(self._data)
            self._id = res.inserted_id
            self.id = str(self._id)
        return self

    def delete(self):
        if self._id:
            db = get_db()
            db[self.collection_name].delete_one({"_id": self._id})

    @classmethod
    def create(cls, **kwargs):
        conn = cls(kwargs)
        conn.save()
        return conn

    @classmethod
    def get_by_id(cls, conn_id):
        db = get_db()
        doc = db[cls.collection_name].find_one({"_id": _to_obj_id(conn_id)})
        return cls(doc) if doc else None

    @classmethod
    def find_between(cls, user_a_id, user_b_id):
        u_a = str(user_a_id)
        u_b = str(user_b_id)
        u1, u2 = sorted([u_a, u_b])
        db = get_db()
        doc = db[cls.collection_name].find_one({
            "$or": [
                {"user1_id": u1, "user2_id": u2},
                {"user1_id": u_a, "user2_id": u_b},
                {"user1_id": u_b, "user2_id": u_a}
            ]
        })
        return cls(doc) if doc else None

    @classmethod
    def find_by_user(cls, user_id):
        u_str = str(user_id)
        db = get_db()
        docs = db[cls.collection_name].find({
            "$or": [{"user1_id": u_str}, {"user2_id": u_str}]
        }).sort("created_at", -1)
        return [cls(d) for d in docs]

    @classmethod
    def count(cls, query=None):
        db = get_db()
        return db[cls.collection_name].count_documents(query or {})


# ==============================================================================
# 6. Session Model
# ==============================================================================

class Session:
    collection_name = "sessions"

    def __init__(self, data=None):
        self._data = data or {}
        self._id = self._data.get("_id")
        self.id = str(self._id) if self._id else ""
        self.connection_id = str(self._data.get("connection_id", ""))
        self.teacher_id = str(self._data.get("teacher_id", ""))
        self.learner_id = str(self._data.get("learner_id", ""))
        self.skill_name = self._data.get("skill_name", "")
        self.title = self._data.get("title", "")
        self.notes = self._data.get("notes", "")
        self.scheduled_date = self._data.get("scheduled_date", "")
        self.scheduled_time = self._data.get("scheduled_time", "")
        self.duration_minutes = int(self._data.get("duration_minutes", 60))
        self.status = self._data.get("status", "scheduled")
        self.meeting_link = self._data.get("meeting_link", "")
        self.calendar_event_id = self._data.get("calendar_event_id", "")
        self.calendar_event_data = self._data.get("calendar_event_data", {})
        self.xp_awarded = bool(self._data.get("xp_awarded", False))
        self.created_at = self._data.get("created_at") or datetime.now(timezone.utc)
        self.completed_at = self._data.get("completed_at")

    @property
    def teacher(self):
        return User.get_by_id(self.teacher_id)

    @property
    def learner(self):
        return User.get_by_id(self.learner_id)

    @property
    def skill(self):
        return SkillItem(self.skill_name)

    @property
    def rating(self):
        db = get_db()
        doc = db["ratings"].find_one({"session_id": str(self.id)})
        return Rating(doc) if doc else None

    @property
    def connection(self):
        return Connection.get_by_id(self.connection_id) if self.connection_id else None

    def get_other_user(self, current_user_id):
        curr_str = str(current_user_id)
        if self.teacher_id == curr_str:
            return self.learner
        return self.teacher

    def save(self):
        db = get_db()
        self._data["connection_id"] = str(self.connection_id)
        self._data["teacher_id"] = str(self.teacher_id)
        self._data["learner_id"] = str(self.learner_id)
        self._data["skill_name"] = self.skill_name
        self._data["title"] = self.title
        self._data["notes"] = self.notes
        self._data["scheduled_date"] = self.scheduled_date
        self._data["scheduled_time"] = self.scheduled_time
        self._data["duration_minutes"] = int(self.duration_minutes)
        self._data["status"] = self.status
        self._data["meeting_link"] = self.meeting_link
        self._data["calendar_event_id"] = self.calendar_event_id
        self._data["calendar_event_data"] = self.calendar_event_data
        self._data["xp_awarded"] = bool(self.xp_awarded)
        if self.completed_at:
            self._data["completed_at"] = self.completed_at

        if self._id:
            db[self.collection_name].update_one({"_id": self._id}, {"$set": self._data})
        else:
            self._data["created_at"] = datetime.now(timezone.utc)
            res = db[self.collection_name].insert_one(self._data)
            self._id = res.inserted_id
            self.id = str(self._id)
        return self

    def delete(self):
        if self._id:
            db = get_db()
            db[self.collection_name].delete_one({"_id": self._id})

    @classmethod
    def create(cls, **kwargs):
        sess = cls(kwargs)
        sess.save()
        return sess

    @classmethod
    def get_by_id(cls, sess_id):
        db = get_db()
        doc = db[cls.collection_name].find_one({"_id": _to_obj_id(sess_id)})
        return cls(doc) if doc else None

    @classmethod
    def find_upcoming_for_user(cls, user_id, limit=3):
        u_str = str(user_id)
        db = get_db()
        docs = db[cls.collection_name].find({
            "$or": [{"teacher_id": u_str}, {"learner_id": u_str}],
            "status": "scheduled"
        }).sort([("scheduled_date", 1), ("scheduled_time", 1)]).limit(limit)
        return [cls(d) for d in docs]

    @classmethod
    def find_by_user(cls, user_id, status=None):
        u_str = str(user_id)
        query = {"$or": [{"teacher_id": u_str}, {"learner_id": u_str}]}
        if status:
            if isinstance(status, list):
                query["status"] = {"$in": status}
            else:
                query["status"] = status
        db = get_db()
        sort_order = [("scheduled_date", 1), ("scheduled_time", 1)] if status == "scheduled" else [("scheduled_date", -1)]
        docs = db[cls.collection_name].find(query).sort(sort_order)
        return [cls(d) for d in docs]

    @classmethod
    def count(cls, query=None):
        db = get_db()
        return db[cls.collection_name].count_documents(query or {})


# ==============================================================================
# 7. Rating Model
# ==============================================================================

class Rating:
    collection_name = "ratings"

    def __init__(self, data=None):
        self._data = data or {}
        self._id = self._data.get("_id")
        self.id = str(self._id) if self._id else ""
        self.session_id = str(self._data.get("session_id", ""))
        self.reviewer_id = str(self._data.get("reviewer_id", ""))
        self.reviewee_id = str(self._data.get("reviewee_id", ""))
        self.score = int(self._data.get("score", 5))
        self.feedback = self._data.get("feedback", "")
        self.xp_awarded = bool(self._data.get("xp_awarded", False))
        self.created_at = self._data.get("created_at") or datetime.now(timezone.utc)

    @property
    def reviewer(self):
        return User.get_by_id(self.reviewer_id)

    @property
    def reviewee(self):
        return User.get_by_id(self.reviewee_id)

    @property
    def session(self):
        return Session.get_by_id(self.session_id)

    def save(self):
        db = get_db()
        self._data["session_id"] = str(self.session_id)
        self._data["reviewer_id"] = str(self.reviewer_id)
        self._data["reviewee_id"] = str(self.reviewee_id)
        self._data["score"] = int(self.score)
        self._data["feedback"] = self.feedback
        self._data["xp_awarded"] = bool(self.xp_awarded)

        if self._id:
            db[self.collection_name].update_one({"_id": self._id}, {"$set": self._data})
        else:
            self._data["created_at"] = datetime.now(timezone.utc)
            res = db[self.collection_name].insert_one(self._data)
            self._id = res.inserted_id
            self.id = str(self._id)
        return self

    @classmethod
    def create(cls, **kwargs):
        rating = cls(kwargs)
        rating.save()
        return rating

    @classmethod
    def get_by_id(cls, rating_id):
        db = get_db()
        doc = db[cls.collection_name].find_one({"_id": _to_obj_id(rating_id)})
        return cls(doc) if doc else None

    @classmethod
    def find_by_session_and_reviewer(cls, session_id, reviewer_id):
        db = get_db()
        doc = db[cls.collection_name].find_one({
            "session_id": str(session_id),
            "reviewer_id": str(reviewer_id)
        })
        return cls(doc) if doc else None

    @classmethod
    def find_by_reviewee(cls, reviewee_id):
        db = get_db()
        docs = db[cls.collection_name].find({"reviewee_id": str(reviewee_id)}).sort("created_at", -1)
        return [cls(d) for d in docs]

    @classmethod
    def count(cls, query=None):
        db = get_db()
        return db[cls.collection_name].count_documents(query or {})


# ==============================================================================
# 8. Message Model (Direct Chat between Connections)
# ==============================================================================

class Message:
    collection_name = "messages"
    query = _ModelQueryDescriptor()

    def __init__(self, data=None):
        self._data = data or {}
        self._id = self._data.get("_id")
        self.id = str(self._id) if self._id else ""
        self.sender_id = str(self._data.get("sender_id", ""))
        self.receiver_id = str(self._data.get("receiver_id", ""))
        self.text = self._data.get("text", "")
        self.is_read = bool(self._data.get("is_read", False))
        self.is_edited = bool(self._data.get("is_edited", False))
        self.created_at = self._data.get("created_at") or datetime.now(timezone.utc)

    @property
    def sender(self):
        return User.get_by_id(self.sender_id)

    @property
    def receiver(self):
        return User.get_by_id(self.receiver_id)

    def to_dict(self):
        created_str = ""
        iso_str = ""
        if isinstance(self.created_at, datetime):
            if self.created_at.tzinfo is None:
                iso_str = self.created_at.replace(tzinfo=timezone.utc).isoformat()
            else:
                iso_str = self.created_at.isoformat()
            created_str = self.created_at.strftime("%I:%M %p")
        elif self.created_at:
            created_str = str(self.created_at)
            iso_str = str(self.created_at)
        return {
            "id": str(self.id),
            "sender_id": str(self.sender_id),
            "receiver_id": str(self.receiver_id),
            "text": self.text,
            "is_read": self.is_read,
            "is_edited": bool(self.is_edited),
            "created_at": created_str,
            "timestamp": iso_str
        }

    @classmethod
    def get_by_id(cls, message_id):
        if not message_id:
            return None
        db = get_db()
        doc = None
        try:
            from bson import ObjectId
            doc = db[cls.collection_name].find_one({"_id": ObjectId(str(message_id))})
        except Exception:
            pass
        if not doc:
            doc = db[cls.collection_name].find_one({"_id": str(message_id)})
        return cls(doc) if doc else None

    @classmethod
    def edit_message(cls, message_id, user_id, new_text):
        clean_text = str(new_text or "").strip()
        if not clean_text or not message_id or not user_id:
            return None
        db = get_db()
        msg = cls.get_by_id(message_id)
        if not msg:
            return None
        if str(msg.sender_id) != str(user_id):
            return None
        
        update_data = {
            "text": clean_text,
            "is_edited": True,
            "updated_at": datetime.now(timezone.utc)
        }
        try:
            from bson import ObjectId
            db[cls.collection_name].update_one(
                {"_id": ObjectId(str(message_id))},
                {"$set": update_data}
            )
        except Exception:
            db[cls.collection_name].update_one(
                {"_id": str(message_id)},
                {"$set": update_data}
            )
        return cls.get_by_id(message_id)

    @classmethod
    def delete_message(cls, message_id, user_id):
        if not message_id or not user_id:
            return False
        db = get_db()
        msg = cls.get_by_id(message_id)
        if not msg:
            return False
        if str(msg.sender_id) != str(user_id):
            return False
        
        try:
            from bson import ObjectId
            res = db[cls.collection_name].delete_one({"_id": ObjectId(str(message_id))})
            return res.deleted_count > 0
        except Exception:
            res = db[cls.collection_name].delete_one({"_id": str(message_id)})
            return res.deleted_count > 0

    @classmethod
    def send(cls, sender_id, receiver_id, text):
        clean_text = str(text or "").strip()
        if not clean_text or not sender_id or not receiver_id:
            return None
        db = get_db()
        now = datetime.now(timezone.utc)
        doc = {
            "sender_id": str(sender_id),
            "receiver_id": str(receiver_id),
            "text": clean_text,
            "is_read": False,
            "created_at": now
        }
        res = db[cls.collection_name].insert_one(doc)
        doc["_id"] = res.inserted_id
        return cls(doc)

    @classmethod
    def get_conversation(cls, user1_id, user2_id, limit=200):
        db = get_db()
        u1 = str(user1_id)
        u2 = str(user2_id)
        query = {
            "$or": [
                {"sender_id": u1, "receiver_id": u2},
                {"sender_id": u2, "receiver_id": u1}
            ]
        }
        cursor = db[cls.collection_name].find(query).sort("created_at", -1)
        if limit:
            cursor = cursor.limit(int(limit))
        docs = list(cursor)
        docs.reverse()
        return [cls(d) for d in docs]

    @classmethod
    def mark_conversation_as_read(cls, current_user_id, partner_id):
        db = get_db()
        db[cls.collection_name].update_many(
            {"sender_id": str(partner_id), "receiver_id": str(current_user_id), "is_read": False},
            {"$set": {"is_read": True}}
        )

    @classmethod
    def count(cls, query=None):
        db = get_db()
        return db[cls.collection_name].count_documents(query or {})

    @classmethod
    def count_unread(cls, user_id):
        db = get_db()
        return db[cls.collection_name].count_documents({"receiver_id": str(user_id), "is_read": False})

    @classmethod
    def get_latest_message(cls, user1_id, user2_id):
        db = get_db()
        u1 = str(user1_id)
        u2 = str(user2_id)
        doc = db[cls.collection_name].find_one(
            {"$or": [
                {"sender_id": u1, "receiver_id": u2},
                {"sender_id": u2, "receiver_id": u1}
            ]},
            sort=[("created_at", -1)]
        )
        return cls(doc) if doc else None


# ==============================================================================
# 8.5. Notification Model (Instagram / Campus Activity Feed)
# ==============================================================================

class Notification:
    collection_name = "notifications"
    query = _ModelQueryDescriptor()

    def __init__(self, data=None):
        self._data = data or {}
        self._id = self._data.get("_id")
        self.id = str(self._id) if self._id else ""
        self.recipient_id = str(self._data.get("recipient_id", ""))
        self.sender_id = str(self._data.get("sender_id", ""))
        self.type = self._data.get("type", "follow_request")  # follow_request, follow_accept, connection_new, message, system
        self.title = self._data.get("title", "New Notification")
        self.message = self._data.get("message", "")
        self.link = self._data.get("link", "/discover?tab=requests")
        self.is_read = bool(self._data.get("is_read", False))
        self.created_at = self._data.get("created_at") or datetime.now(timezone.utc)

    @property
    def sender(self):
        if self.sender_id:
            return User.get_by_id(self.sender_id)
        return None

    @property
    def recipient(self):
        if self.recipient_id:
            return User.get_by_id(self.recipient_id)
        return None

    def time_ago(self):
        try:
            now = datetime.now(timezone.utc)
            dt = self.created_at
            if dt is None:
                return "just now"
            if isinstance(dt, str):
                return dt
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            diff = now - dt
            sec = int(diff.total_seconds())
            if sec < 60:
                return "just now"
            elif sec < 3600:
                return f"{sec // 60}m ago"
            elif sec < 86400:
                return f"{sec // 3600}h ago"
            elif sec < 604800:
                return f"{sec // 86400}d ago"
            else:
                return dt.strftime("%b %d")
        except Exception:
            return "recently"

    def to_dict(self):
        s_name = "Campus Student"
        s_avatar = "/static/img/default-avatar.svg"
        sender_obj = self.sender
        if sender_obj:
            s_name = sender_obj.name
            s_avatar = sender_obj.avatar_url

        return {
            "id": self.id,
            "recipient_id": self.recipient_id,
            "sender_id": self.sender_id,
            "sender_name": s_name,
            "sender_avatar": s_avatar,
            "type": self.type,
            "title": self.title,
            "message": self.message,
            "link": self.link,
            "is_read": self.is_read,
            "time_ago": self.time_ago(),
            "created_at": self.created_at.isoformat() if isinstance(self.created_at, datetime) else str(self.created_at)
        }

    @classmethod
    def serialize_batch(cls, notifications):
        """Serializes a list of notifications using a single batched user lookup for sender metadata."""
        if not notifications:
            return []
        sender_ids = {str(n.sender_id) for n in notifications if getattr(n, "sender_id", None)}
        sender_map = {}
        if sender_ids:
            obj_ids = [_to_obj_id(sid) for sid in sender_ids]
            db = get_db()
            user_docs = db.users.find(
                {"_id": {"$in": [oid for oid in obj_ids if oid is not None]}},
                {"name": 1, "avatar_seed": 1, "google_picture": 1}
            )
            for udoc in user_docs:
                uobj = User(udoc)
                sender_map[str(udoc["_id"])] = (uobj.name, uobj.avatar_url)

        serialized = []
        for n in notifications:
            s_name, s_avatar = sender_map.get(
                str(n.sender_id),
                ("Campus Student", "/static/img/default-avatar.svg")
            )
            serialized.append({
                "id": n.id,
                "recipient_id": n.recipient_id,
                "sender_id": n.sender_id,
                "sender_name": s_name,
                "sender_avatar": s_avatar,
                "type": n.type,
                "title": n.title,
                "message": n.message,
                "link": n.link,
                "is_read": n.is_read,
                "time_ago": n.time_ago(),
                "created_at": n.created_at.isoformat() if isinstance(n.created_at, datetime) else str(n.created_at)
            })
        return serialized

    def save(self):
        db = get_db()
        self._data["recipient_id"] = str(self.recipient_id)
        self._data["sender_id"] = str(self.sender_id)
        self._data["type"] = self.type
        self._data["title"] = self.title
        self._data["message"] = self.message
        self._data["link"] = self.link
        self._data["is_read"] = bool(self.is_read)
        self._data["updated_at"] = datetime.now(timezone.utc)

        if self._id:
            db[self.collection_name].update_one({"_id": self._id}, {"$set": self._data})
        else:
            self._data["created_at"] = datetime.now(timezone.utc)
            res = db[self.collection_name].insert_one(self._data)
            self._id = res.inserted_id
            self.id = str(self._id)
        return self

    def delete(self):
        if self._id:
            db = get_db()
            db[self.collection_name].delete_one({"_id": self._id})

    @classmethod
    def get_by_id(cls, notif_id):
        if not notif_id:
            return None
        db = get_db()
        doc = db[cls.collection_name].find_one({"_id": _to_obj_id(notif_id)})
        return cls(doc) if doc else None

    @classmethod
    def create(cls, **kwargs):
        notif = cls(kwargs)
        notif.save()
        return notif

    @classmethod
    def notify(cls, recipient_id, sender_id, notif_type, title, message, link="/discover?tab=requests"):
        if not recipient_id or str(recipient_id) == str(sender_id):
            return None
        return cls.create(
            recipient_id=str(recipient_id),
            sender_id=str(sender_id),
            type=notif_type,
            title=title,
            message=message,
            link=link,
            is_read=False
        )

    @classmethod
    def find_by_recipient(cls, recipient_id, limit=30):
        db = get_db()
        docs = db[cls.collection_name].find({"recipient_id": str(recipient_id)}).sort("created_at", -1).limit(limit)
        return [cls(d) for d in docs]

    @classmethod
    def count_unread(cls, recipient_id):
        if not recipient_id:
            return 0
        db = get_db()
        return db[cls.collection_name].count_documents({
            "recipient_id": str(recipient_id),
            "is_read": False
        })

    @classmethod
    def mark_as_read(cls, notif_id, recipient_id):
        db = get_db()
        db[cls.collection_name].update_one(
            {"_id": _to_obj_id(notif_id), "recipient_id": str(recipient_id)},
            {"$set": {"is_read": True, "read_at": datetime.now(timezone.utc)}}
        )

    @classmethod
    def mark_all_read(cls, recipient_id):
        db = get_db()
        db[cls.collection_name].update_many(
            {"recipient_id": str(recipient_id), "is_read": False},
            {"$set": {"is_read": True, "read_at": datetime.now(timezone.utc)}}
        )


# ==============================================================================
# 9. Learn & Build — Courses, Assignments, Submissions & Certificates
# ==============================================================================

def extract_youtube_id(url):
    """Extracts YouTube 11-char video ID or playlist ID from diverse YouTube URL formats."""
    if not url:
        return ""
    url = str(url).strip()
    if not url:
        return ""

    # 1. Raw 11-char video ID
    if re.fullmatch(r"[0-9A-Za-z_-]{11}", url):
        return url if url != "videoseries" else ""

    # 2. Extract video ID first (even when &list= is present)
    m = re.search(
        r"(?:(?:^|[?&])v=|/embed/|/v/|youtu\.be/|/shorts/|/live/)([0-9A-Za-z_-]{11})(?=[&#?/]|$)",
        url,
    )
    if m and m.group(1) != "videoseries":
        return m.group(1)

    # 3. Pure playlist URL (only when no video ID is present)
    if "list=" in url:
        match = re.search(r"(?:^|[?&])list=([a-zA-Z0-9_-]+)", url)
        if match:
            return "playlist:" + match.group(1)

    return ""


def slugify(text):
    """Converts a title or string into a clean, URL-friendly slug."""
    if not text:
        return "course"
    text = str(text).lower().strip()
    text = re.sub(r'[^\w\s-]', '', text)
    text = re.sub(r'[\s_-]+', '-', text)
    return text.strip('-') or "course"


class Course:
    collection_name = "courses"

    def __init__(self, data=None):
        self._data = data or {}
        self._id = self._data.get("_id")
        self.id = str(self._id) if self._id else ""
        self.title = self._data.get("title", "")
        self.certificate_title = self._data.get("certificate_title", "")
        self.slug = self._data.get("slug", "") or slugify(self.title)
        self.thumbnail_url = self._data.get("thumbnail_url", "")
        self.category = self._data.get("category", "Programming")
        self.language = self._data.get("language", "English")
        self.description = self._data.get("description", "")
        self.learning_objectives = self._data.get("learning_objectives", [])
        self.difficulty = self._data.get("difficulty", "Beginner")  # Beginner, Intermediate, Advanced
        self.estimated_duration = self._data.get("estimated_duration", "10 Hours")
        self.instructor = self._data.get("instructor", "Curated Instructor")
        self.youtube_url = self._data.get("youtube_url", "")
        self.youtube_video_id = extract_youtube_id(self.youtube_url) or self._data.get("youtube_video_id", "")
        self.intro_youtube_url = self._data.get("intro_youtube_url", "")
        self.intro_youtube_id = extract_youtube_id(self.intro_youtube_url) if self.intro_youtube_url else self._data.get("intro_youtube_id", "")
        self.lessons = self._normalize_lessons(self._data.get("lessons", []))
        self.is_published = bool(self._data.get("is_published", True))
        self.is_paid = bool(self._data.get("is_paid", False))
        try:
            self.price = float(self._data.get("price", 0.0) or 0.0)
        except (ValueError, TypeError):
            self.price = 0.0
        # Backward compatibility guarantee: If not paid or price <= 0, strictly free
        if not self.is_paid or self.price <= 0:
            self.is_paid = False
            self.price = 0.0
        self.created_at = self._data.get("created_at") or datetime.now(timezone.utc)
        self.updated_at = self._data.get("updated_at") or datetime.now(timezone.utc)

    @staticmethod
    def _normalize_lessons(raw_lessons):
        """Normalizes a list of topic-grouped video lessons while keeping legacy fields optional."""
        if not isinstance(raw_lessons, list):
            return []
        normalized = []
        for idx, item in enumerate(raw_lessons):
            if not isinstance(item, dict):
                continue
            title = str(item.get("title", "")).strip()
            yt_url = str(item.get("youtube_url", "")).strip()
            yt_id = extract_youtube_id(yt_url) if yt_url else str(item.get("youtube_video_id", "")).strip()
            if not title and not yt_id:
                continue
            try:
                start_secs = max(0, int(float(item.get("start_seconds", 0) or 0)))
            except (ValueError, TypeError):
                start_secs = 0
            lesson_id = str(item.get("id", "")).strip() or f"les_{idx + 1}"
            normalized.append({
                "id": lesson_id,
                "topic": str(item.get("topic", "")).strip() or "Core Lessons",
                "title": title or f"Lesson {idx + 1}",
                "youtube_url": yt_url,
                "youtube_video_id": yt_id,
                "duration": str(item.get("duration", "")).strip() or "",
                "start_seconds": start_secs,
                "order": idx + 1,
            })
        return normalized

    @property
    def effective_lessons(self):
        """Returns configured multi-video lessons or synthesizes 1 default lesson from youtube_url."""
        if self.lessons:
            return self.lessons
        yt_id = self.youtube_video_id or extract_youtube_id(self.youtube_url)
        if not yt_id and not self.youtube_url:
            return []
        return [{
            "id": "main",
            "topic": self.category or "Course Content",
            "title": self.title or "Full Course Lecture",
            "youtube_url": self.youtube_url,
            "youtube_video_id": yt_id,
            "duration": self.estimated_duration or "",
            "start_seconds": 0,
            "order": 1,
        }]

    @property
    def intro_embed_url(self):
        yt_id = self.intro_youtube_id or extract_youtube_id(self.intro_youtube_url)
        if not yt_id or yt_id.startswith("playlist:"):
            return ""
        return f"https://www.youtube.com/embed/{yt_id}?rel=0&modestbranding=1&playsinline=1"

    @property
    def embed_url(self):
        yt_id = self.youtube_video_id or extract_youtube_id(self.youtube_url)
        if not yt_id:
            return ""
        params = "controls=0&disablekb=1&rel=0&modestbranding=1&enablejsapi=1&playsinline=1&iv_load_policy=3"
        if yt_id.startswith("playlist:"):
            playlist_id = yt_id.split(":", 1)[1]
            return f"https://www.youtube.com/embed/videoseries?list={playlist_id}&{params}"
        return f"https://www.youtube.com/embed/{yt_id}?{params}"

    @property
    def fallback_thumbnail(self):
        yt_id = self.youtube_video_id or extract_youtube_id(self.youtube_url)
        if yt_id and not yt_id.startswith("playlist:"):
            return f"https://img.youtube.com/vi/{yt_id}/hqdefault.jpg"
        if self.thumbnail_url and "maxresdefault.jpg" not in self.thumbnail_url:
            return self.thumbnail_url
        return "https://images.unsplash.com/photo-1516321318423-f06f85e504b3?w=800&auto=format&fit=crop&q=80"

    @property
    def assignment(self):
        if hasattr(self, "_cached_assignment"):
            return self._cached_assignment
        self._cached_assignment = Assignment.get_by_course(self.id)
        return self._cached_assignment

    _published_courses_cache = None
    _published_courses_cache_time = 0

    @classmethod
    def get_published_courses(cls):
        """Retrieves and caches all published courses with preloaded assignments and enrollment counts (60s TTL)."""
        import time
        from collections import Counter
        now = time.time()
        if cls._published_courses_cache is not None and (now - cls._published_courses_cache_time < 60):
            return cls._published_courses_cache

        courses = cls.find_all(query={"is_published": True}, sort=[("created_at", -1)]) or []
        if courses:
            course_ids = [str(c.id) for c in courses]
            asg_map = Assignment.get_by_courses(course_ids)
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

        cls._published_courses_cache = courses
        cls._published_courses_cache_time = now
        return courses

    @classmethod
    def invalidate_published_cache(cls):
        cls._published_courses_cache = None
        cls._published_courses_cache_time = 0

    CANONICAL_CERT_TITLES = {
        "sql-complete-course-in-3-hours-mysql": "SQL & Relational Database Management",
        "complete-aiml-job-ready-batch-introduction": "Artificial Intelligence & Machine Learning Fundamentals",
        "python-programming-for-beginners-complete-python-fundamentals": "Python Programming Fundamentals",
        "full-stack-web-development-complete-beginner-course-html-css-javascript-react-nodejs": "Full Stack Web Application Development",
        "complete-c-programming-tutorial-for-beginners": "C++ Systems Programming & Software Development",
        "html-full-course-learn-html-in-5-hours": "Modern Web Architecture & HTML5 Standards"
    }

    @staticmethod
    def sanitize_certificate_title(title):
        """Removes clickbait and video-duration noise without corrupting valid titles like 'Full Stack' or '28-Day'."""
        t = title or ""
        t = re.sub(r'[\(\[]\s*(?:learn\s+)?(?:in\s+)?\d+[-\s]*(?:hours?|hrs?|mins?|days?)[^\]\)]*[\)\]]', '', t, flags=re.IGNORECASE)
        t = re.sub(r'\b(?:learn\s+)?in\s+\d+[-\s]*(?:hours?|hrs?|mins?|days?)\b', '', t, flags=re.IGNORECASE)
        t = re.sub(r'\b\d+[-\s]*(?:hours?|hrs?|mins?)\b', '', t, flags=re.IGNORECASE)
        t = re.sub(r'\b(?:complete|full)(?!\s+stack)\b', '', t, flags=re.IGNORECASE)
        t = re.sub(r'\b(?:course|tutorial|bootcamp|fundamentals|batch)\b', '', t, flags=re.IGNORECASE)
        t = re.sub(r'\b(?:for beginners|crash course|from scratch|beginner to (?:pro|advanced)|zero to hero)\b', '', t, flags=re.IGNORECASE)
        t = re.sub(r'[\(\[]\s*[\)\]]', '', t)
        t = re.sub(r'[\s—–:-]+$', '', t)
        t = re.sub(r'^[\s—–:-]+', '', t)
        t = re.sub(r'\s{2,}', ' ', t).strip()
        return t or title

    def get_certificate_title(self):
        """Returns a prestigious, clean, concise academic course title for certificates."""
        if self.certificate_title and self.certificate_title.strip():
            return self.certificate_title.strip()
        slug = (getattr(self, "slug", "") or "").strip().lower()
        title_lower = (self.title or "").strip().lower()
        if slug in self.CANONICAL_CERT_TITLES:
            return self.CANONICAL_CERT_TITLES[slug]
        for canon_slug, canon_title in self.CANONICAL_CERT_TITLES.items():
            if slug.startswith(canon_slug):
                return canon_title
        if title_lower == "complete c++ programming tutorial for beginners" or (
            slug.startswith("cpp-") and "c++" in title_lower and "programming" in title_lower and "beginners" in title_lower
        ):
            return self.CANONICAL_CERT_TITLES["complete-c-programming-tutorial-for-beginners"]

        return self.sanitize_certificate_title(self.title or "")

    @property
    def enrolled_count(self):
        if hasattr(self, "_cached_enrolled_count") and self._cached_enrolled_count is not None:
            return self._cached_enrolled_count
        db = get_db()
        return db.enrollments.count_documents({"course_id": str(self.id)})

    def save(self):
        db = get_db()
        if not self.slug:
            self.slug = slugify(self.title)
        if self.youtube_url:
            extracted_main = extract_youtube_id(self.youtube_url)
            if extracted_main:
                self.youtube_video_id = extracted_main
        self.intro_youtube_url = getattr(self, "intro_youtube_url", "") or ""
        self.intro_youtube_id = extract_youtube_id(self.intro_youtube_url) if self.intro_youtube_url else ""
        self.lessons = self._normalize_lessons(getattr(self, "lessons", []))
        if not self.youtube_url and self.lessons and self.lessons[0].get("youtube_url"):
            self.youtube_url = self.lessons[0]["youtube_url"]
            self.youtube_video_id = self.lessons[0]["youtube_video_id"]

        self._data["title"] = self.title
        self._data["certificate_title"] = getattr(self, "certificate_title", "")
        self._data["slug"] = self.slug
        self._data["thumbnail_url"] = self.thumbnail_url
        self._data["category"] = self.category
        self._data["language"] = self.language
        self._data["description"] = self.description
        self._data["learning_objectives"] = self.learning_objectives if isinstance(self.learning_objectives, list) else [self.learning_objectives]
        self._data["difficulty"] = self.difficulty
        self._data["estimated_duration"] = self.estimated_duration
        self._data["instructor"] = self.instructor
        self._data["youtube_url"] = self.youtube_url
        self._data["youtube_video_id"] = self.youtube_video_id
        self._data["intro_youtube_url"] = self.intro_youtube_url
        self._data["intro_youtube_id"] = self.intro_youtube_id
        self._data["lessons"] = self.lessons
        self._data["is_published"] = bool(self.is_published)
        self._data["is_paid"] = bool(self.is_paid)
        self._data["price"] = float(self.price) if self.is_paid else 0.0
        self._data["updated_at"] = datetime.now(timezone.utc)

        if self._id:
            db[self.collection_name].update_one({"_id": self._id}, {"$set": self._data})
        else:
            self._data["created_at"] = datetime.now(timezone.utc)
            res = db[self.collection_name].insert_one(self._data)
            self._id = res.inserted_id
            self.id = str(self._id)
        Course.invalidate_published_cache()
        return self

    def delete(self):
        Course.invalidate_published_cache()
        db = get_db()
        obj_id = _to_obj_id(self.id)
        str_id = str(self.id) if self.id else ""
        slug = getattr(self, "slug", "")

        # 1. Permanently record in deleted_courses to prevent ensure_default_courses() from resurrecting it
        if slug:
            db.deleted_courses.update_one(
                {"slug": slug},
                {"$set": {
                    "slug": slug,
                    "course_id": str_id,
                    "deleted_at": datetime.now(timezone.utc)
                }},
                upsert=True
            )

        # 2. Build course filter for related collections (assignments, enrollments, submissions, certificates)
        course_filters = []
        if str_id:
            course_filters.append({"course_id": str_id})
        if obj_id:
            course_filters.append({"course_id": obj_id})
        if slug:
            course_filters.append({"course_id": slug})

        course_query = {"$or": course_filters} if course_filters else {}

        if course_query:
            # Delete reviews associated with any submissions for this course
            subs = list(db.submissions.find(course_query, {"_id": 1}))
            if subs:
                sub_ids = []
                for s in subs:
                    sub_ids.append(s["_id"])
                    sub_ids.append(str(s["_id"]))
                    sub_ids.append(_to_obj_id(s["_id"]))
                db.reviews.delete_many({"submission_id": {"$in": sub_ids}})

            # Cascade delete submissions, assignments, enrollments, certificates
            db.submissions.delete_many(course_query)
            db.assignments.delete_many(course_query)
            db.enrollments.delete_many(course_query)
            db.certificates.delete_many(course_query)

        # 3. Delete the course document itself (matching ObjectId, string id, and slug)
        id_filters = []
        if self._id:
            id_filters.append({"_id": self._id})
        if obj_id:
            id_filters.append({"_id": obj_id})
        if str_id:
            id_filters.append({"_id": str_id})
        if slug:
            id_filters.append({"slug": slug})

        if id_filters:
            db[self.collection_name].delete_many({"$or": id_filters})

        Course.invalidate_published_cache()

    @classmethod
    def get_by_id(cls, course_id):
        if not course_id:
            return None
        db = get_db()
        obj_id = _to_obj_id(course_id)
        str_id = str(course_id).strip()
        doc = db[cls.collection_name].find_one({
            "$or": [
                {"_id": obj_id},
                {"_id": str_id},
                {"slug": str_id}
            ]
        })
        return cls(doc) if doc else None

    @classmethod
    def get_by_slug(cls, slug):
        if not slug:
            return None
        db = get_db()
        doc = db[cls.collection_name].find_one({"slug": slug.strip()})
        return cls(doc) if doc else None

    @classmethod
    def find_all(cls, query=None, limit=None, skip=0, sort=None):
        db = get_db()
        cursor = db[cls.collection_name].find(query or {})
        if sort:
            cursor = cursor.sort(sort)
        else:
            cursor = cursor.sort("created_at", -1)
        if skip:
            cursor = cursor.skip(skip)
        if limit:
            cursor = cursor.limit(limit)
        return [cls(d) for d in cursor]

    @classmethod
    def count(cls, query=None):
        db = get_db()
        return db[cls.collection_name].count_documents(query or {})


class Assignment:
    collection_name = "assignments"

    TYPE_PROJECT_BASED = "project_based"
    TYPE_HUMAN = "human"       # legacy alias for human-reviewed project
    TYPE_ALGORITHMIC = "algorithmic"
    TYPE_AI_DUAL = "ai_dual"
    TYPE_QUIZ_BASED = "quiz_based"

    DEFAULT_RUBRIC = [
        {"criterion": "Core Functionality & Requirements", "max_points": 40, "description": "All specified mandatory features implemented and functional."},
        {"criterion": "Code Quality, Architecture & Structure", "max_points": 30, "description": "Clean, organized, readable code with sensible design patterns."},
        {"criterion": "Live Deployment & Practical Testing", "max_points": 20, "description": "Application successfully deployed, responsive, and working smoothly online."},
        {"criterion": "Documentation & Repository Quality", "max_points": 10, "description": "Clear README with project overview, setup instructions, and tech stack details."}
    ]

    def __init__(self, data=None):
        self._data = data or {}
        self._id = self._data.get("_id")
        self.id = str(self._id) if self._id else ""
        self.course_id = str(self._data.get("course_id", ""))
        raw_step = self._data.get("step_number")
        self.step_number = int(raw_step) if raw_step is not None else 1
        raw_total = self._data.get("total_steps")
        self.total_steps = int(raw_total) if raw_total is not None else 3
        
        # Dynamically determine assignment evaluation type
        raw_eval = self._data.get("evaluation_type")
        raw_asg_type = self._data.get("assignment_type")
        valid_eval_types = [self.TYPE_PROJECT_BASED, self.TYPE_HUMAN, self.TYPE_ALGORITHMIC, self.TYPE_AI_DUAL, self.TYPE_QUIZ_BASED]
        if raw_asg_type in valid_eval_types:
            self.evaluation_type = raw_asg_type
        elif raw_eval in valid_eval_types:
            self.evaluation_type = raw_eval
        else:
            # Safe backward-compatible inference:
            has_quiz = bool(self._data.get("quiz_data") or self._data.get("questions"))
            has_test_cases = bool(self._data.get("test_cases"))
            has_project_specs = bool(self._data.get("required_features") or self._data.get("is_deployment_required"))
            if has_quiz:
                self.evaluation_type = self.TYPE_QUIZ_BASED
            elif has_test_cases:
                self.evaluation_type = self.TYPE_ALGORITHMIC
            elif has_project_specs:
                self.evaluation_type = self.TYPE_PROJECT_BASED
            else:
                self.evaluation_type = self.TYPE_PROJECT_BASED if self.step_number >= self.total_steps else self.TYPE_ALGORITHMIC

        self.target_function_name = str(self._data.get("target_function_name", "solution"))
        self.starter_code = str(self._data.get("starter_code", ""))
        self.test_cases = self._data.get("test_cases", []) or []
        self.required_keywords = self._data.get("required_keywords", []) or []
        self.title = self._data.get("title", "")
        self.short_description = self._data.get("short_description", "")
        self.problem_statement = self._data.get("problem_statement", "")
        self.required_features = self._data.get("required_features", []) or []
        self.optional_features = self._data.get("optional_features", []) or []
        self.tech_requirements = self._data.get("tech_requirements", "")
        self.is_deployment_required = bool(self._data.get("is_deployment_required", self.evaluation_type in [self.TYPE_PROJECT_BASED, self.TYPE_HUMAN]))
        self.rubric = self._data.get("rubric") or self.DEFAULT_RUBRIC
        self.quiz_data = self._data.get("quiz_data") or {}
        self.is_published = bool(self._data.get("is_published", True))
        self.created_at = self._data.get("created_at") or datetime.now(timezone.utc)
        self.updated_at = self._data.get("updated_at") or datetime.now(timezone.utc)

    @property
    def is_quiz_based(self):
        """Returns True if this assignment is evaluated via manually created questions and automated/manual quiz grading."""
        return self.evaluation_type == self.TYPE_QUIZ_BASED or bool(self._data.get("is_quiz_based"))

    @property
    def is_project_based(self):
        """Returns True if this assignment requires project submission (GitHub + Live URL) and rubric evaluation."""
        if self.is_quiz_based:
            return False
        return (
            self.evaluation_type in [self.TYPE_PROJECT_BASED, self.TYPE_HUMAN]
            or bool(self._data.get("is_project_based"))
            or (bool(self.required_features) and not self.test_cases and not self.quiz_questions)
        )

    @property
    def is_algorithmic(self):
        """Returns True if this assignment executes in the automated Python algorithmic test runner."""
        if self.is_quiz_based:
            return False
        return not self.is_project_based and self.evaluation_type in [self.TYPE_ALGORITHMIC, self.TYPE_AI_DUAL]

    @property
    def quiz_questions(self):
        qdata = self.quiz_data
        if isinstance(qdata, dict):
            return qdata.get("questions", []) or []
        elif isinstance(self._data.get("questions"), list):
            return self._data.get("questions", [])
        return []

    @property
    def quiz_total_marks(self):
        questions = self.quiz_questions
        total = 0
        for q in questions:
            try:
                total += int(q.get("marks", 1))
            except (ValueError, TypeError):
                total += 1
        return total if total > 0 else 100

    @property
    def quiz_time_limit_minutes(self):
        if isinstance(self.quiz_data, dict):
            return int(self.quiz_data.get("time_limit_minutes", 0) or 0)
        return 0

    @property
    def quiz_max_attempts(self):
        if isinstance(self.quiz_data, dict):
            raw = self.quiz_data.get("max_attempts")
            return int(raw) if raw is not None and str(raw).strip() != "" else 3
        return 3

    @property
    def quiz_shuffle_questions(self):
        if isinstance(self.quiz_data, dict):
            return bool(self.quiz_data.get("shuffle_questions", False))
        return False

    @property
    def quiz_allow_review(self):
        if isinstance(self.quiz_data, dict):
            return bool(self.quiz_data.get("allow_review_answers", True))
        return True

    @property
    def passing_score(self):
        raw = self._data.get("passing_score")
        try:
            return int(raw) if raw is not None else 70
        except (ValueError, TypeError):
            return 70

    @property
    def is_final_capstone(self):
        return bool(self._data.get("is_final_capstone", False)) or (self.step_number >= self.total_steps)

    @property
    def course(self):
        return Course.get_by_id(self.course_id)

    def save(self):
        db = get_db()
        self._data["course_id"] = str(self.course_id)
        self._data["step_number"] = int(self.step_number)
        self._data["total_steps"] = int(self.total_steps)
        self._data["evaluation_type"] = str(self.evaluation_type)
        self._data["passing_score"] = int(self.passing_score)
        self._data["target_function_name"] = str(self.target_function_name)
        self._data["starter_code"] = str(self.starter_code)
        self._data["test_cases"] = self.test_cases if isinstance(self.test_cases, list) else []
        self._data["required_keywords"] = self.required_keywords if isinstance(self.required_keywords, list) else []
        self._data["title"] = self.title
        self._data["short_description"] = self.short_description
        self._data["problem_statement"] = self.problem_statement
        self._data["required_features"] = self.required_features if isinstance(self.required_features, list) else [self.required_features]
        self._data["optional_features"] = self.optional_features if isinstance(self.optional_features, list) else [self.optional_features]
        self._data["tech_requirements"] = self.tech_requirements
        self._data["is_deployment_required"] = bool(self.is_deployment_required)
        self._data["rubric"] = self.rubric if isinstance(self.rubric, list) else self.DEFAULT_RUBRIC
        self._data["quiz_data"] = self.quiz_data if isinstance(self.quiz_data, dict) else {}
        self._data["is_published"] = bool(self.is_published)
        self._data["updated_at"] = datetime.now(timezone.utc)

        if self._id:
            db[self.collection_name].update_one({"_id": self._id}, {"$set": self._data})
        else:
            self._data["created_at"] = datetime.now(timezone.utc)
            res = db[self.collection_name].insert_one(self._data)
            self._id = res.inserted_id
            self.id = str(self._id)
        return self

    def delete(self):
        if self._id:
            db = get_db()
            db[self.collection_name].delete_one({"_id": self._id})

    @classmethod
    def get_by_id(cls, assignment_id):
        if not assignment_id:
            return None
        db = get_db()
        obj_id = _to_obj_id(assignment_id)
        str_id = str(assignment_id).strip()
        doc = db[cls.collection_name].find_one({
            "$or": [
                {"_id": obj_id},
                {"_id": str_id}
            ]
        })
        return cls(doc) if doc else None

    @classmethod
    def get_by_course(cls, course_id):
        if not course_id:
            return None
        db = get_db()
        obj_id = _to_obj_id(course_id)
        str_id = str(course_id).strip()
        # Returns Milestone 1 or first assignment sorted by step_number
        doc = db[cls.collection_name].find_one(
            {"$or": [{"course_id": str_id}, {"course_id": obj_id}]},
            sort=[("step_number", 1)]
        )
        return cls(doc) if doc else None

    @classmethod
    def get_by_course_and_step(cls, course_id, step_number):
        if not course_id:
            return None
        db = get_db()
        doc = db[cls.collection_name].find_one({"course_id": str(course_id), "step_number": int(step_number)})
        return cls(doc) if doc else None

    @classmethod
    def get_all_by_course(cls, course_id):
        if not course_id:
            return []
        db = get_db()
        docs = db[cls.collection_name].find({"course_id": str(course_id)}).sort("step_number", 1)
        return [cls(doc) for doc in docs]

    @classmethod
    def get_by_courses(cls, course_ids):
        """Batch fetches Milestone 1 assignments for multiple courses in a single query."""
        if not course_ids:
            return {}
        db = get_db()
        str_ids = [str(cid) for cid in course_ids if cid]
        docs = db[cls.collection_name].find({"course_id": {"$in": str_ids}}).sort("step_number", 1)
        result = {}
        for doc in docs:
            cid = str(doc.get("course_id"))
            if cid not in result:
                result[cid] = cls(doc)
        return result


class Enrollment:
    collection_name = "enrollments"

    def __init__(self, data=None):
        self._data = data or {}
        self._id = self._data.get("_id")
        self.id = str(self._id) if self._id else ""
        self.user_id = str(self._data.get("user_id", ""))
        self.course_id = str(self._data.get("course_id", ""))
        self.status = self._data.get("status", "enrolled")  # enrolled, in_progress, completed
        self.watch_seconds = int(self._data.get("watch_seconds", 0))
        self.max_watch_seconds = int(self._data.get("max_watch_seconds", self.watch_seconds))
        self.video_duration = int(self._data.get("video_duration", 0))
        self.watch_percent = int(self._data.get("watch_percent", 0))
        self.video_completed = bool(self._data.get("video_completed", False) or self.watch_percent >= 80)
        self.lesson_progress = dict(self._data.get("lesson_progress", {}) or {})
        self.last_lesson_id = str(self._data.get("last_lesson_id", "") or "")
        self.last_progress_ping = self._data.get("last_progress_ping")
        self.created_at = self._data.get("created_at") or datetime.now(timezone.utc)
        self.updated_at = self._data.get("updated_at") or datetime.now(timezone.utc)

    @property
    def formatted_resume_time(self):
        secs = self.watch_seconds
        hours = secs // 3600
        minutes = (secs % 3600) // 60
        seconds = secs % 60
        if hours > 0:
            return f"{hours}:{minutes:02d}:{seconds:02d}"
        return f"{minutes:02d}:{seconds:02d}"

    @property
    def formatted_duration(self):
        secs = self.video_duration
        if not secs:
            return ""
        hours = secs // 3600
        minutes = (secs % 3600) // 60
        seconds = secs % 60
        if hours > 0:
            return f"{hours}h {minutes}m"
        return f"{minutes}m {seconds}s"

    @property
    def user(self):
        return User.get_by_id(self.user_id)

    @property
    def course(self):
        return Course.get_by_id(self.course_id)

    @property
    def submission(self):
        course = self.course
        if course and course.assignment:
            return Submission.get_latest(self.user_id, course.assignment.id)
        return None

    @property
    def certificate(self):
        return Certificate.get_by_user_course(self.user_id, self.course_id)

    @property
    def status_label(self):
        labels = {
            "enrolled": "Enrolled",
            "in_progress": "In Progress",
            "completed": "Completed & Certified"
        }
        return labels.get(self.status, self.status.capitalize())

    def save(self):
        db = get_db()
        self._data["user_id"] = str(self.user_id)
        self._data["course_id"] = str(self.course_id)
        self._data["status"] = self.status
        self._data["watch_seconds"] = int(self.watch_seconds)
        self._data["max_watch_seconds"] = int(self.max_watch_seconds)
        self._data["video_duration"] = int(self.video_duration)
        self._data["watch_percent"] = int(self.watch_percent)
        self._data["video_completed"] = bool(self.video_completed or self.watch_percent >= 80)
        self._data["lesson_progress"] = dict(getattr(self, "lesson_progress", {}) or {})
        self._data["last_lesson_id"] = str(getattr(self, "last_lesson_id", "") or "")
        if getattr(self, "last_progress_ping", None):
            self._data["last_progress_ping"] = self.last_progress_ping
        self._data["updated_at"] = datetime.now(timezone.utc)

        if self._id:
            db[self.collection_name].update_one({"_id": self._id}, {"$set": self._data})
        else:
            self._data["created_at"] = datetime.now(timezone.utc)
            res = db[self.collection_name].insert_one(self._data)
            self._id = res.inserted_id
            self.id = str(self._id)
        return self

    def delete(self):
        if self._id:
            db = get_db()
            db[self.collection_name].delete_one({"_id": self._id})

    @classmethod
    def get_by_user_course(cls, user_id, course_id):
        if not user_id or not course_id:
            return None
        db = get_db()
        doc = db[cls.collection_name].find_one({"user_id": str(user_id), "course_id": str(course_id)})
        return cls(doc) if doc else None

    @classmethod
    def find_by_user(cls, user_id):
        if not user_id:
            return []
        db = get_db()
        docs = db[cls.collection_name].find({"user_id": str(user_id)}).sort("created_at", -1)
        return [cls(d) for d in docs]

    @classmethod
    def count(cls, query=None):
        db = get_db()
        return db[cls.collection_name].count_documents(query or {})


class Submission:
    collection_name = "submissions"

    STATUS_NOT_SUBMITTED = "not_submitted"
    STATUS_PENDING = "pending_review"
    STATUS_CHANGES = "changes_requested"
    STATUS_REJECTED = "rejected"
    STATUS_APPROVED = "approved"

    def __init__(self, data=None):
        self._data = data or {}
        self._id = self._data.get("_id")
        self.id = str(self._id) if self._id else ""
        self.assignment_id = str(self._data.get("assignment_id", ""))
        self.course_id = str(self._data.get("course_id", ""))
        self.user_id = str(self._data.get("user_id", ""))
        raw_sub_step = self._data.get("step_number")
        self.step_number = int(raw_sub_step) if raw_sub_step is not None else 1
        self.evaluation_type = str(self._data.get("evaluation_type", "human"))
        self.code_snippet = str(self._data.get("code_snippet", ""))
        raw_score = self._data.get("automated_score")
        self.automated_score = int(raw_score) if raw_score is not None else 0
        self.automated_feedback = str(self._data.get("automated_feedback", ""))
        self.test_results = self._data.get("test_results", []) or []
        self.title = self._data.get("title", "")
        self.description = self._data.get("description", "")
        self.github_url = self._data.get("github_url", "")
        self.deployment_url = self._data.get("deployment_url", "")
        self.tech_stack = self._data.get("tech_stack", "")
        self.quiz_answers = self._data.get("quiz_answers", {}) or {}
        self.quiz_results = self._data.get("quiz_results", {}) or {}
        self.attempt_number = int(self._data.get("attempt_number", 1))
        self.time_spent_seconds = int(self._data.get("time_spent_seconds", 0))
        self.status = self._data.get("status", self.STATUS_PENDING)
        self.reviewer_id = str(self._data.get("reviewer_id", ""))
        self.review_feedback = self._data.get("review_feedback", "")
        self.reviewed_at = self._data.get("reviewed_at")
        self.created_at = self._data.get("created_at") or datetime.now(timezone.utc)
        self.updated_at = self._data.get("updated_at") or datetime.now(timezone.utc)

    @property
    def user(self):
        return User.get_by_id(self.user_id)

    @property
    def course(self):
        return Course.get_by_id(self.course_id)

    @property
    def assignment(self):
        return Assignment.get_by_id(self.assignment_id)

    @property
    def reviewer(self):
        return User.get_by_id(self.reviewer_id) if self.reviewer_id else None

    @property
    def review(self):
        return Review.get_by_submission(self.id)

    @property
    def is_quiz(self):
        return self.evaluation_type == "quiz_based" or bool(self.quiz_results)

    @property
    def status_label(self):
        labels = {
            self.STATUS_NOT_SUBMITTED: "Not Submitted",
            self.STATUS_PENDING: "Under Review",
            self.STATUS_CHANGES: "Changes Requested",
            self.STATUS_REJECTED: "Needs Revision / Rejected",
            self.STATUS_APPROVED: "Approved"
        }
        return labels.get(self.status, self.status.replace("_", " ").title())

    @property
    def status_display(self):
        labels = {
            self.STATUS_NOT_SUBMITTED: "Not Submitted",
            self.STATUS_PENDING: "Under Review",
            self.STATUS_CHANGES: "Changes Requested",
            self.STATUS_REJECTED: "Needs Revision",
            self.STATUS_APPROVED: "Approved"
        }
        return labels.get(self.status, self.status.replace("_", " ").title())

    @property
    def status_badge_class(self):
        classes = {
            self.STATUS_PENDING: "badge-warning",
            self.STATUS_CHANGES: "badge-info",
            self.STATUS_REJECTED: "badge-danger",
            self.STATUS_APPROVED: "badge-success"
        }
        return classes.get(self.status, "badge-secondary")

    def save(self):
        db = get_db()
        self._data["assignment_id"] = str(self.assignment_id)
        self._data["course_id"] = str(self.course_id)
        self._data["user_id"] = str(self.user_id)
        self._data["step_number"] = int(self.step_number)
        self._data["evaluation_type"] = str(self.evaluation_type)
        self._data["code_snippet"] = str(self.code_snippet)
        self._data["automated_score"] = int(self.automated_score)
        self._data["automated_feedback"] = str(self.automated_feedback)
        self._data["test_results"] = self.test_results if isinstance(self.test_results, list) else []
        self._data["title"] = self.title
        self._data["description"] = self.description
        self._data["github_url"] = self.github_url
        self._data["deployment_url"] = self.deployment_url
        self._data["tech_stack"] = self.tech_stack
        self._data["quiz_answers"] = self.quiz_answers if isinstance(self.quiz_answers, dict) else {}
        self._data["quiz_results"] = self.quiz_results if isinstance(self.quiz_results, dict) else {}
        self._data["attempt_number"] = int(self.attempt_number)
        self._data["time_spent_seconds"] = int(self.time_spent_seconds)
        self._data["status"] = self.status
        self._data["reviewer_id"] = str(self.reviewer_id) if self.reviewer_id else ""
        self._data["review_feedback"] = self.review_feedback
        self._data["reviewed_at"] = self.reviewed_at
        self._data["updated_at"] = datetime.now(timezone.utc)

        if self._id:
            db[self.collection_name].update_one({"_id": self._id}, {"$set": self._data})
        else:
            self._data["created_at"] = datetime.now(timezone.utc)
            res = db[self.collection_name].insert_one(self._data)
            self._id = res.inserted_id
            self.id = str(self._id)
        return self

    def delete(self):
        if self._id:
            db = get_db()
            db.reviews.delete_many({"submission_id": str(self.id)})
            db[self.collection_name].delete_one({"_id": self._id})

    @classmethod
    def get_by_id(cls, submission_id):
        if not submission_id:
            return None
        db = get_db()
        doc = db[cls.collection_name].find_one({"_id": _to_obj_id(submission_id)})
        return cls(doc) if doc else None

    @classmethod
    def get_user_attempts(cls, user_id, assignment_id):
        if not user_id or not assignment_id:
            return []
        db = get_db()
        docs = db[cls.collection_name].find(
            {"user_id": str(user_id), "assignment_id": str(assignment_id)}
        ).sort("attempt_number", 1)
        return [cls(d) for d in docs]

    @classmethod
    def get_latest(cls, user_id, assignment_id):
        if not user_id or not assignment_id:
            return None
        db = get_db()
        doc = db[cls.collection_name].find_one(
            {"user_id": str(user_id), "assignment_id": str(assignment_id)},
            sort=[("created_at", -1)]
        )
        return cls(doc) if doc else None

    @classmethod
    def get_by_user_course_step(cls, user_id, course_id, step_number):
        if not user_id or not course_id:
            return None
        db = get_db()
        doc = db[cls.collection_name].find_one(
            {"user_id": str(user_id), "course_id": str(course_id), "step_number": int(step_number)},
            sort=[("created_at", -1)]
        )
        return cls(doc) if doc else None

    @classmethod
    def is_step_approved(cls, user_id, course_id, step_number):
        sub = cls.get_by_user_course_step(user_id, course_id, step_number)
        return bool(sub and sub.status == cls.STATUS_APPROVED)

    @classmethod
    def get_all_for_course(cls, user_id, course_id):
        if not user_id or not course_id:
            return {}
        db = get_db()
        docs = db[cls.collection_name].find(
            {"user_id": str(user_id), "course_id": str(course_id)}
        ).sort("created_at", -1)
        result = {}
        for doc in docs:
            step = int(doc.get("step_number", 1))
            if step not in result:
                result[step] = cls(doc)
        return result

    @classmethod
    def find_by_user(cls, user_id):
        if not user_id:
            return []
        db = get_db()
        docs = db[cls.collection_name].find({"user_id": str(user_id)}).sort("created_at", -1)
        return [cls(d) for d in docs]

    @classmethod
    def find_all(cls, query=None, limit=None, skip=0, sort=None):
        db = get_db()
        cursor = db[cls.collection_name].find(query or {})
        if sort:
            cursor = cursor.sort(sort)
        else:
            cursor = cursor.sort("created_at", -1)
        if skip:
            cursor = cursor.skip(skip)
        if limit:
            cursor = cursor.limit(limit)
        return [cls(d) for d in cursor]

    @classmethod
    def count(cls, query=None):
        db = get_db()
        return db[cls.collection_name].count_documents(query or {})


class Review:
    collection_name = "reviews"

    def __init__(self, data=None):
        self._data = data or {}
        self._id = self._data.get("_id")
        self.id = str(self._id) if self._id else ""
        self.submission_id = str(self._data.get("submission_id", ""))
        self.reviewer_id = str(self._data.get("reviewer_id", ""))
        self.decision = self._data.get("decision", "pending")  # approved, changes_requested, rejected
        self.scores = self._data.get("scores", {})  # { "Criterion": score }
        self.total_score = self._data.get("total_score", 0)
        self.max_score = self._data.get("max_score", 100)
        self.feedback = self._data.get("feedback", "")
        self.created_at = self._data.get("created_at") or datetime.now(timezone.utc)

    @property
    def reviewer(self):
        return User.get_by_id(self.reviewer_id)

    @property
    def submission(self):
        return Submission.get_by_id(self.submission_id)

    def save(self):
        db = get_db()
        self._data["submission_id"] = str(self.submission_id)
        self._data["reviewer_id"] = str(self.reviewer_id)
        self._data["decision"] = self.decision
        self._data["scores"] = self.scores
        self._data["total_score"] = self.total_score
        self._data["max_score"] = self.max_score
        self._data["feedback"] = self.feedback
        self._data["created_at"] = self.created_at

        if self._id:
            db[self.collection_name].update_one({"_id": self._id}, {"$set": self._data})
        else:
            res = db[self.collection_name].insert_one(self._data)
            self._id = res.inserted_id
            self.id = str(self._id)
        return self

    @classmethod
    def get_by_submission(cls, submission_id):
        if not submission_id:
            return None
        db = get_db()
        doc = db[cls.collection_name].find_one({"submission_id": str(submission_id)}, sort=[("created_at", -1)])
        return cls(doc) if doc else None


class Certificate:
    collection_name = "certificates"

    def __init__(self, data=None):
        self._data = data or {}
        self._id = self._data.get("_id")
        self.id = str(self._id) if self._id else ""
        self.certificate_id = self._data.get("certificate_id", "")
        self.user_id = str(self._data.get("user_id", ""))
        self.user_name = self._data.get("user_name", "")
        self.user_email = self._data.get("user_email", "")
        self.course_id = str(self._data.get("course_id", ""))
        self.course_title = self._data.get("course_title", "")
        self.assignment_id = str(self._data.get("assignment_id", ""))
        self.submission_id = str(self._data.get("submission_id", ""))
        self.issued_at = self._data.get("issued_at") or datetime.now(timezone.utc)
        self.verification_hash = self._data.get("verification_hash", "")
        self.name_locked = bool(self._data.get("name_locked", False))
        self.name_locked_at = self._data.get("name_locked_at")
        self.certificate_type = self._data.get("certificate_type", "")
        self.challenge_slug = self._data.get("challenge_slug", "")

    @property
    def display_course_title(self):
        """Returns clean, academic course title from course model or sanitized fallback."""
        if hasattr(self, "_display_course_title") and self._display_course_title:
            return self._display_course_title
        if self.certificate_type == "challenge" or (self.certificate_id or "").upper().startswith("SR-MCH-"):
            return (self.course_title or "").strip() or "Monthly Challenge Excellence Award"
        c = self.course
        if c:
            return c.get_certificate_title()
        # Fallback sanitization on stored course_title string
        t = self.course_title or ""
        if t.strip().lower() == "complete c++ programming tutorial for beginners":
            return Course.CANONICAL_CERT_TITLES["complete-c-programming-tutorial-for-beginners"]
        return Course.sanitize_certificate_title(t)

    @display_course_title.setter
    def display_course_title(self, value):
        self._display_course_title = value

    def lock_legal_name(self, new_name):
        """
        One-time update and permanent lock of the student's legal name on this certificate.
        Also synchronizes the user's name on their account profile and recalculates verification hash.
        """
        if self.name_locked:
            return False, "Certificate name has already been permanently locked."

        clean_name = " ".join((new_name or "").strip().split())
        if len(clean_name) < 2 or len(clean_name) > 80:
            return False, "Please enter a valid legal name between 2 and 80 characters."

        now = datetime.now(timezone.utc)
        self.user_name = clean_name
        self.name_locked = True
        self.name_locked_at = now

        # Recalculate tamper-proof verification hash with official name
        raw_hash_data = f"{self.certificate_id}:{self.user_id}:{self.course_id}:{clean_name}:{self.issued_at.isoformat() if hasattr(self.issued_at, 'isoformat') else self.issued_at}"
        self.verification_hash = hashlib.sha256(raw_hash_data.encode("utf-8")).hexdigest()[:24]

        self.save()

        # Synchronize User profile name
        try:
            u = self.user
            if u:
                u.name = clean_name
                u.save()
        except Exception as e:
            logger.warning(f"Note syncing user name: {e}")

        return True, "Official certificate name verified and permanently locked successfully."

    @property
    def user(self):
        return User.get_by_id(self.user_id)

    @property
    def course(self):
        return Course.get_by_id(self.course_id)

    @property
    def submission(self):
        return Submission.get_by_id(self.submission_id)

    @property
    def formatted_date(self):
        if isinstance(self.issued_at, datetime):
            return self.issued_at.strftime("%B %d, %Y")
        return str(self.issued_at)

    def save(self):
        db = get_db()
        self._data["certificate_id"] = self.certificate_id
        self._data["user_id"] = str(self.user_id)
        self._data["user_name"] = self.user_name
        self._data["user_email"] = self.user_email
        self._data["course_id"] = str(self.course_id)
        self._data["course_title"] = self.course_title
        self._data["assignment_id"] = str(self.assignment_id)
        self._data["submission_id"] = str(self.submission_id)
        self._data["issued_at"] = self.issued_at
        self._data["verification_hash"] = self.verification_hash
        self._data["name_locked"] = bool(getattr(self, "name_locked", False))
        self._data["name_locked_at"] = getattr(self, "name_locked_at", None)
        if getattr(self, "certificate_type", ""):
            self._data["certificate_type"] = self.certificate_type
        if getattr(self, "challenge_slug", ""):
            self._data["challenge_slug"] = self.challenge_slug

        if self._id:
            db[self.collection_name].update_one({"_id": self._id}, {"$set": self._data})
        else:
            res = db[self.collection_name].insert_one(self._data)
            self._id = res.inserted_id
            self.id = str(self._id)
        return self

    @staticmethod
    def compute_challenge_verification_hash(certificate_id, user_id, challenge_slug, issued_at=None):
        """Computes a deterministic SHA-256 verification hash for Monthly Challenge certificates."""
        if isinstance(issued_at, datetime):
            issued_utc = issued_at.astimezone(timezone.utc) if issued_at.tzinfo else issued_at.replace(tzinfo=timezone.utc)
            date_key = issued_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
        else:
            date_key = str(issued_at or "")
        raw_hash = f"{certificate_id}:{user_id}:{challenge_slug}:{date_key}"
        return hashlib.sha256(raw_hash.encode("utf-8")).hexdigest()[:24]

    @classmethod
    def build_challenge_certificate(cls, enrollment, challenge=None, user=None):
        """Builds a consistent Certificate model for a Monthly Challenge enrollment."""
        cert_id = str(getattr(enrollment, "certificate_id", "") or "").strip()
        if not cert_id:
            return None
        challenge_slug = (
            getattr(challenge, "slug", None)
            or getattr(enrollment, "challenge_slug", None)
            or "monthly-challenge"
        )
        challenge_title = (
            getattr(challenge, "title", None)
            or "Monthly Challenge Excellence Award"
        )
        issue_time = getattr(enrollment, "certificate_issued_at", None) or datetime.now(timezone.utc)
        v_hash = cls.compute_challenge_verification_hash(
            cert_id,
            str(enrollment.user_id),
            challenge_slug,
            issue_time,
        )
        user_name = getattr(user, "name", None) or "SkillRock Student"
        user_email = getattr(user, "email", None) or ""
        course_id = str(getattr(challenge, "id", challenge_slug)) if challenge else str(getattr(enrollment, "challenge_id", challenge_slug))
        cert = cls({
            "certificate_id": cert_id,
            "user_id": str(enrollment.user_id),
            "user_name": user_name,
            "user_email": user_email,
            "course_id": course_id,
            "course_title": challenge_title,
            "certificate_type": "challenge",
            "challenge_slug": challenge_slug,
            "issued_at": issue_time,
            "verification_hash": v_hash,
            "name_locked": True,
            "name_locked_at": issue_time,
        })
        cert.display_course_title = challenge_title
        return cert

    @classmethod
    def generate_cert_id(cls):
        year = datetime.now().year
        token = uuid.uuid4().hex[:8].upper()
        return f"SR-{year}-{token}"

    @classmethod
    def get_by_id(cls, cert_id):
        cert_id = cert_id.strip() if isinstance(cert_id, str) else ""
        if not cert_id:
            return None
        db = get_db()
        doc = db[cls.collection_name].find_one({"_id": _to_obj_id(cert_id)})
        return cls(doc) if doc else None

    @classmethod
    def get_by_cert_id(cls, cert_id):
        cert_id = cert_id.strip() if isinstance(cert_id, str) else ""
        if not cert_id:
            return None
        db = get_db()
        doc = db[cls.collection_name].find_one(
            {"certificate_id": {"$nin": ["", None], "$eq": cert_id.upper()}}
        )
        if not doc:
            doc = db[cls.collection_name].find_one(
                {"certificate_id": {"$nin": ["", None], "$eq": cert_id}}
            )
        if not doc or not str(doc.get("certificate_id") or "").strip():
            return None
        return cls(doc)

    @classmethod
    def get_by_user_course(cls, user_id, course_id):
        if not user_id or not course_id:
            return None
        db = get_db()
        doc = db[cls.collection_name].find_one({"user_id": str(user_id), "course_id": str(course_id)})
        return cls(doc) if doc else None

    @classmethod
    def find_by_user(cls, user_id):
        if not user_id:
            return []
        db = get_db()
        docs = db[cls.collection_name].find({"user_id": str(user_id)}).sort("issued_at", -1)
        return [cls(d) for d in docs]

    @classmethod
    def issue(cls, user, course, assignment=None, submission=None, bypass_video=False):
        """
        Atomically checks prerequisites and issues a verified certificate for course completion.
        STRICT GATES FOR PROJECT ASSIGNMENTS:
        1. All course progressive milestone assignments must be passed/approved.
        2. Final capstone must be approved by human review.
        3. Student must have watched at least 80% of the course lecture video.
        
        QUIZ-BASED ASSIGNMENTS:
        - When a student passes the quiz (score >= passing_score), certificate is unlocked immediately!
        - Manual review is NOT required.
        - Video gate is bypassed.
        """
        if not user or not course:
            return None

        existing = cls.get_by_user_course(user.id, course.id)
        if existing:
            return existing

        is_quiz_flow = bypass_video or \
                       (assignment and getattr(assignment, "is_quiz_based", False)) or \
                       (submission and getattr(submission, "evaluation_type", "") == Assignment.TYPE_QUIZ_BASED)

        # Gate 1: Check Video Lecture Watch (>= 80%) - Bypassed for Quiz Assessment workflow
        if not is_quiz_flow:
            enrollment = Enrollment.get_by_user_course(user.id, course.id)
            watch_pct = getattr(enrollment, "watch_percent", 0) if enrollment else 0
            video_done = (getattr(enrollment, "video_completed", False) or watch_pct >= 80) if enrollment else False
            is_admin_user = getattr(user, "is_admin", False)

            if not video_done and not is_admin_user:
                logger.info(f"[CERTIFICATE BLOCKED] User {user.id} has only {watch_pct}% video watch progress.")
                return None

        # Gate 2: Check all milestone assignments for this course
        milestones = Assignment.get_all_by_course(course.id)
        if milestones:
            for m in milestones:
                step_num = getattr(m, "step_number", 1)
                # Check if this step is approved for this user
                step_approved = Submission.is_step_approved(user.id, course.id, step_num)
                if not step_approved:
                    # If this is the current submission being approved
                    if submission and (str(submission.assignment_id) == str(m.id) or str(getattr(submission, "step_number", 0)) == str(step_num)) and submission.status == Submission.STATUS_APPROVED:
                        continue
                    # For quiz-based workflow on courses where this quiz is passed
                    if is_quiz_flow and (len(milestones) <= 1 or (assignment and getattr(assignment, "is_quiz_based", False))):
                        continue
                    logger.info(f"[CERTIFICATE BLOCKED] User {user.id} has not passed Milestone {step_num} for course {course.id}.")
                    return None

        cert_id = cls.generate_cert_id()
        issued_at = datetime.now(timezone.utc)
        raw_hash_data = f"{cert_id}:{user.id}:{course.id}:{issued_at.isoformat()}"
        verification_hash = hashlib.sha256(raw_hash_data.encode("utf-8")).hexdigest()[:24]

        cert = cls({
            "certificate_id": cert_id,
            "user_id": str(user.id),
            "user_name": user.name,
            "user_email": user.email,
            "course_id": str(course.id),
            "course_title": course.title,
            "assignment_id": str(assignment.id if assignment else ""),
            "submission_id": str(submission.id if submission else ""),
            "issued_at": issued_at,
            "verification_hash": verification_hash,
            "name_locked": False,
            "name_locked_at": None
        })
        cert.save()

        # Update enrollment status to completed
        enrollment = Enrollment.get_by_user_course(user.id, course.id)
        if enrollment:
            enrollment.status = "completed"
            enrollment.save()

        # Award student 200 XP for completing a verified project course
        try:
            user.xp = getattr(user, "xp", 0) + 200
            user.save()
        except Exception:
            pass

        return cert


# ==============================================================================
# 10. PlatformSettings & System Administration Helper
# ==============================================================================

class PlatformSettings:
    collection_name = "platform_settings"
    _cached_settings = None
    _cached_settings_time = 0

    @classmethod
    def get_settings(cls):
        """Retrieves system-wide configurations from MongoDB with safe defaults & 60s in-memory caching."""
        import time
        now = time.time()
        if cls._cached_settings is not None and (now - cls._cached_settings_time < 60):
            return cls._cached_settings

        db = get_db()
        doc = db[cls.collection_name].find_one({"key": "main_config"})
        if not doc:
            default_config = {
                "key": "main_config",
                "platform_name": "Skill Rock",
                "tagline": "Learn. Teach. Grow Together.",
                "announcement_enabled": True,
                "announcement_text": "🚀 Welcome to Skill Rock! Connect with peer students and swap skills in real-time.",
                "allow_registrations": True,
                "maintenance_mode": False,
                "welcome_xp": 50,
                "contact_email": "Palt51419@gmail.com",
                "created_at": datetime.now(timezone.utc),
                "updated_at": datetime.now(timezone.utc)
            }
            try:
                db[cls.collection_name].insert_one(default_config)
                cls._cached_settings = default_config
                cls._cached_settings_time = now
                return default_config
            except Exception:
                cls._cached_settings = default_config
                cls._cached_settings_time = now
                return default_config

        cls._cached_settings = doc
        cls._cached_settings_time = now
        return doc

    @classmethod
    def update_settings(cls, updates):
        """Updates system-wide configurations in MongoDB and invalidates in-memory cache."""
        db = get_db()
        updates["updated_at"] = datetime.now(timezone.utc)
        db[cls.collection_name].update_one({"key": "main_config"}, {"$set": updates}, upsert=True)
        cls._cached_settings = None
        cls._cached_settings_time = 0
        return cls.get_settings()


def ensure_admin_user():
    """
    Guarantees the Super Admin user exists in MongoDB with the credentials:
    Email: Palt51419@gmail.com
    Password: TanishkPal062007
    Role: admin
    """
    try:
        db = get_db()
        admin_email = "palt51419@gmail.com"
        doc = db.users.find_one({"email": admin_email})
        if not doc:
            admin_user = User({
                "name": "Tanishk Pal (Admin)",
                "email": admin_email,
                "role": "admin",
                "college": "Skill Rock Administration",
                "branch": "Core Platform Engineering",
                "year": "Lead Administrator",
                "bio": "Founder & Super Admin of Skill Rock. Managing student safety, connections, and platform intelligence.",
                "xp": 9999,
                "rating": 5.0,
                "rating_count": 50,
                "is_banned": False,
                "created_at": datetime.now(timezone.utc)
            })
            admin_user.set_password("TanishkPal062007")
            admin_user.save()
            logger.info("[ADMIN] Successfully initialized Super Admin account: palt51419@gmail.com")
        else:
            admin_user = User(doc)
            updates_needed = False
            if admin_user.role != "admin":
                admin_user.role = "admin"
                updates_needed = True
            if admin_user.is_banned:
                admin_user.is_banned = False
                updates_needed = True
            if not admin_user.check_password("TanishkPal062007"):
                admin_user.set_password("TanishkPal062007")
                updates_needed = True
            if updates_needed:
                admin_user.save()
                logger.info("[ADMIN] Refreshed Super Admin credentials & permissions for: palt51419@gmail.com")
    except Exception as e:
        logger.warning(f"[ADMIN INITIALIZATION WARNING] Could not ensure admin user: {e}")


def ensure_default_courses():
    """
    Guarantees foundational curated production courses and progressive 3-step milestone assignments exist in MongoDB.
    Curated from acclaimed Reddit and YouTube community recommendations.
    Respects admin course deletions so deleted courses are never resurrected on restart.
    """
    try:
        from models.default_curriculum import get_default_curriculum
        db = get_db()
        curriculum = get_default_curriculum()

        # Check if platform was already seeded initially
        seeding_record = db.platform_settings.find_one({"key": "default_courses_seeded"})
        is_already_seeded = bool(seeding_record)

        for item in curriculum:
            milestones = item.pop("milestone_assignments", [])
            slug = item.get("slug")

            # 1. If this course was explicitly deleted by an admin, never re-create it!
            if db.deleted_courses.find_one({"slug": slug}):
                logger.info(f"[COURSES] Skipping deleted default course: {slug}")
                continue

            existing = db.courses.find_one({
                "$or": [
                    {"slug": slug},
                    {"title": item.get("title")}
                ]
            })

            if not existing:
                # 2. If the platform was already seeded previously, and this default course is missing,
                # it means the admin intentionally deleted it! Do NOT recreate it!
                if is_already_seeded:
                    logger.info(f"[COURSES] Default course {slug} missing but initial seed complete. Skipping recreation.")
                    continue

                course = Course(item)
                course.save()
                cid = str(course.id)
            else:
                cid = str(existing["_id"])
                # Update course metadata with fresh community curated data
                update_fields = {
                    "title": item.get("title"),
                    "category": item.get("category"),
                    "language": item.get("language", "English"),
                    "difficulty": item.get("difficulty"),
                    "estimated_duration": item.get("estimated_duration"),
                    "instructor": item.get("instructor"),
                    "youtube_url": item.get("youtube_url"),
                    "thumbnail_url": item.get("thumbnail_url"),
                    "description": item.get("description"),
                    "learning_objectives": item.get("learning_objectives", [])
                }
                db.courses.update_one({"_id": existing["_id"]}, {"$set": update_fields})

            # Ensure all 3 milestone assignments exist for this course
            for m in milestones:
                step = int(m.get("step_number", 1))
                existing_asg = db.assignments.find_one({
                    "$or": [
                        {"course_id": cid, "step_number": step},
                        {"course_id": _to_obj_id(cid), "step_number": step}
                    ]
                })
                if not existing_asg:
                    m_data = dict(m)
                    m_data["course_id"] = cid
                    asg = Assignment(m_data)
                    asg.save()
                else:
                    # Update test cases and evaluation type
                    db.assignments.update_one(
                        {"_id": existing_asg["_id"]},
                        {"$set": {
                            "title": m.get("title"),
                            "step_number": step,
                            "total_steps": int(m.get("total_steps", 3)),
                            "evaluation_type": m.get("evaluation_type"),
                            "target_function_name": m.get("target_function_name", "solution"),
                            "starter_code": m.get("starter_code", ""),
                            "test_cases": m.get("test_cases", []),
                            "required_keywords": m.get("required_keywords", []),
                            "problem_statement": m.get("problem_statement"),
                            "short_description": m.get("short_description"),
                            "is_deployment_required": bool(m.get("is_deployment_required", False))
                        }}
                    )

        # Mark seeded so subsequent restarts respect admin course deletions
        db.platform_settings.update_one(
            {"key": "default_courses_seeded"},
            {"$set": {"key": "default_courses_seeded", "seeded_at": datetime.now(timezone.utc)}},
            upsert=True
        )

        logger.info(f"[COURSES] Ensured default curated courses and progressive milestone assignments are registered.")
    except Exception as e:
        logger.warning(f"[COURSES INITIALIZATION WARNING] Could not seed default courses: {e}")


# Legacy compatibility exports
class _DummyDB:
    """Mock Flask-SQLAlchemy extension API for seamless route compatibility."""
    def init_app(self, app):
        get_db()
    def create_all(self):
        get_db()
    def drop_all(self):
        # Protect real MongoDB deployments from accidental collection drops
        if _mongo_client is not None and type(_mongo_client).__module__.startswith("pymongo"):
            if os.getenv("ALLOW_DESTRUCTIVE_DROP") != "1":
                logger.error("[SECURITY GUARD] Refusing to drop real MongoDB collections without ALLOW_DESTRUCTIVE_DROP=1.")
                return
        db = get_db()
        for col in ["users", "skills", "swap_requests", "connections", "sessions", "ratings", "badges", "courses", "assignments", "enrollments", "submissions", "reviews", "certificates"]:
            try:
                db[col].drop()
            except Exception:
                pass
        init_indexes(db)
    @property
    def session(self):
        class _SessionMock:
            def add(self, obj):
                if hasattr(obj, "save"):
                    obj.save()
            def commit(self):
                pass
            def flush(self):
                pass
            def delete(self, obj):
                if hasattr(obj, "delete"):
                    obj.delete()
        return _SessionMock()

db = _DummyDB()
