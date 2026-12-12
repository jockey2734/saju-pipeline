"""원국 → 보고서(JSON + Markdown).

원칙: 사실(A)과 근거(원문 인용)를 먼저 내고, 판단은 비워 둔다.
이 도구는 해석을 생성하지 않는다. 근거를 정리하고 판단 항목을 드러낸다.
"""
import argparse
import datetime as dt
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import chart as C          # noqa: E402
import saju_calc as S      # noqa: E402
from verify_quotes import Corpus, norm  # noqa: E402

RAW = os.path.join(HERE, "raw")
OUTDIR = os.path.join(HERE, "..", "data")


def paragraphs(doc):
    """raw 파일 → (섹션, 문단) 목록. build_goldset과 같은 규칙."""
    path = os.path.join(RAW, doc if doc.endswith(".txt") else doc + ".txt")
    if not os.path.exists(path):
        return []
    out, sec = [], ""
    for line in open(path, encoding="utf-8", errors="ignore"):
        s = line.strip()
        if not s:
            continue
        m = re.match(r"^=+\s*(.+?)\s*=+$", s)
        if m:
            sec = m.group(1)
            continue
        if 10 <= len(s) <= 500:
            out.append((sec, s))
        elif len(s) > 500:
            for part in re.split(r"(?<=[。！？])", s):
                part = part.strip()
                if 10 <= len(part) <= 500:
                    out.append((sec, part))
    return out


def gather(pillars):
    """B축 타깃마다 후보 인용을 결정적으로 모은다(모델 호출 없음)."""
    corpus = Corpus(RAW)
    rows = []
    for t in C.b_targets(pillars):
        key = t["key"]
        strict = t.get("strict", [])
        paras = paragraphs(t["doc"])
        if t.get("section"):
            paras = [x for x in paras if t["section"] in x[0]]
        if t.get("anchor"):
            paras = [x for x in paras if t["anchor"] in x[1]]
        elif t.get("kw"):
            paras = [x for x in paras if any(k in x[1] for k in t["kw"])]
        hits = []
        for sec, txt in paras:
            for sent in re.split(r"(?<=[。！？；])", txt):
                sent = sent.strip()
                if len(sent) < 10:
                    continue
                if strict and not any(k in sent for k in strict):
                    continue
                if not corpus.exists(sent):
                    continue
                hits.append({"source": t["doc"] + ".txt", "section": sec, "quote": sent})
                if len(hits) >= 3:
                    break
            if len(hits) >= 3:
                break
        rows.append({"topic": key, "candidates": hits})
    return rows


def build(birth, male, lon=127.0):
    p = S.four_pillars(birth, lon=lon)
    dw = S.daewun(birth, p, male)
    a = C.analyse(p)
    import shensha as SH
    sha_rows = SH.compute(p, p["일"][0])
    sha = [{"name": r[0], "kind": r[1], "positions": r[3], "note": r[4]}
           for r in sha_rows if r[3] != "—"]
    return {
        "input": {"birth": birth.isoformat(sep=" "), "male": male, "longitude": lon},
        "facts": {
            "pillars": {k: p[k][0] + p[k][1] for k in ("년", "월", "일", "시")},
            "day_master": a["dm"] + a["dm_elem"],
            "elements": a["counts"],
            "roles": a["roles"],
            "sanhe": a["sanhe"],
            "daewun": {"direction": "순행" if dw["forward"] else "역행",
                       "start_months": dw["start_months"],
                       "list": dw["list"][:8]},
        },
        "shensha": sha,
        "evidence": gather(p),
        "open_questions": [
            {"id": "Q1", "text": "조후(계절 한난)와 억부(강약)가 충돌할 때 어느 쪽을 우선하는가"},
            {"id": "Q2", "text": "원전이 제시한 조건 중 원국이 충족하지 못하는 항목을 어떻게 해소하는가"},
            {"id": "Q3", "text": "용신 판정: 어느 유파를 채택하는가"},
        ],
        "grades": {
            "A": "원전 원문에 직접 서술. verify_quotes로 대조됨",
            "B": "원전에서 유추. 직접 서술 없음",
            "C": "현대 해석·유파 의존. 원전 근거 없음",
        },
    }


def to_markdown(r):
    f = r["facts"]
    sha = r.get("shensha", [])
    L = [f"# 사주 보고서", "",
         f"- 생시: {r['input']['birth']} (경도 {r['input']['longitude']}°)",
         f"- 사주: **{' '.join(f['pillars'].values())}**",
         f"- 일간: {f['day_master']} | 오행: {f['elements']} | 삼합: {f['sanhe'] or '없음'}",
         f"- 십신: {f['roles']}",
         f"- 대운: {f['daewun']['direction']} · {f['daewun']['start_months']:.2f}개월",
         f"  {' '.join(f['daewun']['list'])}", "",
         "---", "", "## 신살 (계산)", "",
         "| 신살 | 구분 | 자리 | 비고 |", "|---|---|---|---|"]
    for x in sha:
        L.append(f"| {x['name']} | {x['kind']} | {x['positions']} | {x['note']} |")
    L += ["", "---", "", "## 근거 후보 (원문 인용)", "",
         "> 전부 원문에 실재하는 문장이다. **판단이 아니라 후보다.**", ""]
    for row in r["evidence"]:
        if not row["candidates"]:
            continue
        L.append(f"### {row['topic']}")
        for c in row["candidates"]:
            L.append(f"- 「{c['quote']}」  \n  — {c['source']} / {c['section']}")
        L.append("")
    L += ["---", "", "## 판단 필요 (사람 몫)", ""]
    for q in r["open_questions"]:
        L.append(f"- **{q['id']}** {q['text']}")
    L += ["", "## 등급", ""]
    for k, v in r["grades"].items():
        L.append(f"- **{k}** — {v}")
    L += ["", "이 보고서는 해석을 생성하지 않는다. 근거와 판단 항목만 정리한다."]
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", required=True)
    ap.add_argument("--time", default="12:00")
    ap.add_argument("--male", type=int, default=1)
    ap.add_argument("--lon", type=float, default=127.0)
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    y, m, d = map(int, a.date.split("-"))
    hh, mi = map(int, a.time.split(":"))
    r = build(dt.datetime(y, m, d, hh, mi), bool(a.male), a.lon)

    md = to_markdown(r)
    print(md)
    if a.out:
        os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
        json.dump(r, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"\n저장: {a.out}")


if __name__ == "__main__":
    main()
