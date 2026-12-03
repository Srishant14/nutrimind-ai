"""
IBM Cloudant database client.

Provides a unified interface that:
1. Uses real IBM Cloudant when CLOUDANT_URL and CLOUDANT_APIKEY are configured
2. Falls back to a local JSON-file store when Cloudant is not available
   (for development and demo purposes)
"""
from __future__ import annotations

import json
import os
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Optional
import structlog

from app.core.config import settings

log = structlog.get_logger()

# ---------------------------------------------------------------------------
# Local file-based fallback store
# ---------------------------------------------------------------------------

LOCAL_DB_PATH = Path("./data/local_db")
LOCAL_DB_PATH.mkdir(parents=True, exist_ok=True)


class LocalFileStore:
    """Simple JSON file-based store for development/demo."""

    def _db_file(self, database: str) -> Path:
        path = LOCAL_DB_PATH / f"{database}.json"
        return path

    def _load(self, database: str) -> dict:
        f = self._db_file(database)
        if f.exists():
            with open(f) as fp:
                return json.load(fp)
        return {}

    def _save(self, database: str, data: dict):
        f = self._db_file(database)
        with open(f, "w") as fp:
            json.dump(data, fp, indent=2, default=str)

    def create(self, database: str, document: dict) -> dict:
        data = self._load(database)
        doc_id = document.get("_id") or str(uuid.uuid4())
        document["_id"] = doc_id
        document["_rev"] = "1-" + uuid.uuid4().hex[:8]
        document["created_at"] = document.get("created_at", datetime.utcnow().isoformat())
        data[doc_id] = document
        self._save(database, data)
        return {"id": doc_id, "rev": document["_rev"], "ok": True}

    def get(self, database: str, doc_id: str) -> Optional[dict]:
        data = self._load(database)
        return data.get(doc_id)

    def update(self, database: str, doc_id: str, document: dict) -> dict:
        data = self._load(database)
        if doc_id not in data:
            raise KeyError(f"Document {doc_id} not found in {database}")
        document["_id"] = doc_id
        document["_rev"] = "2-" + uuid.uuid4().hex[:8]
        data[doc_id] = document
        self._save(database, data)
        return {"id": doc_id, "rev": document["_rev"], "ok": True}

    def query(self, database: str, selector: dict, limit: int = 100) -> list[dict]:
        """Very simple selector: exact field matching."""
        data = self._load(database)
        results = []
        for doc in data.values():
            match = all(doc.get(k) == v for k, v in selector.items())
            if match:
                results.append(doc)
            if len(results) >= limit:
                break
        return results

    def delete(self, database: str, doc_id: str) -> bool:
        data = self._load(database)
        if doc_id in data:
            del data[doc_id]
            self._save(database, data)
            return True
        return False

    def list_all(self, database: str) -> list[dict]:
        return list(self._load(database).values())


# ---------------------------------------------------------------------------
# Cloudant client
# ---------------------------------------------------------------------------

_cloudant_client = None


def _get_cloudant_client():
    global _cloudant_client
    if _cloudant_client is not None:
        return _cloudant_client

    if not settings.cloudant_configured:
        return None

    try:
        from ibmcloudant.cloudant_v1 import CloudantV1
        from ibm_cloud_sdk_core.authenticators import IAMAuthenticator

        authenticator = IAMAuthenticator(settings.cloudant_apikey)
        client = CloudantV1(authenticator=authenticator)
        client.set_service_url(settings.cloudant_url)
        _cloudant_client = client
        log.info("Cloudant client initialized")
        return client
    except Exception as exc:
        log.warning("Cloudant initialization failed", error=str(exc))
        return None


# ---------------------------------------------------------------------------
# Unified DB interface
# ---------------------------------------------------------------------------

_local_store = LocalFileStore()


def _use_local() -> bool:
    return _get_cloudant_client() is None


def create_document(database: str, document: dict) -> dict:
    if _use_local():
        return _local_store.create(database, document)

    client = _get_cloudant_client()
    try:
        response = client.post_document(db=database, document=document).get_result()
        return response
    except Exception as exc:
        log.error("Cloudant create failed, using local fallback", error=str(exc))
        return _local_store.create(database, document)


def get_document(database: str, doc_id: str) -> Optional[dict]:
    if _use_local():
        return _local_store.get(database, doc_id)

    client = _get_cloudant_client()
    try:
        return client.get_document(db=database, doc_id=doc_id).get_result()
    except Exception as exc:
        log.error("Cloudant get failed, using local fallback", error=str(exc))
        return _local_store.get(database, doc_id)


def update_document(database: str, doc_id: str, document: dict) -> dict:
    if _use_local():
        return _local_store.update(database, doc_id, document)

    client = _get_cloudant_client()
    try:
        return client.put_document(db=database, doc_id=doc_id, document=document).get_result()
    except Exception as exc:
        log.error("Cloudant update failed, using local fallback", error=str(exc))
        return _local_store.update(database, doc_id, document)


def query_documents(database: str, selector: dict, limit: int = 100) -> list[dict]:
    if _use_local():
        return _local_store.query(database, selector, limit)

    client = _get_cloudant_client()
    try:
        result = client.post_find(db=database, selector=selector, limit=limit).get_result()
        return result.get("docs", [])
    except Exception as exc:
        log.error("Cloudant query failed, using local fallback", error=str(exc))
        return _local_store.query(database, selector, limit)


def list_all_documents(database: str) -> list[dict]:
    if _use_local():
        return _local_store.list_all(database)

    client = _get_cloudant_client()
    try:
        result = client.post_all_docs(db=database, include_docs=True).get_result()
        return [row["doc"] for row in result.get("rows", []) if "doc" in row]
    except Exception as exc:
        log.error("Cloudant list failed, using local fallback", error=str(exc))
        return _local_store.list_all(database)


def delete_document(database: str, doc_id: str) -> bool:
    if _use_local():
        return _local_store.delete(database, doc_id)

    client = _get_cloudant_client()
    try:
        # Need rev to delete
        doc = get_document(database, doc_id)
        if doc and "_rev" in doc:
            client.delete_document(db=database, doc_id=doc_id, rev=doc["_rev"])
            return True
        return False
    except Exception as exc:
        log.error("Cloudant delete failed, using local fallback", error=str(exc))
        return _local_store.delete(database, doc_id)


def get_db_status() -> dict:
    return {
        "using_cloudant": not _use_local(),
        "cloudant_configured": settings.cloudant_configured,
        "local_fallback": _use_local(),
        "local_db_path": str(LOCAL_DB_PATH),
    }
