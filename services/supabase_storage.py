"""Private Supabase Storage REST client for Tanx StudyHub.

Uses server-side credentials only (`SUPABASE_SERVICE_ROLE_KEY` preferred for private
bucket access; falls back to `SUPABASE_PUBLISHABLE_KEY` if explicitly permitted by RLS).
Never hardcodes credentials and never exposes keys to client templates.
"""
import logging
import os
import re
import uuid
from datetime import datetime, timezone

import requests
from flask import current_app

logger = logging.getLogger(__name__)

ALLOWED_EXTENSIONS = {
    "pdf": "application/pdf",
    "doc": "application/msword",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "png": "image/png",
}

ALLOWED_MIME_TYPES = set(ALLOWED_EXTENSIONS.values()) | {
    "application/octet-stream",  # Some browsers send generic MIME for .doc/.docx
}

# Lightweight magic-byte signatures to catch disguised executables
_MAGIC_SIGNATURES = {
    "pdf": (b"%PDF-",),
    "png": (b"\x89PNG\r\n\x1a\n",),
    "jpg": (b"\xff\xd8\xff",),
    "jpeg": (b"\xff\xd8\xff",),
    "docx": (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08"),
    "doc": (b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1",),
}


def get_supabase_config():
    """Returns dict with url, bucket, max_bytes, key, and key_kind ('service_role'|'publishable'|'none')."""
    try:
        url = (current_app.config.get("SUPABASE_URL") or "").strip().rstrip("/")
        svc = (current_app.config.get("SUPABASE_SERVICE_ROLE_KEY") or "").strip()
        pub = (current_app.config.get("SUPABASE_PUBLISHABLE_KEY") or "").strip()
        bucket = (current_app.config.get("SUPABASE_STUDYHUB_BUCKET") or "skillrock-study-materials").strip()
        max_mb = int(current_app.config.get("STUDYHUB_MAX_UPLOAD_MB") or 40)
    except RuntimeError:
        url = (os.getenv("SUPABASE_URL") or os.getenv("NEXT_PUBLIC_SUPABASE_URL") or "").strip().rstrip("/")
        svc = (
            os.getenv("SUPABASE_SERVICE_ROLE_KEY")
            or os.getenv("SUPABASE_SECRET_KEY")
            or ""
        ).strip()
        pub = (
            os.getenv("SUPABASE_PUBLISHABLE_KEY")
            or os.getenv("NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY")
            or os.getenv("SUPABASE_ANON_KEY")
            or ""
        ).strip()
        bucket = (os.getenv("SUPABASE_STUDYHUB_BUCKET") or "skillrock-study-materials").strip()
        max_mb = int(os.getenv("STUDYHUB_MAX_UPLOAD_MB") or 40)

    if svc:
        key, kind = svc, "service_role"
    elif pub:
        key, kind = pub, "publishable"
    else:
        key, kind = "", "none"
    return {
        "url": url,
        "bucket": bucket,
        "max_bytes": max(1, max_mb) * 1024 * 1024,
        "max_mb": max(1, max_mb),
        "key": key,
        "key_kind": kind,
        "is_configured": bool(url and key),
        "has_service_role": bool(url and svc),
    }


def _auth_headers(key, content_type=None):
    headers = {
        "apikey": key,
        "Authorization": f"Bearer {key}",
    }
    if content_type:
        headers["Content-Type"] = content_type
    return headers


def sanitize_filename(filename):
    base = os.path.basename(str(filename or "file")).strip()
    stem, ext = os.path.splitext(base)
    clean_stem = re.sub(r"[^a-zA-Z0-9._-]+", "_", stem).strip("._-") or "document"
    clean_ext = ext.lower().lstrip(".")
    return clean_stem[:80], clean_ext


def validate_upload_file(file_storage, max_bytes=None):
    """Validates extension, MIME type, magic bytes, and size limit.

    Returns (ok: bool, info_or_error: dict|str).
    """
    if not file_storage or not getattr(file_storage, "filename", ""):
        return False, "Please select a file to upload."

    cfg = get_supabase_config()
    limit_bytes = max_bytes if max_bytes is not None else cfg["max_bytes"]
    clean_stem, ext = sanitize_filename(file_storage.filename)
    if ext not in ALLOWED_EXTENSIONS:
        return False, "Unsupported file type. Allowed formats: PDF, DOC, DOCX, JPG, JPEG, PNG."

    stream = file_storage.stream
    stream.seek(0, os.SEEK_END)
    size = stream.tell()
    stream.seek(0)
    if size <= 0:
        return False, "The uploaded file is empty."
    if size > limit_bytes:
        return False, f"File exceeds maximum allowed size of {cfg['max_mb']} MB."

    raw_mime = (file_storage.mimetype or "").strip().lower()
    if raw_mime and raw_mime not in ALLOWED_MIME_TYPES:
        return False, f"Unsupported MIME type ({raw_mime}). Allowed: PDF, DOC, DOCX, JPG, JPEG, PNG."

    head = stream.read(1024)
    stream.seek(0)
    if ext == "pdf":
        if b"%PDF-" not in head:
            return False, "File content does not match the .PDF format."
    else:
        expected_sigs = _MAGIC_SIGNATURES.get(ext, ())
        if expected_sigs and not any(head.startswith(sig) for sig in expected_sigs):
            return False, f"File content does not match the .{ext.upper()} format."

    data = stream.read()
    stream.seek(0)
    canonical_mime = ALLOWED_EXTENSIONS[ext]
    return True, {
        "original_name": f"{clean_stem}.{ext}",
        "ext": ext,
        "mime_type": canonical_mime,
        "file_size": len(data),
        "data": data,
    }


def build_storage_path(semester, subject_code, original_name):
    """Generates a collision-free, non-guessable private storage path."""
    now = datetime.now(timezone.utc)
    safe_subj = re.sub(r"[^a-zA-Z0-9_-]", "", str(subject_code or "GEN")).upper()[:16] or "GEN"
    clean_stem, ext = sanitize_filename(original_name)
    unique = uuid.uuid4().hex[:12]
    return f"sem-{int(semester or 0)}/{safe_subj}/{now.strftime('%Y%m')}/{unique}_{clean_stem}.{ext}"


def _extract_supabase_error(resp):
    try:
        j = resp.json() or {}
        return str(j.get("message") or j.get("error") or resp.text[:160] or "")
    except Exception:
        return str(resp.text[:160] or "")


def ensure_private_bucket():
    """Creates the private Supabase Storage bucket if missing (requires service_role/secret key)."""
    cfg = get_supabase_config()
    if not cfg["has_service_role"]:
        return False, "SUPABASE_SERVICE_ROLE_KEY / SUPABASE_SECRET_KEY is required to auto-create the private bucket."
    endpoint = f"{cfg['url']}/storage/v1/bucket"
    try:
        resp = requests.get(f"{endpoint}/{cfg['bucket']}", headers=_auth_headers(cfg["key"]), timeout=12)
        if resp.status_code == 200:
            return True, "Bucket already exists."
        create_resp = requests.post(
            endpoint,
            headers=_auth_headers(cfg["key"], "application/json"),
            json={"id": cfg["bucket"], "name": cfg["bucket"], "public": False},
            timeout=15,
        )
        if create_resp.status_code in (200, 201, 409):
            return True, "Private bucket created."
        return False, f"Bucket setup returned HTTP {create_resp.status_code}: {_extract_supabase_error(create_resp)}"
    except Exception as exc:
        logger.warning("ensure_private_bucket error: %s", exc)
        return False, "Could not reach Supabase Storage API."


def upload_file(storage_path, file_bytes, content_type):
    """Uploads bytes to the private Supabase Storage bucket. Auto-creates private bucket if missing."""
    cfg = get_supabase_config()
    if not cfg["is_configured"]:
        return False, "Supabase Storage is not configured. Set SUPABASE_URL and SUPABASE_SECRET_KEY in .env."
    endpoint = f"{cfg['url']}/storage/v1/object/{cfg['bucket']}/{storage_path.lstrip('/')}"
    headers = _auth_headers(cfg["key"], content_type or "application/octet-stream")
    headers["x-upsert"] = "false"
    try:
        resp = requests.post(endpoint, headers=headers, data=file_bytes, timeout=45)
        if resp.status_code in (200, 201):
            return True, ""

        detail = _extract_supabase_error(resp)
        if resp.status_code in (400, 404) and ("bucket not found" in detail.lower() or "nosuchbucket" in detail.lower()):
            b_ok, b_msg = ensure_private_bucket()
            if b_ok:
                retry = requests.post(endpoint, headers=headers, data=file_bytes, timeout=45)
                if retry.status_code in (200, 201):
                    return True, ""
                detail = _extract_supabase_error(retry)
                resp = retry
            else:
                return False, f"Private bucket '{cfg['bucket']}' not found and auto-create failed: {b_msg}"

        msg = f"Storage upload failed (HTTP {resp.status_code}): {detail}" if detail else f"Storage upload failed (HTTP {resp.status_code})."
        if resp.status_code in (401, 403) and not cfg["has_service_role"]:
            msg += " Configure SUPABASE_SECRET_KEY on the backend for private bucket uploads."
        return False, msg
    except Exception as exc:
        logger.warning("Supabase upload_file error: %s", exc)
        return False, "Could not connect to Supabase Storage to upload the file."


def delete_file(storage_path):
    """Deletes an object from the private Supabase Storage bucket. Returns (ok, error_msg)."""
    if not storage_path:
        return True, ""
    cfg = get_supabase_config()
    if not cfg["is_configured"]:
        return False, "Supabase Storage not configured."
    endpoint = f"{cfg['url']}/storage/v1/object/{cfg['bucket']}"
    try:
        resp = requests.delete(
            endpoint,
            headers=_auth_headers(cfg["key"], "application/json"),
            json={"prefixes": [storage_path.lstrip("/")]},
            timeout=20,
        )
        if resp.status_code in (200, 204):
            return True, ""
        return False, f"Storage delete failed (HTTP {resp.status_code})."
    except Exception as exc:
        logger.warning("Supabase delete_file error: %s", exc)
        return False, "Could not reach Supabase Storage to delete the file."


def create_signed_url(storage_path, expires_in=120, download_name=None):
    """Generates a short-lived signed download URL from the private Supabase bucket.

    Returns (ok, url_or_error).
    """
    cfg = get_supabase_config()
    if not cfg["is_configured"]:
        return False, "Supabase Storage is not configured."
    endpoint = f"{cfg['url']}/storage/v1/object/sign/{cfg['bucket']}/{storage_path.lstrip('/')}"
    payload = {"expiresIn": int(max(30, min(600, expires_in)))}
    try:
        resp = requests.post(
            endpoint,
            headers=_auth_headers(cfg["key"], "application/json"),
            json=payload,
            timeout=15,
        )
        if resp.status_code == 200:
            data = resp.json() or {}
            signed_rel = data.get("signedURL") or data.get("signedUrl") or ""
            if signed_rel:
                if signed_rel.startswith("http"):
                    full_url = signed_rel
                elif signed_rel.startswith("/storage/v1"):
                    full_url = f"{cfg['url']}{signed_rel}"
                else:
                    full_url = f"{cfg['url']}/storage/v1{signed_rel if signed_rel.startswith('/') else '/' + signed_rel}"
                if download_name:
                    sep = "&" if "?" in full_url else "?"
                    from urllib.parse import quote
                    full_url = f"{full_url}{sep}download={quote(str(download_name))}"
                return True, full_url
        msg = f"Could not generate secure download link (HTTP {resp.status_code})."
        if resp.status_code in (401, 403) and not cfg["has_service_role"]:
            msg += " Configure SUPABASE_SERVICE_ROLE_KEY on the backend."
        return False, msg
    except Exception as exc:
        logger.warning("Supabase create_signed_url error: %s", exc)
        return False, "Could not connect to Supabase Storage for download link."
