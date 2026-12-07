"""Watches a folder of PRDR photos, converts new ones to JPG and keeps a live index.

Conversion is delegated to ``convert_prdr`` from ``convert_prdr_to_jpg.py``.
"""
from __future__ import annotations

import hashlib
import logging
import threading
from pathlib import Path

from PIL import Image

from .convert_prdr_to_jpg import convert_prdr

log = logging.getLogger(__name__)

POLL_SECONDS = 2.0   # how often the source folder is scanned
MAX_ATTEMPTS = 5     # conversion attempts per file size before giving up
THUMB_SIZE = (720, 720)


def is_prdr(path: Path) -> bool:
    """Rockstar photo files are named PRDR<...>, with or without a .prdr extension."""
    name = path.name.upper()
    return path.is_file() and (name.startswith("PRDR") or path.suffix.upper() == ".PRDR")


def _ensure_thumb(jpg: Path, thumb: Path) -> bool:
    if thumb.exists():
        return True
    try:
        thumb.parent.mkdir(parents=True, exist_ok=True)
        with Image.open(jpg) as image:
            image.thumbnail(THUMB_SIZE)
            image.convert("RGB").save(thumb, "JPEG", quality=82)
        return True
    except Exception:
        log.exception("Could not create thumbnail for %s", jpg)
        return False


class Library:
    def __init__(self, cache_root: Path):
        self.cache_root = Path(cache_root)
        self.out_root: Path | None = None
        self._source: Path | None = None
        self._photos: dict[str, dict] = {}
        self._sizes: dict[Path, int] = {}
        self._attempts: dict[Path, int] = {}
        self._failed: set[Path] = set()
        self._version = 0
        self._cond = threading.Condition()
        self._scan_lock = threading.Lock()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    # -- source -----------------------------------------------------------
    def set_source(self, path: str | Path) -> None:
        folder = Path(path).expanduser()
        if not folder.is_dir():
            raise ValueError(f"Folder not found: {folder}")
        with self._scan_lock:
            with self._cond:
                self._source = folder.resolve()
                digest = hashlib.sha1(str(self._source).lower().encode()).hexdigest()[:10]
                self.out_root = self.cache_root / digest
                self._photos = {}
                self._sizes.clear()
                self._attempts.clear()
                self._failed.clear()
                self._bump()
        self.scan_once()

    # -- scanning ---------------------------------------------------------
    def scan_once(self) -> int:
        """Convert any new PRDR files. Returns the number of photos added."""
        with self._scan_lock:
            source, out_root = self._source, self.out_root
            if source is None or out_root is None:
                return 0
            try:
                files = [p for p in source.rglob("*") if is_prdr(p)]
            except OSError:
                return 0

            added = 0
            for src in files:
                dest = (out_root / src.relative_to(source)).with_suffix(".jpg")
                key = dest.relative_to(out_root).as_posix()
                if key in self._photos:
                    continue
                try:
                    stat = src.stat()
                except OSError:
                    continue

                if not dest.exists():
                    if self._sizes.get(src) != stat.st_size:
                        # First sighting, or still being written: wait one poll.
                        self._sizes[src] = stat.st_size
                        self._attempts[src] = 0
                        self._failed.discard(src)
                        continue
                    if src in self._failed:
                        continue
                    try:
                        ok = convert_prdr(src, dest)
                    except Exception:
                        log.exception("Conversion crashed for %s", src)
                        ok = False
                    if not ok:
                        self._attempts[src] = self._attempts.get(src, 0) + 1
                        if self._attempts[src] >= MAX_ATTEMPTS:
                            self._failed.add(src)
                        continue

                has_thumb = _ensure_thumb(dest, out_root / "_thumbs" / key)
                with self._cond:
                    self._photos[key] = {
                        "id": key,
                        "name": src.stem,
                        "taken": stat.st_mtime,
                        "has_thumb": has_thumb,
                    }
                added += 1

            if added:
                with self._cond:
                    self._bump()
            return added

    def start(self) -> None:
        if self._thread:
            return
        self._thread = threading.Thread(target=self._run, name="prdr-watcher", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()

    def _run(self) -> None:
        while not self._stop.wait(POLL_SECONDS):
            try:
                self.scan_once()
            except Exception:
                log.exception("Scan failed")

    # -- state ------------------------------------------------------------
    def _bump(self) -> None:
        self._version += 1
        self._cond.notify_all()

    @property
    def source(self) -> Path | None:
        return self._source

    @property
    def version(self) -> int:
        return self._version

    def state(self) -> dict:
        with self._cond:
            photos = sorted(self._photos.values(), key=lambda p: p["taken"], reverse=True)
            return {
                "source": str(self._source) if self._source else None,
                "photos": [dict(p) for p in photos],
                "failed": len(self._failed),
                "version": self._version,
            }

    def wait_for_change(self, last_version: int, timeout: float = 15.0) -> int:
        with self._cond:
            if self._version == last_version:
                self._cond.wait(timeout)
            return self._version
