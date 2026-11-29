"""Serve Gradio and the game WebSocket together, locally or behind HTTPS."""
import os
from pathlib import Path

os.environ["GRADIO_ANALYTICS_ENABLED"] = "False"

import gradio as gr
import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from urllib.parse import urlsplit

from deployment import PublicBoundary, Settings
from transport import play

UI = Path(__file__).resolve().parent / "ui"


def create_app(settings: Settings | None = None) -> FastAPI:
    """Mount the camera component alongside its in-memory frame transport."""
    settings = settings or Settings.from_environment()
    server = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    server.state.settings = settings
    server.state.connections = 0
    hosts = ["127.0.0.1", "localhost"]
    if settings.public_origin:
        hosts.append(urlsplit(settings.public_origin).hostname)
    server.add_middleware(TrustedHostMiddleware, allowed_hosts=hosts)
    server.add_middleware(PublicBoundary, settings=settings)

    @server.get("/healthz")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    server.websocket("/play")(play)
    server.mount("/assets/audio", StaticFiles(directory=UI.parent / "assets" / "audio"))
    with gr.Blocks(title="Superhero Catcher") as interface:
        gr.HTML(
            html_template=(UI / "game.html").read_text(encoding="utf-8"),
            css_template=(UI / "game.css").read_text(encoding="utf-8"),
            js_on_load="\n".join(
                (UI / name).read_text(encoding="utf-8")
                for name in ("rendering.js", "audio.js", "camera.js")
            ),
        )
    return gr.mount_gradio_app(
        server, interface, path="/", blocked_paths=[str(UI.parent)],
        show_error=False, run_history=False, enable_monitoring=False,
        mcp_server=False, ssr_mode=False,
    )


if __name__ == "__main__":
    settings = Settings.from_environment()
    uvicorn.run(create_app(settings),
                host=os.environ.get("HOST", "0.0.0.0" if settings.public_origin else "127.0.0.1"),
                port=int(os.environ.get("PORT", "7860")), workers=1,
                ws_max_size=256_000, ws_max_queue=2, ws_per_message_deflate=False,
                ws_ping_interval=20, ws_ping_timeout=20, access_log=False)
