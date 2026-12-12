"""긴 청크 골드셋 생성 — 기존 문항의 앞뒤 문단을 붙여 2000자 이상으로.

expected quote는 그대로 둔다. 긴 원문 속에 묻히게 만드는 것이 목적.
"""
import glob, json, os, re, sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "raw")
SRC = os.path.join(HERE, "eval", "goldset.json")
OUT = os.path.join(HERE, "eval", "goldset_long.json")
TARGET_LEN = 2000


def paragraphs(path):
    sec, out = "", []
    for line in open(path, encoding="utf-8", errors="ignore"):
        s = line.strip()
        if not s:
            continue
        m = re.match(r"^=+\s*(.+?)\s*=+$", s)
        if m:
            sec = m.group(1)
            continue
        if 20 <= len(s) <= 500:
            out.append((sec, s))
        elif len(s) > 500:
            for p in re.split(r"(?<=[。！？])", s):
                p = p.strip()
                if 20 <= len(p) <= 500:
                    out.append((sec, p))
    return out


docs = {os.path.basename(p): paragraphs(p) for p in glob.glob(os.path.join(RAW, "*.txt"))}
gold = json.load(open(SRC, encoding="utf-8"))

# 주제가 겹치지 않게 10개 선별
picked, seen_topic = [], set()
for it in gold:
    t = it["topic"]
    if t in seen_topic:
        continue
    seen_topic.add(t)
    picked.append(it)
    if len(picked) >= 10:
        break

items, n = [], 1
for it in picked:
    paras = docs.get(it["source"])
    if not paras:
        print(f"  !! {it['id']}: {it['source']} 문단 없음")
        continue
    idx = next((i for i, (_, s) in enumerate(paras) if it["chunk"] in s or s in it["chunk"]), None)
    if idx is None:
        print(f"  !! {it['id']}: chunk 위치 못 찾음")
        continue

    lo = hi = idx
    total = len(paras[idx][1])
    while total < TARGET_LEN and (lo > 0 or hi < len(paras) - 1):
        if lo > 0:
            lo -= 1
            total += len(paras[lo][1])
        if total >= TARGET_LEN:
            break
        if hi < len(paras) - 1:
            hi += 1
            total += len(paras[hi][1])

    window = paras[lo:hi + 1]
    chunk = "\n".join(s for _, s in window)
    items.append({
        "id": f"L{n:02d}",
        "axis": it["axis"],
        "topic": it["topic"],
        "source": it["source"],
        "section": window[len(window) // 2][0],
        "chunk": chunk,
        "question": it["question"],
        "expected": it["expected"],
        "must_not": it["must_not"],
        "origin_id": it["id"],
    })
    n += 1
    print(f"  {it['id']} -> L{n-1:02d} {len(chunk):5d}자 (문단 {hi-lo+1}개)")

json.dump(items, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
avg = sum(len(x["chunk"]) for x in items) // len(items)
print(f"\n{len(items)}문항 | 평균 {avg}자 -> {OUT}")

# 기대 quote가 새 chunk 안에 그대로 있는지
bad = [(x["id"], e["quote"][:30]) for x in items for e in x["expected"]
       if e["quote"] not in x["chunk"]]
print(f"quote 미포함: {len(bad)}")
for b in bad[:5]:
    print("  ", b)
