"""Run with: python -m agent_learn_api.app"""
import os
import threading
import webbrowser

from waitress import serve

from agent_learn_api import create_app

app = create_app()

if __name__ == "__main__":
    host, port = os.getenv("HOST", "127.0.0.1"), int(os.getenv("PORT") or 5000)
    print(f"Agent Learn is running on http://{host}:{port}", flush=True)
    if os.getenv("OPEN_BROWSER"):
        threading.Timer(1, webbrowser.open, [f"http://localhost:{port}"]).start()
    # One process: the AI spending reservation is kept in memory.
    serve(app, host=host, port=port, threads=16, send_bytes=1)
