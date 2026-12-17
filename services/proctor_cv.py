"""OpenCV-based exam proctoring: reference face capture, live face verification, and auto-cleanup."""
import base64
import os
import re

import cv2
import numpy as np

_REF_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "instance", "proctor_refs")
)
_FACE_CASCADE = None


def _get_face_cascade():
    global _FACE_CASCADE
    if _FACE_CASCADE is None:
        cascade_path = os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml")
        _FACE_CASCADE = cv2.CascadeClassifier(cascade_path)
    return _FACE_CASCADE


def _safe_ref_path(attempt_id):
    safe_id = re.sub(r"[^a-zA-Z0-9_-]", "", str(attempt_id or ""))
    if not safe_id:
        return None
    os.makedirs(_REF_DIR, exist_ok=True)
    return os.path.join(_REF_DIR, f"{safe_id}.jpg")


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


def _detect_faces(gray):
    cascade = _get_face_cascade()
    if cascade.empty():
        return []
    faces = cascade.detectMultiScale(
        gray,
        scaleFactor=1.15,
        minNeighbors=5,
        minSize=(30, 30),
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


def save_reference_photo(attempt_id, b64_data):
    """
    Validates that exactly one face is visible in the student's capture
    and saves the reference photo to instance/proctor_refs/<attempt_id>.jpg.
    Returns (ok: bool, message: str, face_count: int).
    """
    img = _decode_b64_image(b64_data)
    if img is None:
        return False, "Could not decode camera photo. Please try again.", 0

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    faces = _detect_faces(gray)
    if len(faces) == 0:
        return False, "No face detected. Please face the camera clearly in good lighting.", 0
    if len(faces) > 1:
        return False, f"{len(faces)} faces detected. Only the candidate should be in frame.", len(faces)

    path = _safe_ref_path(attempt_id)
    if not path:
        return False, "Invalid attempt reference.", 0

    # Downscale to max 320px wide to keep disk usage tiny (~8-15 KB per student)
    h, w = img.shape[:2]
    if w > 320:
        scale = 320.0 / w
        img = cv2.resize(img, (320, int(h * scale)))
    cv2.imwrite(path, img, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
    return True, "Reference photo captured and verified.", 1


def delete_reference_photo(attempt_id):
    """Deletes the temporary reference photo after the test ends to recover storage."""
    path = _safe_ref_path(attempt_id)
    if path and os.path.exists(path):
        try:
            os.remove(path)
            return True
        except OSError:
            return False
    return False


def analyze_exam_frame(attempt_id, b64_data):
    """
    Analyzes a live webcam frame against the stored reference photo.
    Returns dict with face_count, multiple_faces, no_face, face_match, similarity.
    """
    img = _decode_b64_image(b64_data)
    if img is None:
        return {"ok": False, "error": "invalid_frame", "face_count": 0, "multiple_faces": False, "no_face": True, "face_match": None, "similarity": 0.0}

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    faces = _detect_faces(gray)
    face_count = len(faces)

    if face_count == 0:
        return {"ok": True, "face_count": 0, "multiple_faces": False, "no_face": True, "face_match": None, "similarity": 0.0}

    if face_count >= 2:
        return {"ok": True, "face_count": face_count, "multiple_faces": True, "no_face": False, "face_match": False, "similarity": 0.0}

    # Exactly 1 face: compare with stored reference photo if available
    ref_path = _safe_ref_path(attempt_id)
    if not ref_path or not os.path.exists(ref_path):
        return {"ok": True, "face_count": 1, "multiple_faces": False, "no_face": False, "face_match": True, "similarity": 1.0}

    ref_img = cv2.imread(ref_path)
    if ref_img is None:
        return {"ok": True, "face_count": 1, "multiple_faces": False, "no_face": False, "face_match": True, "similarity": 1.0}

    ref_gray = cv2.cvtColor(ref_img, cv2.COLOR_BGR2GRAY)
    ref_faces = _detect_faces(ref_gray)
    if not ref_faces:
        return {"ok": True, "face_count": 1, "multiple_faces": False, "no_face": False, "face_match": True, "similarity": 1.0}

    largest_live = max(faces, key=lambda b: int(b[2]) * int(b[3]))
    largest_ref = max(ref_faces, key=lambda b: int(b[2]) * int(b[3]))
    similarity = _compare_faces(ref_gray, largest_ref, gray, largest_live)
    face_match = similarity >= 0.42

    return {
        "ok": True,
        "face_count": 1,
        "multiple_faces": False,
        "no_face": False,
        "face_match": face_match,
        "similarity": similarity,
    }
