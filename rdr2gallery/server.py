"""Local web server and command line entry point."""
from __future__ import annotations

import argparse
import json
import threading
import webbrowser
from pathlib import Path
from urllib.parse import quote

from flask import Flask, Response, abort, jsonify, render_template, request, send_from_directory

from .library import Library

APP_DIR = Path.home() / ".rdr2-gallery"
CONFIG_FILE = APP_DIR / "config.json"


def load_last_source() -> str | None:
    try:
        return json.loads(CONFIG_FILE.read_text(encoding="utf-8")).get("source")
    except (OSError, ValueError):
        return None


def save_last_source(source: str) -> None:
    try:
        APP_DIR.mkdir(parents=True, exist_ok=True)
        CONFIG_FILE.write_text(json.dumps({"source": source}), encoding="utf-8")
    except OSError:
        pass


def clean_path(raw: str) -> str:
    """Windows' "Copy as path" wraps the path in quotes; strip them."""
    return raw.strip().strip('"').strip("'").strip()


def create_app(library: Library) -> Flask:
    app = Flask(__name__)

    def public_state() -> dict:
        state = library.state()
        photos = []
        for p in state["photos"]:
            url = "/photos/" + quote(p["id"])
            thumb = "/thumbs/" + quote(p["id"]) if p["has_thumb"] else url
            photos.append({"id": p["id"], "name": p["name"], "taken": p["taken"],
                           "url": url, "thumb": thumb})
        return {**state, "photos": photos}

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/api/state")
    def api_state():
        return jsonify(public_state())

    @app.post("/api/source")
    def api_source():
        raw = clean_path(str((request.get_json(silent=True) or {}).get("path", "")))
        if not raw:
            return jsonify(error="Enter the folder that contains your PRDR photos."), 400
        try:
            library.set_source(raw)
        except ValueError as exc:
            return jsonify(error=str(exc)), 400
        save_last_source(raw)
        return jsonify(public_state())

    @app.get("/photos/<path:rel>")
    def photo(rel: str):
        if library.out_root is None:
            abort(404)
        return send_from_directory(library.out_root, rel)

    @app.get("/thumbs/<path:rel>")
    def thumb(rel: str):
        if library.out_root is None:
            abort(404)
        return send_from_directory(library.out_root / "_thumbs", rel)

    @app.get("/events")
    def events():
        def stream():
            seen = library.version
            yield "retry: 2000\n\n"
            while True:
                current = library.wait_for_change(seen)
                if current != seen:
                    seen = current
                    yield f"data: {current}\n\n"
                else:
                    yield ": keepalive\n\n"

        return Response(stream(), mimetype="text/event-stream",
                        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    return app


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="rdr2-gallery",
        description="Live gallery for Red Dead Redemption 2 in-game photos.",
    )
    parser.add_argument("source", nargs="?",
                        help="Folder containing PRDR photos (remembered for next time)")
    parser.add_argument("--port", type=int, default=5127)
    parser.add_argument("--no-browser", action="store_true", help="Do not open the browser")
    args = parser.parse_args(argv)

    library = Library(APP_DIR / "cache")
    source = clean_path(args.source) if args.source else load_last_source()
    if source:
        try:
            library.set_source(source)
            save_last_source(source)
        except ValueError as exc:
            print(exc)
    library.start()

    url = f"http://127.0.0.1:{args.port}"
    print(f"RDR2 Gallery is running at {url}  (press Ctrl+C to stop)")
    if not args.no_browser:
        threading.Timer(1.0, webbrowser.open, args=[url]).start()
    create_app(library).run(host="127.0.0.1", port=args.port, threaded=True)


if __name__ == "__main__":
    main()
