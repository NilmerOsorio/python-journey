"""Serve Gradio and the game WebSocket together, locally or behind HTTPS."""
import os
import argparse
import socket
from dataclasses import replace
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


def create_app(settings: Settings | None = None, *, desktop_port: int | None = None) -> FastAPI:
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
    if desktop_port is not None:
        @server.middleware("http")
        async def local_resources(request, call_next):
            response = await call_next(request)
            response.headers["Content-Security-Policy"] = (
                "default-src 'self'; script-src 'self' 'unsafe-inline' 'unsafe-eval' blob:; "
                "style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
                "media-src 'self' blob:; font-src 'self' data:; worker-src 'self' blob:; "
                f"connect-src 'self' blob: data: ws://127.0.0.1:{desktop_port}; "
                "object-src 'none'; base-uri 'self'; frame-ancestors 'none'"
            )
            return response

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
        footer_links=[] if desktop_port is not None else None,
    )


def main() -> None:
    """Optionally expose this same server through Gradio's temporary sharing link."""
    parser = argparse.ArgumentParser(description="Run Superhero Catcher locally or share it through Gradio.")
    parser.add_argument("--share", action="store_true", help="Create a temporary public HTTPS link.")
    args = parser.parse_args()
    settings = Settings.from_environment()
    port = int(os.environ.get("PORT", "7860"))
    options = dict(port=port, workers=1, ws_max_size=256_000, ws_max_queue=2,
                   ws_per_message_deflate=False, ws_ping_interval=20, ws_ping_timeout=20,
                   access_log=False)
    if args.share:
        from sharing import public_link

        try:
            # Reserve the port first so a tunnel cannot expose a different local service.
            with socket.create_server(("127.0.0.1", port)) as listener:
                with public_link(port) as origin:
                    application = create_app(replace(settings, public_origin=origin))
                    print(f"Public game URL: {origin}", flush=True)
                    print("Wait for 'Application startup complete', then open the URL. "
                          "Keep this PC awake and this terminal running. Press Ctrl+C to stop.", flush=True)
                    server = uvicorn.Server(uvicorn.Config(application, host="127.0.0.1", **options))
                    server.run(sockets=[listener])
        except KeyboardInterrupt:
            pass
        except PermissionError as error:
            helper = UI.parent / ".runtime" / "sharing"
            raise SystemExit(
                f"Windows denied access while preparing or starting Gradio sharing: {error}\n"
                f"Tunnel helper directory: {helper}\n"
                "Open Windows Security > Virus & threat protection > Protection history and "
                "check for an entry naming frpc or this project. If none appears, check your "
                "other security software or application-control policy. "
                "See the Windows access-denied instructions in README.md."
            ) from error
        except Exception as error:
            raise SystemExit(f"Sharing stopped: {error}\nCheck your internet connection, firewall and port {port}, "
                             "then retry python app.py --share.") from error
    else:
        uvicorn.run(create_app(settings),
                    host=os.environ.get("HOST", "0.0.0.0" if settings.public_origin else "127.0.0.1"),
                    **options)


if __name__ == "__main__":
    main()
