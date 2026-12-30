"""Bind public text coordinates to the user's own Streamline v3 sources."""
from collections import Counter
from functools import lru_cache
import json
from pathlib import Path

from index import decode, esc, lexer

HERE = Path(__file__).resolve().parent
CACHE = HERE.parents[1] / ".local" / "v3-keys.json"
PREFIX = "@v3:"


def joined_literals(source):
    """Include tooltips built by joining adjacent AS3 string literals with +."""
    previous = None
    for match in lexer.finditer(source):
        if match[0].startswith("/"):
            continue
        value = esc.sub(decode, match[0][1:-1])
        if previous is not None and source[previous:match.start()].strip() == "+":
            current += value
            yield " ".join(current.split())
        else:
            current = value
        previous = match.end()


def locations(src, scanned):
    index = {}
    for name, texts in scanned.items():
        # The scanner records each literal once per file, at its first use.
        numbers = Counter()
        file = {}
        for text, line in texts.items():
            numbers[line] += 1
            file[f"{line}.{numbers[line]}"] = text
        if name.endswith(".as"):
            raw = (src / name).read_text(encoding="utf-8-sig")
            for n, value in enumerate(joined_literals(raw), 1):
                file[f"J{n}"] = value
        index[name] = file
    return index


def prepare(src):
    from update import scan, snapshot

    scanned = scan(src)
    # Prevent a different upstream revision from silently shifting line numbers.
    baseline = json.loads((HERE / "baseline.json").read_text(encoding="utf-8"))
    if snapshot(scanned) != baseline:
        raise ValueError("原文索引与 Streamline v3 不符，请用 README 中指定的上游版本绑定。")
    index = locations(src, scanned)
    CACHE.parent.mkdir(exist_ok=True)
    CACHE.write_text(json.dumps(index, ensure_ascii=False), encoding="utf-8")
    print(f"已绑定 {len(index)} 个上游文件，索引仅保存在 {CACHE}")


@lru_cache(maxsize=1)
def reference():
    if not CACHE.is_file():
        raise SystemExit("请先执行 python CoCX/zh/bind.py <Streamline v3 源码目录>")
    return json.loads(CACHE.read_text(encoding="utf-8"))


def resolve(key, filename):
    if not key.startswith(PREFIX):
        return key
    position = key[len(PREFIX):]
    if filename is None:
        filename, position = position.rsplit(":", 1)
    try:
        return reference()[filename][position]
    except KeyError as exc:
        raise ValueError(f"找不到原文位置：{filename}:{position}") from exc


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("src", type=Path, help="包含 classes 和 content 的 v3 源码目录")
    prepare(parser.parse_args().src.resolve())
