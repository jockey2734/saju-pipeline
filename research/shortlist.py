"""주제별 후보 구절 숏리스트 — 골드셋 선별용."""
import json, os, sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
OUT = r"C:\Users\User\Desktop\사주\research\chunks"
TOPICS = ["A1_일간본성","A2_조후","A3_억부","A4_격국","A5_용신","A6_식상",
          "A7_재성","A8_관성","A9_인성","A10_육친","A11_형충합","A12_통변",
          "A13_일주시주","A14_대운","A15_비겁","A16_오행장부","B_子月戊土"]

# 사주 관련 가점 키워드
CHART = ["戊", "子", "辰", "巳", "丁", "庚"]

PER = 5

for t in TOPICS:
    p = os.path.join(OUT, f"{t}.json")
    if not os.path.exists(p):
        print(f"\n## {t}: 없음"); continue
    items = json.load(open(p, encoding="utf-8"))
    # 길이 적당(40~200자) + 사주 키워드 가점 + 문서 다양성
    scored = []
    for it in items:
        txt = it["text"]
        if not (40 <= len(txt) <= 220):
            continue
        score = sum(2 for k in CHART if k in txt)
        scored.append((score, it))
    scored.sort(key=lambda x: -x[0])
    picked, docs = [], {}
    for score, it in scored:
        if docs.get(it["doc"], 0) >= 2:
            continue
        docs[it["doc"]] = docs.get(it["doc"], 0) + 1
        picked.append(it)
        if len(picked) >= PER:
            break
    print(f"\n## {t}  (전체 {len(items)}건)")
    for i, it in enumerate(picked):
        print(f"[{i}] {it['doc']} / {it['section']}")
        print(f"    {it['text'][:200]}")
