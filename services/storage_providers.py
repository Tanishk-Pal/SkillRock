"""Provider-independent object storage abstraction for Tanx Smart Storage Manager.

Wraps the existing Supabase Storage service as the primary provider (`supabase_primary`)
and allows additional Admin-configured providers in `db.storage_providers` without
hardcoding provider calls throughout the application.
"""
import logging
import requests
from datetime import datetime, timezone

from models.mongo import get_db
from services import supabase_storage as _sb

logger = logging.getLogger(__name__)

PRIMARY_PROVIDER_ID = "supabase_primary"


class StorageProvider:
    """Uniform interface for object storage backends."""

    def __init__(self, provider_id, name, kind, url, bucket, key="", total_bytes=0, is_active=True, preferred_years=None):
        self.provider_id = str(provider_id)
        self.name = str(name)
        self.kind = str(kind or "supabase")
        self.url = str(url or "").strip().rstrip("/")
        self.bucket = str(bucket or "skillrock-study-materials").strip()
        self._key = str(key or "").strip()
        self.total_bytes = int(total_bytes or 0)
        self.is_active = bool(is_active)
        self.preferred_years = list(preferred_years or [])

    @property
    def is_configured(self):
        return bool(self.url and self._key and self.bucket)

    def _headers(self, content_type=None):
        h = {"apikey": self._key, "Authorization": f"Bearer {self._key}"}
        if content_type:
            h["Content-Type"] = content_type
        return h

    def upload(self, storage_path, file_bytes, content_type):
        if self.provider_id == PRIMARY_PROVIDER_ID:
            return _sb.upload_file(storage_path, file_bytes, content_type)
        if not self.is_configured:
            return False, f"Provider '{self.provider_id}' is not configured."
        endpoint = f"{self.url}/storage/v1/object/{self.bucket}/{storage_path.lstrip('/')}"
        headers = self._headers(content_type or "application/octet-stream")
        headers["x-upsert"] = "false"
        try:
            r = requests.post(endpoint, headers=headers, data=file_bytes, timeout=45)
            return (True, "") if r.status_code in (200, 201) else (False, f"Upload failed (HTTP {r.status_code}).")
        except Exception as exc:
            logger.warning("Provider %s upload error: %s", self.provider_id, exc)
            return False, f"Provider '{self.provider_id}' unreachable."

    def delete(self, storage_path):
        if not storage_path:
            return True, ""
        if self.provider_id == PRIMARY_PROVIDER_ID:
            return _sb.delete_file(storage_path)
        if not self.is_configured:
            return False, f"Provider '{self.provider_id}' is not configured."
        endpoint = f"{self.url}/storage/v1/object/{self.bucket}"
        try:
            r = requests.delete(endpoint, headers=self._headers("application/json"), json={"prefixes": [storage_path.lstrip("/")]}, timeout=20)
            return (True, "") if r.status_code in (200, 204) else (False, f"Delete failed (HTTP {r.status_code}).")
        except Exception as exc:
            logger.warning("Provider %s delete error: %s", self.provider_id, exc)
            return False, f"Provider '{self.provider_id}' unreachable."

    def create_signed_url(self, storage_path, expires_in=120, download_name=None):
        if self.provider_id == PRIMARY_PROVIDER_ID:
            return _sb.create_signed_url(storage_path, expires_in=expires_in, download_name=download_name)
        if not self.is_configured:
            return False, f"Provider '{self.provider_id}' is not configured."
        endpoint = f"{self.url}/storage/v1/object/sign/{self.bucket}/{storage_path.lstrip('/')}"
        try:
            r = requests.post(endpoint, headers=self._headers("application/json"), json={"expiresIn": int(max(30, min(600, expires_in)))}, timeout=15)
            if r.status_code == 200:
                rel = (r.json() or {}).get("signedURL") or ""
                if rel:
                    full = rel if rel.startswith("http") else f"{self.url}/storage/v1{rel if rel.startswith('/') else '/' + rel}"
                    if download_name:
                        from urllib.parse import quote
                        full += ("&" if "?" in full else "?") + f"download={quote(str(download_name))}"
                    return True, full
            return False, f"Signed URL failed (HTTP {r.status_code})."
        except Exception as exc:
            logger.warning("Provider %s signed_url error: %s", self.provider_id, exc)
            return False, f"Provider '{self.provider_id}' unreachable."

    def exists(self, storage_path):
        """Verifies object existence in private bucket via HEAD/signed URL probe."""
        if not self.is_configured or not storage_path:
            return False
        endpoint = f"{self.url}/storage/v1/object/info/{self.bucket}/{storage_path.lstrip('/')}"
        try:
            r = requests.get(endpoint, headers=self._headers(), timeout=10)
            return r.status_code == 200
        except Exception:
            return False

    def get_size(self, storage_path):
        if not self.is_configured or not storage_path:
            return None
        endpoint = f"{self.url}/storage/v1/object/info/{self.bucket}/{storage_path.lstrip('/')}"
        try:
            r = requests.get(endpoint, headers=self._headers(), timeout=10)
            if r.status_code == 200:
                data = r.json() or {}
                meta = data.get("metadata") or {}
                val = data.get("size") or meta.get("size")
                return int(val) if val is not None else None
        except Exception:
            pass
        return None

    def list_objects(self, prefix="", limit=1000):
        """Lists stored objects under a prefix for reconciliation (never modifies objects)."""
        if not self.is_configured:
            return False, []
        endpoint = f"{self.url}/storage/v1/object/list/{self.bucket}"
        try:
            r = requests.post(
                endpoint,
                headers=self._headers("application/json"),
                json={"prefix": str(prefix or ""), "limit": int(limit)},
                timeout=20,
            )
            if r.status_code == 200:
                items = r.json() or []
                return True, items if isinstance(items, list) else []
            return False, []
        except Exception as exc:
            logger.warning("Provider %s list_objects error: %s", self.provider_id, exc)
            return False, []

    def health_check(self):
        """Non-destructive provider availability check."""
        if not self.is_configured:
            return {"provider_id": self.provider_id, "name": self.name, "bucket": self.bucket, "healthy": False, "status": "not_configured", "message": "Credentials missing"}
        endpoint = f"{self.url}/storage/v1/bucket/{self.bucket}"
        try:
            r = requests.get(endpoint, headers=self._headers(), timeout=8)
            if r.status_code == 200:
                return {"provider_id": self.provider_id, "name": self.name, "bucket": self.bucket, "healthy": True, "status": "healthy", "message": "Connected"}
            if r.status_code in (401, 403):
                return {"provider_id": self.provider_id, "name": self.name, "bucket": self.bucket, "healthy": False, "status": "auth_required", "message": "Add SUPABASE_SERVICE_ROLE_KEY for private bucket management"}
            return {"provider_id": self.provider_id, "name": self.name, "bucket": self.bucket, "healthy": False, "status": f"http_{r.status_code}", "message": f"Bucket check HTTP {r.status_code}"}
        except Exception as exc:
            logger.warning("Provider %s health_check error: %s", self.provider_id, exc)
            return {"provider_id": self.provider_id, "name": self.name, "bucket": self.bucket, "healthy": False, "status": "unreachable", "message": "Connection failed"}


