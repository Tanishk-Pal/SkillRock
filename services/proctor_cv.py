"""OpenCV-based exam proctoring: reference face capture, live face verification, and auto-cleanup.

Stores a tiny compressed reference JPEG (~3-6 KB) temporarily inside MongoDB on the active
`college_assessment_attempts` document (`proctor_ref_b64`) so it works reliably across
multiple Render workers / restarts (where local disk is ephemeral), and `$unset`s it
immediately when the exam ends to recover 100% of storage space.
"""
import base64
import os

import cv2
import numpy as np
from bson import ObjectId

_FACE_CASCADE = None


def _get_face_cascade():
    global _FACE_CASCADE
    if _FACE_CASCADE is not None:
        return _FACE_CASCADE
    if not hasattr(cv2, "CascadeClassifier") or not hasattr(cv2, "data"):
        return None
    cascade_path = os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml")
    if not os.path.exists(cascade_path):
        return None
    cascade = cv2.CascadeClassifier(cascade_path)
    if cascade.empty():
        return None
    _FACE_CASCADE = cascade
    return _FACE_CASCADE


def _decode_b64_image(b64_data):
    """Decodes a data-URL or raw base64 JPEG/PNG string into an OpenCV BGR image."""
    if not b64_data or not isinstance(b64_data, str):
        return None
    raw = b64_data.split(",", 1)[1] if "," in b64_data else b64_data
    try:
        img_bytes = base64.b64decode(raw, validate=False)
        arr = np.frombuffer(img_bytes, dtype=np.uint8)
        img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        return img
    except Exception:
        return None


def _encode_compact_jpeg_b64(img, max_w=200, quality=65):
    """Downscales and JPEG-compresses an image to ~3-6 KB base64 string."""
    h, w = img.shape[:2]
    if w > max_w and w > 0:
        scale = float(max_w) / w
        img = cv2.resize(img, (max_w, max(1, int(h * scale))))
    ok, buf = cv2.imencode(".jpg", img, [int(cv2.IMWRITE_JPEG_QUALITY), quality])
    if not ok:
        return ""
    return base64.b64encode(buf.tobytes()).decode("ascii")


def _is_covered_or_blank(gray):
    """Detects a uniform solid-color frame (e.g., closed privacy shutter / virtual cam)."""
    if gray is None or gray.size == 0:
        return True
    return float(np.std(gray)) < 8.0


def _detect_faces(gray):
    cascade = _get_face_cascade()
    if cascade is None:
        return []
    faces = cascade.detectMultiScale(
        gray,
        scaleFactor=1.12,
        minNeighbors=4,
        minSize=(28, 28),
    )
    if faces is None or len(faces) == 0:
        return []
    return list(faces)


def _extract_face_signature(gray, box):
    """Extracts a lighting-normalized 64x64 face crop and 4x4 spatial histogram."""
    x, y, w, h = [int(v) for v in box]
    roi = gray[max(0, y):y + h, max(0, x):x + w]
    if roi.size == 0:
        return None, None
    face_64 = cv2.resize(roi, (64, 64))
    face_eq = cv2.equalizeHist(face_64)

    hists = []
    for r in range(4):
        for c in range(4):
            patch = face_eq[r * 16:(r + 1) * 16, c * 16:(c + 1) * 16]
            hist = cv2.calcHist([patch], [0], None, [16], [0, 256])
            cv2.normalize(hist, hist)
            hists.append(hist)
    full_hist = np.vstack(hists).astype(np.float32)
    return face_eq, full_hist


def _compare_faces(gray_a, box_a, gray_b, box_b):
    """Returns similarity score in [0.0, 1.0] between two detected faces."""
    face_a, hist_a = _extract_face_signature(gray_a, box_a)
    face_b, hist_b = _extract_face_signature(gray_b, box_b)
    if face_a is None or face_b is None:
        return 0.0
    hist_corr = float(cv2.compareHist(hist_a, hist_b, cv2.HISTCMP_CORREL))
    hist_score = max(0.0, min(1.0, (hist_corr + 1.0) / 2.0))

    tmpl_res = cv2.matchTemplate(face_a, face_b, cv2.TM_CCOEFF_NORMED)
    tmpl_score = max(0.0, min(1.0, (float(tmpl_res[0][0]) + 1.0) / 2.0))

    return round(0.6 * hist_score + 0.4 * tmpl_score, 4)


def _attempt_query(attempt_id):
    try:
        return {"_id": ObjectId(str(attempt_id))}
    except Exception:
        return {"_id": str(attempt_id)}


def _get_db():
    from models.mongo import get_db
    return get_db()


def has_reference_photo(attempt_id):
    """Checks whether a temporary reference photo is stored for this attempt."""
    try:
        doc = _get_db().college_assessment_attempts.find_one(
            _attempt_query(attempt_id), {"proctor_ref_b64": 1}
        )
        return bool(doc and doc.get("proctor_ref_b64"))
    except Exception:
        return False


