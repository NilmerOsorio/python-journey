"""Explicit public origins and conservative limits for one server process."""
import os
from dataclasses import dataclass
from urllib.parse import urlsplit


@dataclass(frozen=True)
class Settings:
    public_origin: str = ""
    max_connections: int = 2
    receive_timeout: float = 60.0
    tracker_idle_seconds: float = 10.0

    def __post_init__(self) -> None:
        if self.public_origin:
            url = urlsplit(self.public_origin)
            if (url.scheme != "https" or not url.hostname or url.username or url.password
                    or url.path or url.query or url.fragment):
                raise ValueError("PUBLIC_ORIGIN must be an HTTPS origin without a path or trailing slash.")
        if self.max_connections < 1:
            raise ValueError("MAX_CONNECTIONS must be at least 1.")

    @classmethod
    def from_environment(cls) -> "Settings":
        origin = os.environ.get("PUBLIC_ORIGIN", os.environ.get("RENDER_EXTERNAL_URL", "")).rstrip("/")
        return cls(public_origin=origin,
                   max_connections=int(os.environ.get("MAX_CONNECTIONS", "2")))

    def accepts(self, host: str, origin: str | None) -> bool:
        """Never trust an arbitrary Origin or forwarded-host header."""
        if not origin:
            return False
        local = host.split(":")[0] in {"127.0.0.1", "localhost"}
        if local and origin == f"http://{host}":
            return True
        return bool(self.public_origin and origin == self.public_origin
                    and (host == urlsplit(self.public_origin).netloc or local))


class PublicBoundary:
    """No file uploads or framework file downloads are needed by this game."""
    def __init__(self, app, settings: Settings) -> None:
        self.app, self.settings = app, settings

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] == "http":
            path = scope.get("path", "")
            if ("/file=" in path or path.endswith("/upload")
                    or "/upload_progress" in path or "/stream/" in path):
                await send({"type": "http.response.start", "status": 403,
                            "headers": [(b"cache-control", b"no-store")]})
                await send({"type": "http.response.body", "body": b"File access is disabled."})
                return
        await self.app(scope, receive, send)
