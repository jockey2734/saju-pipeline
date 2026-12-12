"""원문에서 좁게 찾아보기 — 큰 파일을 통째로 읽지 않기 위한 도구.

    python research/peek.py 水局 --file 三命通會_全覽 --n 5 --context 1

출력은 "줄번호 + 일치 줄 + 앞뒤 1줄"로 제한한다. 파일 전체를 읽지 않는다.
"""
import argparse
import glob
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "raw")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("query")
    ap.add_argument("--file", default="", help="파일 이름 일부 (없으면 전체 검색)")
    ap.add_argument("--n", type=int, default=5, help="최대 일치 수")
    ap.add_argument("--context", type=int, default=1, help="앞뒤 줄 수")
    ap.add_argument("--max-chars", type=int, default=120, help="줄당 최대 표시 글자")
    a = ap.parse_args()

    paths = [p for p in glob.glob(os.path.join(RAW, "*.txt"))
             if not a.file or a.file in os.path.basename(p)]
    if not paths:
        print("파일 없음:", a.file)
        return 1

    shown = 0
    for path in sorted(paths):
        lines = open(path, encoding="utf-8", errors="ignore").read().splitlines()
        for i, line in enumerate(lines):
            if a.query not in line:
                continue
            lo, hi = max(0, i - a.context), min(len(lines), i + a.context + 1)
            print(f"--- {os.path.basename(path)}:{i+1}")
            for j in range(lo, hi):
                mark = ">" if j == i else " "
                t = lines[j].strip()
                print(f"{mark} {t[:a.max_chars]}")
            shown += 1
            if shown >= a.n:
                print(f"\n(표시 {shown}건에서 중단. --n 으로 늘릴 수 있다)")
                return 0
    print(f"\n일치 {shown}건")
    return 0


if __name__ == "__main__":
    sys.exit(main())
