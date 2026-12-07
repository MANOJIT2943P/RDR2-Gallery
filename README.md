# RDR2 Gallery

A small local app that turns your Red Dead Redemption 2 in-game camera photos into a live gallery.
Give it the folder that holds your `PRDR*` photo files. It converts each photo to JPG and shows it in your
browser, and new photos appear a few seconds after you take them in the game.

Everything runs on your own computer. The server only listens on `127.0.0.1`, and nothing is uploaded.

## Install

Requires Python 3.10 or newer (developed on 3.12).

```bash
git clone <your-repo-url>
cd rdr2-gallery
pip install .
```

## Use

```bash
rdr2-gallery "C:\path\to\your\PRDR\folder"
```

Your browser opens at http://127.0.0.1:5127. You can also start it with no argument and paste the folder
into the box at the top of the page. The folder is remembered for next time.

Options: `--port 5127`, `--no-browser`. You can also run `python -m rdr2gallery`.

Tips: in Windows Explorer, hold Shift, right-click the folder and choose "Copy as path". Quotes around the
path are fine. Photos are searched in sub-folders too.

## How it works

- `rdr2gallery/convert_prdr_to_jpg.py` is the converter. It finds the JPEG embedded in each PRDR file and
  saves it as a JPG. The gallery calls its `convert_prdr()` function directly.
- `rdr2gallery/library.py` scans the folder every 2 seconds. A file is converted once its size stops
  changing, so a photo the game is still writing is not read half-finished. Converted JPGs and thumbnails
  are cached in `~/.rdr2-gallery/cache`, and your original files are never modified.
- `rdr2gallery/server.py` serves the gallery page and pushes live updates to the browser.

## Windows app (no Python needed)

Download `RDR2-Gallery.exe` from the Releases page and double-click it. A small window stays open while the
app runs (close it to stop the app), and your browser opens with the gallery. Paste your photo folder into
the box at the top. Windows SmartScreen may warn about an unknown publisher because the file is not code-signed;
choose "More info", then "Run anyway".

To build it yourself on Windows, run `build_exe.bat`. The result is `dist\RDR2-Gallery.exe`. Pushing a tag such as
`v0.1.0` to GitHub builds it automatically (see `.github/workflows/build-exe.yml`) and attaches it to a release.

## Develop

```bash
pip install -e ".[dev]"
pytest
```

## Notes

This project is not affiliated with or endorsed by Rockstar Games or Take-Two Interactive. Red Dead
Redemption is a trademark of its owner. Photos you take remain yours.

## License

MIT, see `LICENSE`.
