#!/usr/bin/env python3
"""Verify the locally downloaded Wan2.1 mobile model pack against its lock file."""
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / "engine" / "wan" / "MODEL_PACK_LOCK.json"
MODEL_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "models" / "wan2.1-mobile"
lock = json.loads(LOCK.read_text(encoding="utf-8"))
failed = False

for item in lock["files"]:
    path = MODEL_DIR / item["path"]
    if not path.is_file():
        print(f"MISSING {path}")
        failed = True
        continue
    size = path.stat().st_size
    if size != item["bytes"]:
        print(f"SIZE MISMATCH {path}: expected {item['bytes']}, got {size}")
        failed = True
        continue
    digest = sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    actual = digest.hexdigest()
    if actual != item["sha256"]:
        print(f"SHA256 MISMATCH {path}: expected {item['sha256']}, got {actual}")
        failed = True
    else:
        print(f"OK {path.name} ({size:,} bytes)")

if failed:
    raise SystemExit(1)
print(f"Model pack verified: {lock['id']} ({lock['totalBytes']:,} bytes)")
