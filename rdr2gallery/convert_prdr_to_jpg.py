from pathlib import Path
from io import BytesIO
from PIL import Image
import argparse

JPEG_SIGNATURE = b"\xff\xd8\xff"

def convert_prdr(source: Path, destination: Path) -> bool:
    data = source.read_bytes()
    offset = data.find(JPEG_SIGNATURE)

    while offset != -1:
        try:
            with Image.open(BytesIO(data[offset:])) as image:
                image.load()  # Ensure the embedded image is fully decodable.
                if image.format != "JPEG":
                    raise ValueError("Embedded image is not JPEG")
                destination.parent.mkdir(parents=True, exist_ok=True)
                image.convert("RGB").save(destination, "JPEG", quality=95)
                return True
        except Exception:
            offset = data.find(JPEG_SIGNATURE, offset + 3)

    return False

def main():
    parser = argparse.ArgumentParser(
        description="Extract embedded JPEG photographs from Rockstar PRDR files."
    )
    parser.add_argument("input_folder", help="Folder containing PRDR files")
    parser.add_argument(
        "-o", "--output",
        default="Converted JPG",
        help='Output folder (default: "Converted JPG")'
    )
    args = parser.parse_args()

    root = Path(args.input_folder)
    output_root = Path(args.output)
    files = [p for p in root.rglob("*") if p.is_file()
             and p.suffix.lower() == ".prdr"]

    if not files:
        print("No .PRDR files found.")
        return

    converted = 0
    for source in files:
        relative = source.relative_to(root)
        destination = (output_root / relative).with_suffix(".jpg")
        # Avoid overwriting an existing JPG.
        if destination.exists():
            print(f"SKIP (already exists): {destination}")
            continue

        try:
            if convert_prdr(source, destination):
                converted += 1
                print(f"OK: {source} -> {destination}")
            else:
                print(f"NO EMBEDDED JPEG FOUND: {source}")
        except Exception as exc:
            print(f"ERROR: {source}: {exc}")

    print(f"\nFinished: {converted} file(s) converted out of {len(files)} PRDR file(s).")

if __name__ == "__main__":
    main()
