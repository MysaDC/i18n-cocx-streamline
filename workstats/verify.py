"""Exercise the exact release ZIP offline with the runner's desktop Chrome."""
from pathlib import Path
import tempfile
import zipfile
import zlib

from playwright.sync_api import sync_playwright


def verify_package(archive, original, target, edition):
    names = {"Start.html", "使用说明.txt", "LICENSE-zh.txt", "EXTRAS.txt", "CoCXHan.ttf", "OFL.txt"}
    with tempfile.TemporaryDirectory() as temp, sync_playwright() as p:
        folder = Path(temp)
        with zipfile.ZipFile(archive) as package:
            if sorted(package.namelist()) != sorted(names) or package.testzip() is not None:
                raise ValueError("Invalid package contents")
            package.extractall(folder)
        browser = p.chromium.launch(channel="chrome", headless=True)
        try:
            page = browser.new_page(accept_downloads=True, offline=True)
            page.on("pageerror", lambda e: print("Browser error:", e))
            page.goto((folder / "Start.html").as_uri())
            if edition not in page.title():
                raise ValueError("Wrong edition")
            invalid = folder / "bad.swf"
            with invalid.open("wb") as f:
                f.truncate(original.stat().st_size)
            page.locator("#file").set_input_files(str(invalid))
            page.locator("#status.error").wait_for()
            if "不匹配" not in page.locator("#status").inner_text() or page.locator("#save").is_visible():
                raise ValueError("Invalid SWF was not rejected")
            with page.expect_file_chooser() as chooser:
                page.locator("#choose").click()
            chooser.value.set_files(str(original))
            page.wait_for_function("() => !document.querySelector('#save').hidden || "
                                   "document.querySelector('#status').classList.contains('error')",
                                   timeout=120000)
            if not page.locator("#save").is_visible():
                raise ValueError(page.locator("#status").inner_text())
            with page.expect_download(timeout=60000) as download:
                page.locator("#save").click()
            if download.value.suggested_filename != "CoC_all_changes_v3.swf":
                raise ValueError("Wrong download name")
            actual = folder / download.value.suggested_filename
            download.value.save_as(str(actual))
            data = actual.read_bytes()
            if data[:8] + zlib.decompress(data[8:]) != target:
                raise ValueError("Browser output differs from compiler")
            print(archive.name, "verified offline in Chrome: rejected invalid input,",
                  "download matches compiled SWF after decompression", flush=True)
        finally:
            browser.close()
