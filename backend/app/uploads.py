from __future__ import annotations

import re

from starlette.exceptions import HTTPException
from starlette.formparsers import MultiPartParser
from starlette.responses import JSONResponse

from .config import settings

MULTIPART_OVERHEAD = 64 * 1024
MAX_BODY_BYTES = settings.max_upload_bytes + MULTIPART_OVERHEAD

TOO_LARGE = "Rekaman terlalu besar"
BUSY = "Server sedang ramai. Coba kirim lagi sebentar lagi."
_ANALYZE = re.compile(r"/api/sessions/([^/]+)/(?:analyze|sahut|sahut/cicil|selesai)/?$")


def keep_uploads_in_memory() -> None:
    if not hasattr(MultiPartParser, "spool_max_size"):
        raise RuntimeError("Starlette ini tidak punya MultiPartParser.spool_max_size; periksa app/uploads.py")
    MultiPartParser.spool_max_size = MAX_BODY_BYTES


class UploadGuard:

    def __init__(self, app, max_body: int = MAX_BODY_BYTES, max_pending: int = settings.max_pending_uploads,
                 gate=None):
        self.app = app
        self.gate = gate
        self.max_body = max_body
        self.max_pending = max_pending
        self.pending = 0

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        declared = dict(scope["headers"]).get(b"content-length", b"")
        if declared.isdigit() and int(declared) > self.max_body:
            return await JSONResponse({"detail": TOO_LARGE}, status_code=413)(scope, receive, send)

        received = 0

        async def limited_receive():
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > self.max_body:
                    raise HTTPException(413, TOO_LARGE)
            return message

        upload = _ANALYZE.search(scope["path"]) if scope["method"] == "POST" else None
        if upload is None:
            return await self.app(scope, limited_receive, send)

        refused = self.gate(upload.group(1)) if self.gate else None
        if refused:
            return await JSONResponse({"detail": refused[1]}, status_code=refused[0])(scope, receive, send)
        if self.pending >= self.max_pending:
            return await JSONResponse({"detail": BUSY}, status_code=503)(scope, receive, send)
        self.pending += 1
        try:
            await self.app(scope, limited_receive, send)
        finally:
            self.pending -= 1
