"""Share the complete FastAPI server through Gradio's built-in FRP tunnel.

These internal Gradio helpers are verified against the pinned Gradio 6.32.0.
Blocks.launch(share=True) uses the same tunnel, targeting its own server.
"""
import secrets
import subprocess
from contextlib import contextmanager
from typing import Iterator
from urllib.parse import urlsplit, urlunsplit

from gradio import networking, tunneling

from config import ROOT


@contextmanager
def public_link(port: int) -> Iterator[str]:
    """Create a temporary HTTPS link and stop its tunnel on exit or failure."""
    # Keep the downloaded helper and certificate within this independent activity.
    runtime = ROOT / ".runtime" / "sharing"
    runtime.mkdir(parents=True, exist_ok=True)
    previous_folder = tunneling.BINARY_FOLDER
    previous_binary = tunneling.BINARY_PATH
    previous_certificate = networking.CERTIFICATE_PATH
    previous_tunnels = tuple(tunneling.CURRENT_TUNNELS)
    tunneling.BINARY_FOLDER = runtime
    tunneling.BINARY_PATH = str(runtime / tunneling.BINARY_FILENAME)
    networking.CERTIFICATE_PATH = str(runtime / "certificate.pem")
    try:
        print("Creating a Gradio sharing link. The first run downloads Gradio's tunnel helper.", flush=True)
        address = networking.setup_tunnel(
            local_host="127.0.0.1", local_port=port,
            share_token=secrets.token_urlsafe(32),
            share_server_address=None, share_server_tls_certificate=None,
        )
        url = urlsplit(address)
        # Gradio's launch() also replaces the tunnel URL's scheme with HTTPS.
        origin = urlunsplit(("https", url.netloc, "", "", ""))
        if not url.hostname or url.username or url.password or url.path not in ("", "/"):
            raise ValueError("Gradio returned an unexpected sharing address.")
        yield origin
    finally:
        for tunnel in tuple(tunneling.CURRENT_TUNNELS):
            if tunnel not in previous_tunnels:
                process = tunnel.proc
                tunnel.kill()
                if process is not None:
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()
                tunneling.CURRENT_TUNNELS.remove(tunnel)
        tunneling.BINARY_FOLDER = previous_folder
        tunneling.BINARY_PATH = previous_binary
        networking.CERTIFICATE_PATH = previous_certificate
