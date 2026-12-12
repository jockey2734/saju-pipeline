"""평가 결과 비교표 생성 — eval/results_*.json 을 마크다운으로."""
import argparse, glob, json, os, sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
EVAL = os.path.join(HERE, "eval")

ORDER = ["deepseek_flash", "qwen38_v2", "coder30b", "deepseek_v4pro"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-items", type=int, default=20)
    ap.add_argument("--out", default="")
    ap.add_argument("--include-long", action="store_true")
    args = ap.parse_args()

    rows = []
    for f in sorted(glob.glob(os.path.join(EVAL, "results_*.json"))):
        tag = os.path.basename(f)[len("results_"):-len(".json")]
        if tag.startswith("long_") and not args.include_long:
            continue
        s = json.load(open(f, encoding="utf-8"))["summary"]
        if s.get("items", 0) < args.min_items:
            continue
        rows.append((tag, s))

    rows.sort(key=lambda r: ORDER.index(r[0]) if r[0] in ORDER else 99)

    hdr = ("| 모델 | 문항 | schema | 충실도 | precision | recall | 환각 | 빈출력 | 시간 |\n"
           "|---|---|---|---|---|---|---|---|---|")
    lines = [hdr]
    for tag, s in rows:
        lines.append(
            f"| {tag} | {s['items']} | {s['schema_pass']:.3f} | {s.get('faithfulness', 0):.3f} | "
            f"{s['precision']:.3f} | {s['recall']:.3f} | {s['hallucinated_quotes']} | "
            f"{s.get('empty_outputs', 0)} | {s['elapsed_s']:.0f}s |")
    text = "\n".join(lines)
    print(text)

    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text + "\n")
        print(f"\n저장: {args.out}")


if __name__ == "__main__":
    main()