def get_primary_provider():
    cfg = _sb.get_supabase_config()
    return StorageProvider(
        provider_id=PRIMARY_PROVIDER_ID,
        name="Supabase Primary Storage",
        kind="supabase",
        url=cfg["url"],
        bucket=cfg["bucket"],
        key=cfg["key"],
        is_active=True,
    )


def get_all_providers():
    """Returns primary env-configured provider + any Admin-configured providers in MongoDB."""
    providers = [get_primary_provider()]
    try:
        docs = list(get_db().storage_providers.find({"is_active": True}))
    except Exception:
        docs = []
    for d in docs:
        pid = str(d.get("provider_id") or "")
        if not pid or pid == PRIMARY_PROVIDER_ID:
            continue
        providers.append(StorageProvider(
            provider_id=pid,
            name=d.get("name") or pid,
            kind=d.get("kind") or "supabase",
            url=d.get("url") or "",
            bucket=d.get("bucket") or "skillrock-study-materials",
            key=d.get("service_key") or "",
            total_bytes=int(d.get("total_bytes") or 0),
            is_active=bool(d.get("is_active", True)),
            preferred_years=d.get("preferred_years") or [],
        ))
    return providers


def get_provider_by_id(provider_id):
    pid = str(provider_id or PRIMARY_PROVIDER_ID).strip() or PRIMARY_PROVIDER_ID
    for p in get_all_providers():
        if p.provider_id == pid:
            return p
    return get_primary_provider()


def select_provider_for_upload(year_id=None, required_bytes=0, check_health=False):
    """Selects a healthy configured provider (preferring year-assigned provider if healthy)."""
    providers = get_all_providers()
    candidates = []
    if year_id:
        preferred = [p for p in providers if year_id in (p.preferred_years or [])]
        others = [p for p in providers if year_id not in (p.preferred_years or [])]
        candidates = preferred + others
    else:
        candidates = providers

    for p in candidates:
        if not p.is_active:
            continue
        if check_health:
            hc = p.health_check()
            if not hc.get("healthy"):
                continue
        if p.total_bytes > 0 and required_bytes > 0:
            used = 0
            for d in get_db().study_materials.find({"file.provider_id": p.provider_id}, {"file": 1}):
                f = d.get("file") or {}
                used += int(f.get("file_size") or 0) + int(f.get("optimized_file_size") or 0)
            if used + required_bytes > p.total_bytes:
                continue
        return p
    return None
