"""Serve the built React website from the same server as the API.

In production (the Docker image) FRONTEND_DIST points at the output of
`npm run build`. Requests are handled like this:

    /api/...           -> the API (registered first, so it always wins)
    /docs, /health     -> FastAPI's own routes
    /assets/...        -> hashed JS/CSS bundles, cached for a year
    an existing file   -> that file (e.g. favicon)
    anything else      -> index.html, so React Router can show /movies/clayface etc.

Unknown /api/... paths still return the API's JSON 404, not the web page.
"""

from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles


def mount_frontend(app: FastAPI, dist: Path, api_prefix: str) -> None:
    index = dist / "index.html"
    if not index.is_file():
        return

    assets = dist / "assets"
    if assets.is_dir():
        app.mount("/assets", _CachedStatic(directory=assets), name="assets")

    api_root = api_prefix.strip("/").split("/")[0]  # "api"

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa(full_path: str, request: Request):
        if full_path == api_root or full_path.startswith(f"{api_root}/"):
            raise HTTPException(status_code=404, detail="Not Found")
        candidate = (dist / full_path).resolve()
        if full_path and candidate.is_file() and dist.resolve() in candidate.parents:
            return FileResponse(candidate)
        # index.html must never be cached, so new deployments show up immediately
        return FileResponse(index, headers={"Cache-Control": "no-cache"})


class _CachedStatic(StaticFiles):
    """Vite puts a content hash in every asset name, so they can be cached forever."""

    async def get_response(self, path, scope):
        response = await super().get_response(path, scope)
        if response.status_code == 200:
            response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        return response
