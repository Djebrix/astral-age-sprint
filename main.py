# SPDX-License-Identifier: MIT
"""Astral Age Sprint entry.

Copies the judge sheet (keyframes.jpg, 8 stills of video.mp4) to
/output/entry.png and prints that path. Stdlib only, no network.
The video itself was made beforehand by make_video.py in this repo.
"""

import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))


def main() -> None:
    src = os.path.join(HERE, "keyframes.jpg")
    if not os.path.isfile(src):
        raise SystemExit(f"missing judge sheet: {src}")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "entry.png")
    shutil.copyfile(src, out)
    if os.path.getsize(out) == 0:
        raise SystemExit("copied entry.png is empty")
    if os.path.getsize(out) > 1048576:
        raise SystemExit("entry.png exceeds the 1 MiB gate")
    print(out)


if __name__ == "__main__":
    main()
