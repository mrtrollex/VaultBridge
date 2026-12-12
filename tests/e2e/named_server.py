"""Disposable production TLS server."""
import os
import shutil
import socket
import subprocess
import threading
from contextlib import contextmanager
from pathlib import Path

import uvicorn


def certificate(root):
    executable = shutil.which("openssl")
    if executable is None and os.name == "nt":
        executable = str(Path(os.environ["ProgramFiles"]) / "Git/usr/bin/openssl.exe")
    cert, key = root / "cert.pem", root / "key.pem"
    result = subprocess.run(
        [
            executable,
            "req",
            "-x509",
            "-newkey",
            "rsa:2048",
            "-nodes",
            "-keyout",
            str(key),
            "-out",
            str(cert),
            "-days",
            "1",
            "-subj",
            "/CN=vaultbridge.example.test",
            "-addext",
            "subjectAltName=DNS:vaultbridge.example.test,DNS:other.example.test,IP:127.0.0.1",
        ],
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0, "Disposable TLS certificate generation unavailable"
    return cert, key


@contextmanager
def serve(app, cert=None, key=None, *, app_for_port=None):
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen()
    port = listener.getsockname()[1]
    if app_for_port is not None:
        app = app_for_port(port)
    ready = threading.Event()

    class ReadyServer(uvicorn.Server):
        async def startup(self, sockets=None):
            await super().startup(sockets=sockets)
            if self.started:
                ready.set()

    server = ReadyServer(
        uvicorn.Config(
            app,
            access_log=False,
            log_level="error",
            lifespan="on",
            ssl_certfile=str(cert) if cert else None,
            ssl_keyfile=str(key) if key else None,
            proxy_headers=False,
        )
    )
    thread = threading.Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
    thread.start()
    try:
        assert ready.wait(10), "Disposable server startup did not complete"
        yield port
    finally:
        server.should_exit = True
        thread.join(10)
        listener.close()
        assert not thread.is_alive(), "Disposable TLS server did not stop"
