"""Build both SWF deltas. Only the browser patch and documentation leave CI."""
import base64
import bz2
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import zipfile
import zlib

import bsdiff4

from verify import verify_package

ROOT = Path(__file__).resolve().parents[1]
ZH = ROOT / "CoCX/zh"
sys.path.insert(0, str(ZH))
from compiler import compile_as3
from update import EDITIONS, guard, inject, merge

V3 = "9f36ecb5da3bf867a13f3787708df9a67a4e6ca90b18e157bdbaecbfee9c2346"
DETAIL = {
    "pure": "只改中文，建角、种族评分和存档规则沿用原版。",
    "extras": "含全部译文，另加多选建角、种族预览、招揽寻敌和部分菜单修复。",
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def unpack(data):
    if data[:3] == b"FWS":
        return data
    if data[:3] != b"CWS":
        raise ValueError("Unknown SWF compression")
    return data[:8] + zlib.decompress(data[8:])


def check_swf(data):
    """Validate the compiled payload and the actual embedded AS3 translation table."""
    if data[:3] != b"CWS":
        raise ValueError("Expected a zlib-compressed SWF")
    body = zlib.decompress(data[8:])
    if len(body) + 8 != int.from_bytes(data[4:8], "little"):
        raise ValueError("Incorrect SWF length")
    marker = b"COCXZH01:"
    start = body.index(marker + b"[[")
    # DefineBinaryData: UI16 tag, UI32 long length, UI16 id and UI32 reserved.
    tag, length = struct.unpack_from("<HI", body, start - 12)
    if tag != (87 << 6 | 63) or length < 6 + len(marker):
        raise ValueError("Invalid translation block")
    rows = json.loads(body[start + len(marker):start + length - 6])
    if len(rows) < 100_000 or not any(key.startswith("@s/") for key, _ in rows):
        raise ValueError("Translation table missing or incomplete")
    print("Verified SWF:", len(data), "bytes,", len(rows), "translation rows")


def encode(data):
    return base64.b64encode(zlib.compress(data)).decode("ascii")


def browser_delta(original, target):
    # Match uncompressed SWF bodies. Re-encode the three BSDIFF40 streams
    # with zlib so a local browser needs no WASM, network or external library.
    delta = bsdiff4.diff(unpack(original), target)
    magic, ctrl_len, diff_len, size = struct.unpack_from("<8sqqq", delta)
    if magic != b"BSDIFF40" or size != len(target) or min(ctrl_len, diff_len) <= 0:
        raise ValueError("Unexpected bsdiff header")
    split = 32 + ctrl_len
    control = bytearray()
    for count, literal, jump in struct.iter_unpack("<QQQ", bz2.decompress(delta[32:split])):
        # BSDIFF40 stores a negative seek as sign and magnitude.
        if jump >> 63:
            jump = -(jump & ((1 << 63) - 1))
        control.extend(struct.pack("<IIi", count, literal, jump))
    return {
        "originalSize": len(original), "original": digest(original),
        "size": size, "target": digest(target), "control": encode(control),
        "diff": encode(bz2.decompress(delta[split:split + diff_len])),
        "extra": encode(bz2.decompress(delta[split + diff_len:])),
    }


def compile_game(src, flex, variant, rows):
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory) / "work"
        template = Path(directory) / "template.swf"
        subprocess.run([sys.executable, "-X", "utf8", str(ZH / "source.py"),
                        str(src), str(work), "--variant", variant], check=True)
        compile_as3(work, flex, template)
        return inject(template.read_bytes(), rows)


def package(variant, base, target):
    spec = browser_delta(base, target)
    html = Path(__file__).with_name("patch.html").read_text("utf8")
    html = html.replace("{{EDITION}}", EDITIONS[variant]).replace("{{DETAIL}}", DETAIL[variant])
    html = html.replace("{{PATCH}}", json.dumps(spec, separators=(",", ":")))
    guide = Path(__file__).with_name("guide.txt").read_text("utf8")
    guide = guide.replace("{{EDITION}}", EDITIONS[variant]).replace("{{DETAIL}}", DETAIL[variant])
    archive = ROOT / "dist" / f"CoCX-v3-zhCN-{variant}.zip"
    with zipfile.ZipFile(archive, "x", zipfile.ZIP_DEFLATED) as out:
        out.writestr("Start.html", html)
        out.writestr("使用说明.txt", guide.encode("utf-8-sig"))
        out.write(ROOT / "LICENSE", "LICENSE-zh.txt")
        out.write(ROOT / "CoCX/EXTRAS.txt", "EXTRAS.txt")
        for name in ("CoCXHan.ttf", "OFL.txt"):
            out.write(ROOT / "CoCX/engine" / name, name)
    return archive


def main():
    src, flex = (Path(arg).resolve() for arg in sys.argv[1:])
    original = ROOT / "original.swf"
    base = original.read_bytes()
    if digest(base) != V3:
        raise ValueError("Wrong upstream SWF")
    guard(ZH / "lang")
    rows, _, bad = merge(ZH / "lang")
    if bad:
        raise ValueError(f"Translation mismatch: {bad[:3]}")
    hashes = set()
    for variant in ("pure", "extras"):
        print("Compiling", variant, flush=True)
        game = compile_game(src, flex, variant, rows)
        check_swf(game)
        target = unpack(game)
        hashes.add(digest(target))
        archive = package(variant, base, target)
        verify_package(archive, original, target, EDITIONS[variant])
    if len(hashes) != 2:
        raise ValueError("Both editions produced identical content")


if __name__ == "__main__":
    main()
