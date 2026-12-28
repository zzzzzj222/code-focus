#!/usr/bin/env python3
"""Read selected, numbered source lines, or verify a still-visible full read."""

import argparse
import hashlib
import re
import sys
from pathlib import Path

BLOCKED = re.compile(
    r"(^|/)(\.git|\.env[^/]*|\.netrc|\.npmrc|application-local\.[^/]+|id_rsa|id_ed25519|credentials?[^/]*|secrets?[^/]*)(/|$)|\.(pem|pfx|p12|key|db|log|sqlite\d*)$",
    re.IGNORECASE,
)


def read_source(path):
    if path.is_symlink() or not path.is_file() or BLOCKED.search(path.resolve().as_posix()):
        raise ValueError("仅可读取常规非敏感源码")
    if path.stat().st_size > 4 * 1024 * 1024:
        raise ValueError("超过 4 MiB，请指定更小的源文件")
    data = path.read_bytes()
    if b"\0" in data:
        raise ValueError("二进制文件")
    return data.decode("utf-8")


def full(path, text, seen):
    raw = (str(path.resolve()) + "\0" + text).encode()
    mark = hashlib.blake2s(raw, digest_size=10).hexdigest()
    if mark in seen:
        return f"{str(path)!r} {mark} 未变\n"
    return f"{str(path)!r} {mark} 全文\n" + text


def segment(s):
    m = re.fullmatch(r"([1-9]\d*)(?::([1-9]\d*))?", s)
    if not m or int(m[1]) > int(m[2] or m[1]):
        raise argparse.ArgumentTypeError("使用 12 或 12:34 这样的行号")
    return int(m[1]), int(m[2] or m[1])


def pick(text, queries, ranges, context):
    lines = text.splitlines()
    hits = [i for i, line in enumerate(lines, 1) if any(q in line for q in queries)]
    spans = list(ranges) + [(max(1, i - context), i + context) for i in hits]
    rows = []
    prev = 0
    for start, stop in sorted(spans):
        for i in range(max(start, prev + 1), min(len(lines), stop) + 1):
            rows.append(f"{i} {lines[i - 1]}")
            prev = i
    return len(hits), rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("files", type=Path, nargs="+")
    p.add_argument("-q", "--query", action="append", default=[])
    p.add_argument("-L", "--lines", action="append", type=segment, default=[])
    p.add_argument("-C", "--context", type=int, default=2)
    p.add_argument(
        "--limit", type=int, default=4800, help="shared character budget for the excerpt bodies"
    )
    p.add_argument("--full", action="store_true")
    p.add_argument("--seen", action="append", default=[])
    a = p.parse_args()
    if a.full == bool(a.query or a.lines) or (a.seen and not a.full):
        p.error("请选择 -q / -L 或 --full，--seen 仅用于 --full")
    if "" in a.query or a.context < 0 or a.limit < 1:
        p.error("关键词不能为空，上下文需非负，字符上限需大于零")
    left, failed = a.limit, False
    for path in a.files:
        try:
            text = read_source(path)
        except (OSError, ValueError) as exc:
            print(f"{str(path)!r} 读取失败 {exc}", file=sys.stderr)
            failed = True
            continue
        if a.full:
            result = full(path, text, a.seen)
            sys.stdout.write(result if result.endswith("\n") else result + "\n")
            continue
        hits, rows = pick(text, a.query, a.lines, a.context)
        print(f"{str(path)!r} 命中 {hits} 行，选取 {len(rows)} 行")
        for i, row in enumerate(rows):
            if len(row) + 1 > left:
                print(f"… 省略 {len(rows) - i} 行，从第 {row.split(' ', 1)[0]} 行起")
                break
            print(row)
            left -= len(row) + 1
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
