"""Apply a v3 translation delta locally. No files are written to the upstream tree."""
import base64
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import urllib.request
import zipfile
import zlib

import bsdiff4

V3 = "9f36ecb5da3bf867a13f3787708df9a67a4e6ca90b18e157bdbaecbfee9c2346"
REV = "5740010896c83dd5cf49f280d516d290e3edcdc5"
ZIP = f"CoC-Xianxia-Streamline-{REV}.zip"
SOURCE = "https://github.com/JesseppiM/CoC-Xianxia-Streamline/archive/" + REV + ".zip"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def unpack(data):
    if data[:3] == b"FWS":
        return data
    if data[:3] != b"CWS":
        raise ValueError("无法识别 SWF 压缩格式")
    return data[:8] + zlib.decompress(data[8:])


def bundle(path, records):
    js = {k: [mime, base64.b64encode(data).decode()] for k, (mime, data) in records.items()}
    path.write_text("Object.assign(window.bundles," + json.dumps(js) + ");", encoding="utf8")


def apply(folder, source, swf):
    engine = folder / "CoCX" / "engine"
    data = folder / "patch"
    meta = json.loads((data / "manifest.json").read_text("utf8"))
    base = swf.read_bytes()
    if digest(base) != V3:
        raise ValueError("原版不匹配，请选上游 v3 的 CoC_all_changes_v3.swf。")
    patched = bsdiff4.patch(unpack(base), (data / "zh.bsdiff").read_bytes())
    if digest(patched) != meta["target"]:
        raise ValueError("差分校验失败，请重新下载补丁。")
    target = patched[:8] + zlib.compress(patched[8:], 2)
    font = (data / "CoCXHan.ttf").read_bytes()
    assets = {"CoCXHan.ttf": ("font/ttf", font)}
    with zipfile.ZipFile(source) as archive:
        root, = {n.split("/")[0] for n in archive.namelist() if n.endswith("/classes/classes/CoC.as")}
        for key, (mime, sha) in meta["media"].items():
            raw = archive.read(root + "/" + key)
            if digest(raw) != sha:
                raise ValueError("原版资源版本不匹配 " + key)
            assets[key] = (mime, raw)
    with tempfile.TemporaryDirectory(dir=engine) as tmp:
        tmp = Path(tmp)
        bundle(tmp / "media.js", assets)
        bundle(tmp / "stream.js", {"play.swf": ("application/x-shockwave-flash", target)})
        for name in ("media.js", "stream.js"):
            (tmp / name).replace(engine / name)


def main():
    root = Path(sys.executable).resolve().parent
    if len(sys.argv) == 4 and sys.argv[1] == "--test":
        apply(root, Path(sys.argv[2]), Path(sys.argv[3]))
        return
    from tkinter import Tk, filedialog, messagebox
    window = Tk()
    window.withdraw()
    try:
        swf = root / "CoC_all_changes_v3.swf"
        if not swf.is_file():
            path = filedialog.askopenfilename(title="选择上游 v3 原版 SWF", filetypes=[("Flash", "*.swf")])
            if not path:
                return
            swf = Path(path)
        if digest(swf.read_bytes()) != V3:
            raise ValueError("需要未经修改的 CoC_all_changes_v3.swf")
        src = root / ZIP
        if not src.is_file():
            if messagebox.askyesno("获取配套资源", "需要 GitHub 上游 v3 源码 ZIP 提取图片和 XML。现在下载？\n选「否」可使用本地 ZIP。"):
                print("正在从上游下载资源，请稍候…", flush=True)
                with tempfile.TemporaryDirectory() as tmp:
                    src = Path(tmp) / ZIP
                    urllib.request.urlretrieve(SOURCE, src)
                    apply(root, src, swf)
            else:
                path = filedialog.askopenfilename(title="选择配套源码 ZIP", filetypes=[("ZIP", "*.zip")])
                if not path:
                    return
                apply(root, Path(path), swf)
        else:
            apply(root, src, swf)
        messagebox.showinfo("安装完成", "请用 Edge 或 Chrome 打开 CoCX/Start.html。")
    except Exception as error:
        messagebox.showerror("安装失败", f"{error}\n请参考安装说明，检查原版文件、网络和目录写入权限。")
        raise


if __name__ == "__main__":
    main()
