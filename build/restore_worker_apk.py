"""Recreate the signed worker-compatible R18 APK alongside the extracted runtime."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile

SOURCE = "dd649923c49b64a738d560229010d4ff8e950e3c0c828a342f347bcd1d79fbd0"
TARGET = "2903de80a309e7096f2beee24ef545b02fbb4bf51bec3215c0bfae3c1e0a2c77"
WORKER = "6ad51a37d63637b4979af106bff6052f1375c4efb623e5119f0a29e8a19884c7"
OUTPUT_NAME = "FRXY-4.3.100-online-merged-r18.apk"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def restore(apk, folder):
    root = folder / "worker-base"
    target = folder / "release" / OUTPUT_NAME
    if target.exists():
        if digest(target) == TARGET:
            return target
        raise FileExistsError(f"Refusing to replace {target}")
    if digest(apk) != SOURCE:
        raise ValueError("Expected the official project R40 player APK")
    recipe = json.loads((root / "recipe.json").read_text(encoding="utf8"))
    if (recipe["source_sha256"], recipe["target_sha256"]) != (SOURCE, TARGET):
        raise ValueError("Unexpected APK pair")
    if sum(s["length"] for s in recipe["spans"]) != 1955140016:
        raise ValueError("Unexpected output size")
    target.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as temp:
        stage = Path(temp) / OUTPUT_NAME
        with apk.open("rb") as base, (root / "base.delta").open("rb") as delta, stage.open("xb") as out:
            for span in recipe["spans"]:
                remaining = span["length"]
                if type(remaining) is not int or remaining <= 0:
                    raise ValueError("Invalid span")
                stream = delta
                if "source" in span:
                    base.seek(span["source"])
                    stream = base
                while remaining:
                    chunk = stream.read(min(remaining, 1024 * 1024))
                    if not chunk:
                        raise ValueError("Incomplete input")
                    out.write(chunk)
                    remaining -= len(chunk)
            if delta.read(1):
                raise ValueError("Unexpected extra data")
        if digest(stage) != TARGET:
            raise ValueError("Reconstructed APK failed SHA-256 verification")
        os.link(stage, target)
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("apk", type=Path, help="Signed R40 player APK")
    parser.add_argument("--runtime", type=Path, default=Path(__file__).resolve().parent,
                        help="Directory containing the extracted ServerRuntime ZIP")
    args = parser.parse_args()
    worker = args.runtime / "local_server/runtime/script.native-worker.npk"
    manifest = json.loads(worker.with_suffix(".manifest.json").read_text(encoding="utf8"))
    if (digest(worker) != WORKER or manifest["sha256"] != WORKER
            or manifest["public_updater_enabled"] is not False):
        raise ValueError("Worker verification failed")
    print("Verified worker APK:", restore(args.apk, args.runtime))


if __name__ == "__main__":
    main()
