"""Build a patch, round-trip the packaged installer, never archive generated game files."""
import base64
import json
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

from install import V3, bsdiff4, digest, unpack

variant = sys.argv[1]
assert variant in ("pure", "extras")
build = Path(".local") / variant / "CoCX"
package = Path("bundle") / variant
data = package / "patch"
data.mkdir(parents=True)
base = Path("original.swf").read_bytes()
assert digest(base) == V3


def read_bundle(name):
    raw = (build / "engine" / name).read_text("utf8")
    return json.loads(raw.removeprefix("Object.assign(window.bundles,").removesuffix(");"))


target = unpack(base64.b64decode(read_bundle("stream.js")["play.swf"][1]))
assert target[:3] == b"CWS" and b"COCXZH01:" in target
delta = bsdiff4.diff(unpack(base), target)
(data / "zh.bsdiff").write_bytes(delta)
media = read_bundle("media.js")
font = base64.b64decode(media.pop("CoCXHan.ttf")[1])
(data / "CoCXHan.ttf").write_bytes(font)
manifest = {k: [mime, digest(base64.b64decode(content))] for k, (mime, content) in media.items()}
assert manifest
(data / "manifest.json").write_text(json.dumps({"target": digest(target), "media": manifest}), encoding="utf8")
for name in ("Start.html", "README.txt", "EXTRAS.txt", "engine/stream.html", "engine/run.js",
             "engine/engine.js", "engine/ruffle.js", "engine/OFL.txt", "engine/LICENSE_APACHE", "engine/LICENSE_MIT"):
    dest = package / "CoCX" / name
    dest.parent.mkdir(exist_ok=True, parents=True)
    shutil.copyfile(build / name, dest)
shutil.copyfile("LICENSE", package / "LICENSE-zh.txt")
shutil.copyfile("installer/Install.exe", package / "Install.exe")
shutil.copyfile("notes.md", package / "安装说明.txt")
archive = Path("dist") / f"CoCX-v3-zhCN-{variant}.zip"
with zipfile.ZipFile(archive, "x", zipfile.ZIP_DEFLATED, compresslevel=6) as out:
    for f in package.rglob("*"):
        if f.is_file():
            out.write(f, f.relative_to(package))
test = Path("test") / variant
with zipfile.ZipFile(archive) as out:
    assert not any(n.endswith((".swf", "media.js", "stream.js", ".as")) for n in out.namelist())
    out.extractall(test)
subprocess.run([test / "Install.exe", "--test", "source.zip", "original.swf"], check=True)
for name in ("media.js", "stream.js"):
    rebuilt = (test / "CoCX/engine" / name).read_text("utf8")
    expected = (build / "engine" / name).read_text("utf8")
    assert rebuilt == expected, name
print(variant, "verified", len(delta), "delta bytes", len(media), "media entries")
