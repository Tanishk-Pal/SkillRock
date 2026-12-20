"""Tanx StudyHub MongoDB model (`study_materials` collection).

Reuses SkillRock's existing `academic_subjects` collection (`AcademicSubject`) so
unit tests and StudyHub stay unified on one canonical subject catalog.
"""
from datetime import datetime, timezone
from models.mongo import get_db, _to_obj_id

MATERIAL_TYPES = [
    "Notes",
    "Assignments",
    "Question Papers",
    "Practical Files",
    "Other Study Materials",
]

VISIBILITY_MODES = [
    ("college_wide", "College-wide"),
    ("batch_specific", "Batch-specific (Same Year / Branch)"),
]


def format_file_size(num_bytes):
    try:
        n = float(num_bytes or 0)
    except (TypeError, ValueError):
        return "0 B"
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024.0 or unit == "GB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024.0
    return f"{n:.1f} GB"


class StudyMaterial:
    collection_name = "study_materials"

    def __init__(self, data=None):
        self._data = data or {}
        self._id = self._data.get("_id")
        self.id = str(self._id) if self._id else str(self._data.get("id", ""))
        self.title = (self._data.get("title") or "").strip()
        self.description = (self._data.get("description") or "").strip()

        self.subject_id = str(self._data.get("subject_id") or "")
        self.subject_name = (self._data.get("subject_name") or "").strip()
        self.subject_code = (self._data.get("subject_code") or "").strip()
        try:
            self.semester = int(self._data.get("semester") or 1)
        except (TypeError, ValueError):
            self.semester = 1
        self.department = (self._data.get("department") or "").strip()
        self.unit = (self._data.get("unit") or "").strip()

        mtype = (self._data.get("material_type") or "Notes").strip()
        self.material_type = mtype if mtype in MATERIAL_TYPES else "Other Study Materials"

        fobj = self._data.get("file") or {}
        self.file = {
            "original_name": fobj.get("original_name", ""),
            "storage_path": fobj.get("storage_path", ""),
            "optimized_storage_path": fobj.get("optimized_storage_path", ""),
            "provider_id": fobj.get("provider_id", "supabase_primary") or "supabase_primary",
            "bucket_id": fobj.get("bucket_id", "skillrock-study-materials") or "skillrock-study-materials",
            "upload_status": fobj.get("upload_status", "completed") or "completed",
            "processing_status": fobj.get("processing_status", "ready") or "ready",
            "file_type": (fobj.get("file_type") or "").lower(),
            "mime_type": fobj.get("mime_type", "application/octet-stream"),
            "file_size": int(fobj.get("file_size") or 0),
            "optimized_file_size": int(fobj.get("optimized_file_size") or 0),
        }
        self.year_id = str(self._data.get("year_id") or f"year_{max(1, (self.semester + 1) // 2)}")

        self.uploaded_by = str(self._data.get("uploaded_by") or "")
        self.uploader_name = (self._data.get("uploader_name") or "Faculty").strip()
        self.uploader_role = (self._data.get("uploader_role") or "teacher").strip()
        self.college = (self._data.get("college") or "").strip()

        asg = self._data.get("assignment") or {}
        self.due_date = asg.get("due_date") if isinstance(asg, dict) else None

        vis = (self._data.get("visibility") or "college_wide").strip()
        self.visibility = vis if vis in ("college_wide", "batch_specific") else "college_wide"
        self.batch_year = str(self._data.get("batch_year") or "").strip()
        self.is_published = bool(self._data.get("is_published", False))
        self.download_count = int(self._data.get("download_count") or 0)

        self.created_at = self._data.get("created_at") or datetime.now(timezone.utc)
        self.updated_at = self._data.get("updated_at") or datetime.now(timezone.utc)
        self.expires_at = self._data.get("expires_at")
        self.expiry_notified_at = self._data.get("expiry_notified_at")
        self.cleanup_attempts = int(self._data.get("cleanup_attempts") or 0)
        self.cleanup_last_error = (self._data.get("cleanup_last_error") or "").strip()
        self.cleanup_last_attempt_at = self._data.get("cleanup_last_attempt_at")

    @property
    def expires_at_utc(self):
        dt = self.expires_at
        if dt is None:
            return None
        if isinstance(dt, str):
            try:
                dt = datetime.fromisoformat(dt.replace("Z", "+00:00"))
            except ValueError:
                return None
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)

    @property
    def is_expired(self):
        exp = self.expires_at_utc
        if exp is None:
            return False
        return datetime.now(timezone.utc) >= exp

    @property
    def days_until_expiry(self):
        exp = self.expires_at_utc
        if exp is None:
            return None
        delta = (exp - datetime.now(timezone.utc)).total_seconds()
        return max(0, int((delta + 86399) // 86400)) if delta > 0 else 0

    @property
    def expires_at_label(self):
        exp = self.expires_at_utc
        if exp is None:
            return "—"
        return exp.strftime("%d %b %Y")

    @property
    def file_size_label(self):
        return format_file_size(self.file.get("file_size", 0))

    @property
    def file_ext_upper(self):
        return (self.file.get("file_type") or "FILE").upper()

    @property
    def due_date_str(self):
        dt = self.due_date
        if not dt:
            return ""
        if isinstance(dt, str):
            return dt[:10]
        try:
            return dt.strftime("%Y-%m-%d")
        except Exception:
            return ""

    @property
    def created_at_label(self):
        dt = self.created_at
        if isinstance(dt, str):
            return dt[:10]
        try:
            return dt.strftime("%d %b %Y")
        except Exception:
            return ""

    def to_public_dict(self):
        """Serializes metadata safely for API responses (omits internal storage_path)."""
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "subject_id": self.subject_id,
            "subject_name": self.subject_name,
            "subject_code": self.subject_code,
            "semester": self.semester,
            "department": self.department,
            "unit": self.unit,
            "material_type": self.material_type,
            "file": {
                "original_name": self.file.get("original_name", ""),
                "file_type": self.file.get("file_type", ""),
                "file_size": self.file.get("file_size", 0),
                "file_size_label": self.file_size_label,
            },
            "uploader_name": self.uploader_name,
            "uploader_role": self.uploader_role,
            "due_date": self.due_date_str,
            "visibility": self.visibility,
            "is_published": self.is_published,
            "download_count": self.download_count,
            "created_at": self.created_at_label,
            "expires_at": self.expires_at_utc.isoformat() if self.expires_at_utc else "",
            "expires_at_label": self.expires_at_label,
            "days_until_expiry": self.days_until_expiry,
            "is_expired": self.is_expired,
        }

    def save(self):
        database = get_db()
        self.updated_at = datetime.now(timezone.utc)
        if self.expires_at is None:
            from services.studyhub_retention import compute_expiration_date
            self.expires_at = compute_expiration_date(self.created_at)
        data = {
            "title": self.title,
            "description": self.description,
            "subject_id": self.subject_id,
            "subject_name": self.subject_name,
            "subject_code": self.subject_code,
            "semester": int(self.semester),
            "year_id": self.year_id,
            "department": self.department,
            "unit": self.unit,
            "material_type": self.material_type,
            "file": self.file,
            "uploaded_by": self.uploaded_by,
            "uploader_name": self.uploader_name,
            "uploader_role": self.uploader_role,
            "college": self.college,
            "assignment": {"due_date": self.due_date} if self.due_date else {},
            "visibility": self.visibility,
            "batch_year": self.batch_year,
            "is_published": self.is_published,
            "download_count": self.download_count,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "expires_at": self.expires_at_utc,
            "expiry_notified_at": self.expiry_notified_at,
            "cleanup_attempts": self.cleanup_attempts,
            "cleanup_last_error": self.cleanup_last_error,
            "cleanup_last_attempt_at": self.cleanup_last_attempt_at,
        }
        if self._id:
            database[self.collection_name].update_one({"_id": self._id}, {"$set": data})
        else:
            res = database[self.collection_name].insert_one(data)
            self._id = res.inserted_id
            self.id = str(self._id)
        return self

    def delete(self):
        if self._id:
            get_db()[self.collection_name].delete_one({"_id": self._id})

    def increment_downloads(self):
        if self._id:
            get_db()[self.collection_name].update_one(
                {"_id": self._id}, {"$inc": {"download_count": 1}}
            )
            self.download_count += 1

    @classmethod
    def get_by_id(cls, mid):
        obj_id = _to_obj_id(mid)
        if not obj_id:
            return None
        doc = get_db()[cls.collection_name].find_one({"_id": obj_id})
        return cls(doc) if doc else None


def _norm_college_str(val):
    return " ".join(str(val or "").strip().lower().split())


def _canon_branch_studyhub(val):
    s = " ".join(str(val or "").replace("&", " and ").strip().lower().split())
    s = s.replace("(", " ").replace(")", " ").replace("-", " ")
    s = " ".join(s.split())
    aliases = {
        "cse": "cse",
        "cs": "cse",
        "computer science": "cse",
        "computer science and engineering": "cse",
        "it": "it",
        "information technology": "it",
        "ece": "ece",
        "electronics and communication": "ece",
        "electronics and communication engineering": "ece",
        "ee": "ee",
        "eee": "ee",
        "electrical": "ee",
        "electrical engineering": "ee",
        "electrical and electronics": "ee",
        "me": "me",
        "mechanical": "me",
        "mechanical engineering": "me",
        "ce": "ce",
        "civil": "ce",
        "civil engineering": "ce",
        "ai": "aiml",
        "aiml": "aiml",
        "ai and ml": "aiml",
        "ai ml": "aiml",
        "artificial intelligence": "aiml",
        "artificial intelligence and machine learning": "aiml",
        "artificial intelligence and ml": "aiml",
        "ai and machine learning": "aiml",
        "cse aiml": "aiml",
        "cse ai and ml": "aiml",
        "cse ai ml": "aiml",
        "cs aiml": "aiml",
        "aiml engineering": "aiml",
        "ds": "ds",
        "data science": "ds",
    }
    return aliases.get(s, s)


def can_student_access_material(user, material):
    """Authoritative HOD-approval, college, and class encapsulation check for StudyHub access."""
    if not user or not material:
        return False
    if getattr(user, "is_admin", False):
        return True
    if getattr(user, "is_teacher", False) or getattr(user, "is_hod", False):
        if str(material.uploaded_by) == str(user.id):
            return True
        if not material.is_published or material.is_expired:
            return False
        u_col = _norm_college_str(
            getattr(user, "hod_college", "") or getattr(user, "college", "")
        )
        m_col = _norm_college_str(material.college)
        if m_col and m_col not in ("all", "all colleges"):
            return bool(u_col and u_col == m_col)
        return True

    if not material.is_published or material.is_expired:
        return False

    # Student must be accepted by their College HOD / Teacher before viewing StudyHub notes
    if getattr(user, "hod_approval_status", "not_submitted") != "approved":
        return False

    # College encapsulation: if material belongs to a college, student's college must match
    user_college = _norm_college_str(getattr(user, "college", ""))
    mat_college = _norm_college_str(material.college)
    if mat_college and mat_college not in ("all", "all colleges"):
        if not user_college or mat_college != user_college:
            return False

    # Class encapsulation (Branch + Academic Year) for batch-specific resources
    if material.visibility == "batch_specific":
        user_branch = _canon_branch_studyhub(getattr(user, "branch", ""))
        mat_dept = _canon_branch_studyhub(material.department)
        if mat_dept and mat_dept not in ("", "all", "all branches", "general"):
            if not user_branch or user_branch != mat_dept:
                return False
        if material.batch_year and str(material.batch_year).lower() != "all":
            u_yr_num = getattr(user, "academic_year_num", None)
            if u_yr_num in (1, 2, 3, 4):
                u_digits = str(u_yr_num)
            else:
                u_yr = str(getattr(user, "year", "") or "")
                u_digits = "".join(ch for ch in u_yr if ch.isdigit())[:1]
                if not u_digits and getattr(user, "semester", None):
                    try:
                        u_digits = str((int(user.semester) + 1) // 2)
                    except (TypeError, ValueError):
                        u_digits = ""
            if not u_digits or u_digits != str(material.batch_year):
                return False
    return True