def validate_photo(b64_data):
    """
    Validates a pre-exam webcam capture (without storing it).
    Returns dict: {ok, face_count, message}.
    """
    if _get_face_cascade() is None:
        return {
            "ok": False,
            "face_count": 0,
            "error": "opencv_unavailable",
            "message": "Face detector is temporarily unavailable on server. Please contact admin.",
        }
    img = _decode_b64_image(b64_data)
    if img is None:
        return {"ok": False, "face_count": 0, "message": "Could not read camera photo. Please try again."}

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    if _is_covered_or_blank(gray):
        return {
            "ok": False,
            "face_count": 0,
            "message": "Camera feed looks blank or covered (solid color). Please open your camera shutter or switch camera.",
        }

    faces = _detect_faces(gray)
    if len(faces) == 0:
        return {"ok": False, "face_count": 0, "message": "No face detected. Face the camera clearly in good lighting."}
    if len(faces) > 1:
        return {"ok": False, "face_count": len(faces), "message": f"{len(faces)} faces detected. Only you should be visible."}
    return {"ok": True, "face_count": 1, "message": "Face verified! You can start the test."}


def save_reference_photo(attempt_id, b64_data):
    """
    Validates that exactly one face is visible and stores a tiny compressed JPEG
    temporarily in MongoDB (`college_assessment_attempts.proctor_ref_b64`).
    Returns (ok: bool, message: str, face_count: int).
    """
    img = _decode_b64_image(b64_data)
    if img is None:
        return False, "Could not decode camera photo. Please try again.", 0

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    if _is_covered_or_blank(gray):
        return False, "Camera feed looks blank or covered. Please open your camera shutter or switch camera.", 0

    faces = _detect_faces(gray)
    if len(faces) == 0:
        return False, "No face detected. Please face the camera clearly in good lighting.", 0
    if len(faces) > 1:
        return False, f"{len(faces)} faces detected. Only the candidate should be in frame.", len(faces)

    compact_b64 = _encode_compact_jpeg_b64(img, max_w=200, quality=65)
    if not compact_b64:
        return False, "Could not compress reference photo.", 0

    try:
        _get_db().college_assessment_attempts.update_one(
            _attempt_query(attempt_id),
            {"$set": {"proctor_ref_b64": compact_b64}},
        )
    except Exception:
        return False, "Could not store temporary reference photo.", 0
    return True, "Reference photo captured and verified.", 1


def delete_reference_photo(attempt_id):
    """Deletes (unsets) the temporary reference photo from MongoDB after the test ends."""
    try:
        res = _get_db().college_assessment_attempts.update_one(
            _attempt_query(attempt_id),
            {"$unset": {"proctor_ref_b64": ""}},
        )
        return res.modified_count > 0
    except Exception:
        return False


def analyze_exam_frame(attempt_id, b64_data):
    """
    Analyzes a live webcam frame against the stored MongoDB reference photo.
    Returns dict with face_count, multiple_faces, no_face, face_match, similarity.
    """
    img = _decode_b64_image(b64_data)
    if img is None:
        return {
            "ok": False,
            "error": "invalid_frame",
            "face_count": 0,
            "multiple_faces": False,
            "no_face": True,
            "face_match": None,
            "similarity": 0.0,
        }

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    if _is_covered_or_blank(gray):
        return {
            "ok": True,
            "face_count": 0,
            "multiple_faces": False,
            "no_face": True,
            "covered": True,
            "face_match": None,
            "similarity": 0.0,
        }

    faces = _detect_faces(gray)
    face_count = len(faces)

    if face_count == 0:
        return {"ok": True, "face_count": 0, "multiple_faces": False, "no_face": True, "face_match": None, "similarity": 0.0}

    if face_count >= 2:
        return {"ok": True, "face_count": face_count, "multiple_faces": True, "no_face": False, "face_match": False, "similarity": 0.0}

    # Exactly 1 face: load stored reference photo from MongoDB and compare
    try:
        doc = _get_db().college_assessment_attempts.find_one(
            _attempt_query(attempt_id), {"proctor_ref_b64": 1}
        )
        ref_b64 = doc.get("proctor_ref_b64") if doc else ""
    except Exception:
        ref_b64 = ""

    if not ref_b64:
        return {"ok": True, "face_count": 1, "multiple_faces": False, "no_face": False, "face_match": True, "similarity": 1.0}

    ref_img = _decode_b64_image(ref_b64)
    if ref_img is None:
        return {"ok": True, "face_count": 1, "multiple_faces": False, "no_face": False, "face_match": True, "similarity": 1.0}

    ref_gray = cv2.cvtColor(ref_img, cv2.COLOR_BGR2GRAY)
    ref_faces = _detect_faces(ref_gray)
    if not ref_faces:
        return {"ok": True, "face_count": 1, "multiple_faces": False, "no_face": False, "face_match": True, "similarity": 1.0}

    largest_live = max(faces, key=lambda b: int(b[2]) * int(b[3]))
    largest_ref = max(ref_faces, key=lambda b: int(b[2]) * int(b[3]))
    similarity = _compare_faces(ref_gray, largest_ref, gray, largest_live)
    face_match = similarity >= 0.45

    return {
        "ok": True,
        "face_count": 1,
        "multiple_faces": False,
        "no_face": False,
        "face_match": face_match,
        "similarity": similarity,
    }
