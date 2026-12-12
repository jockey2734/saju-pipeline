"""주제별 근거 수집 — 원문 후보를 400자로 쪼개 로컬 모델로 quote 추출.

해석은 하지 않는다. 근거 표만 만든다.
"""
import argparse, glob, json, os, sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from run_eval import SYSTEM, HINTS, ask, extract_quotes, split_text, start_server  # noqa: E402
from verify_quotes import Corpus, norm  # noqa: E402

CHUNKS = os.path.join(HERE, "chunks")
OUTDIR = os.path.join(HERE, "out")
CHART = ["戊", "子", "辰", "巳", "丁", "庚"]
PORT = 8082


def rank(paras):
    """사주 키워드가 많이 들어간 문단을 앞으로."""
    return sorted(paras, key=lambda p: -sum(2 for k in CHART if k in p["text"]) - len(p["text"]) / 500)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--topics", nargs="+", required=True)
    ap.add_argument("--limit", type=int, default=30, help="주제당 문단 수")
    ap.add_argument("--max-tokens", type=int, default=1200)
    args = ap.parse_args()

    os.makedirs(OUTDIR, exist_ok=True)
    corpus = Corpus()
    proc, log = start_server(
        r"D:\hf\models\Qwen3.8-27B\Qwen3.8-27B-UD-IQ4_XS.gguf")
    base = f"http://127.0.0.1:{PORT}/v1"

    try:
        for topic in args.topics:
            path = os.path.join(CHUNKS, f"{topic}.json")
            if not os.path.exists(path):
                print(f"!! {topic}: 파일 없음")
                continue
            paras = rank(json.load(open(path, encoding="utf-8")))[:args.limit]
            cn, kws = HINTS.get(topic, (topic, []))
            head = f"【检索主题】{cn}\n【关键词】{'、'.join(kws)}\n\n"

            seen, rows, calls = set(), [], 0
            for p in paras:
                for seg in split_text(p["text"], 400):
                    calls += 1
                    out = ""
                    for attempt in range(2):
                        try:
                            out = ask(head + f"【原文】\n{seg}", base, "", "local", args.max_tokens)
                            break
                        except Exception as e:
                            if attempt == 1:
                                print(f"   ERR {e}")
                    for q in extract_quotes(out)[0]:
                        nq = norm(q)
                        if not nq or nq in seen:
                            continue
                        if not corpus.exists(q):
                            continue          # 원문에 없으면 버린다
                        if kws and not any(k in q for k in kws):
                            continue          # 주제어 없는 인용은 버린다
                        seen.add(nq)
                        rows.append({"source": p["doc"], "section": p["section"], "quote": q})

            md = [f"# {topic} 근거\n", f"문단 {len(paras)} · 호출 {calls} · 인용 {len(rows)}\n",
                  "| 출처 | 섹션 | 원문 인용 |", "|---|---|---|"]
            for r in rows:
                md.append(f"| {r['source']} | {r['section']} | {r['quote']} |")
            outp = os.path.join(OUTDIR, f"{topic}.md")
            open(outp, "w", encoding="utf-8").write("\n".join(md) + "\n")
            print(f"{topic:14s} 문단 {len(paras):2d} 호출 {calls:3d} 인용 {len(rows):3d} -> {outp}")
    finally:
        proc.terminate()
        try:
            proc.wait(15)
        except Exception:
            proc.kill()
        log.close()


if __name__ == "__main__":
    main()
