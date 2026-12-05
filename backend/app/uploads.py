"""Penjaga unggahan audio: rekaman tetap di RAM dan pemakaian RAM-nya terbatas.

Starlette menampung berkas multipart di SpooledTemporaryFile yang pindah ke disk di atas 1 MiB. Ambang itu
dinaikkan di atas batas badan permintaan, dan badan yang lebih besar ditolak SEBELUM sempat ditampung,
sehingga tidak ada berkas unggahan yang bisa mencapai ambang. Diuji di tests/test_privacy.py.
"""
from __future__ import annotations

import re

from starlette.exceptions import HTTPException
from starlette.formparsers import MultiPartParser
from starlette.responses import JSONResponse

from .config import settings

# Ruang untuk pembungkus multipart (boundary + header bagian) di luar isi berkas audio
MULTIPART_OVERHEAD = 64 * 1024
MAX_BODY_BYTES = settings.max_upload_bytes + MULTIPART_OVERHEAD

TOO_LARGE = "Rekaman terlalu besar"
BUSY = "Server sedang ramai. Coba kirim lagi sebentar lagi."
_ANALYZE = re.compile(r"/api/sessions/([^/]+)/(?:analyze|sahut|sahut/cicil|selesai)/?$")  # semua jalur yang menerima audio


def keep_uploads_in_memory() -> None:
    if not hasattr(MultiPartParser, "spool_max_size"):
        # Versi Starlette berbeda: lebih baik gagal menyala daripada diam-diam menulis audio ke disk
        raise RuntimeError("Starlette ini tidak punya MultiPartParser.spool_max_size; periksa app/uploads.py")
    MultiPartParser.spool_max_size = MAX_BODY_BYTES


class UploadGuard:
    """Middleware ASGI murni: batasi ukuran badan permintaan dan jumlah unggahan audio yang menunggu."""

    def __init__(self, app, max_body: int = MAX_BODY_BYTES, max_pending: int = settings.max_pending_uploads,
                 gate=None):
        self.app = app
        self.gate = gate  # (id sesi) -> None bila boleh, atau (status, pesan); diperiksa SEBELUM audio dibaca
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
            # Content-Length bisa tidak ada (chunked) atau bohong: hitung byte yang benar-benar datang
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
