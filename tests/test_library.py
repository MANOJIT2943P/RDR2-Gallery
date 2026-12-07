from io import BytesIO

from PIL import Image

from rdr2gallery import library
from rdr2gallery.library import Library


def make_prdr(path, color="red"):
    buf = BytesIO()
    Image.new("RGB", (64, 36), color).save(buf, "JPEG")
    path.write_bytes(b"PRDR" + bytes(range(32)) * 4 + buf.getvalue() + b"trailer")


def test_new_photo_is_converted_after_it_stops_changing(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    make_prdr(src / "PRDR1")
    lib = Library(tmp_path / "cache")
    lib.set_source(src)                       # first sighting: size recorded
    assert lib.state()["photos"] == []
    assert lib.scan_once() == 1               # size unchanged: converted
    photo = lib.state()["photos"][0]
    assert (lib.out_root / photo["id"]).exists()
    assert photo["has_thumb"]


def test_photo_taken_later_appears_and_bumps_version(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    lib = Library(tmp_path / "cache")
    lib.set_source(src)
    before = lib.version
    make_prdr(src / "PRDR2.prdr", "blue")
    lib.scan_once()
    lib.scan_once()
    assert len(lib.state()["photos"]) == 1
    assert lib.version > before


def test_corrupt_file_is_reported_not_retried_forever(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    (src / "PRDR3").write_bytes(b"PRDR no jpeg in here")
    lib = Library(tmp_path / "cache")
    lib.set_source(src)
    for _ in range(library.MAX_ATTEMPTS + 2):
        lib.scan_once()
    state = lib.state()
    assert state["photos"] == [] and state["failed"] == 1


def test_already_converted_photos_show_immediately_on_restart(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    make_prdr(src / "PRDR4")
    first = Library(tmp_path / "cache")
    first.set_source(src)
    first.scan_once()
    second = Library(tmp_path / "cache")
    second.set_source(src)
    assert len(second.state()["photos"]) == 1
