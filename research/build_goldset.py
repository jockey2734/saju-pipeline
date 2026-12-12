"""골드셋 생성 v2 — 섹션 직접 지정. quote는 원문에서 그대로."""
import glob, json, os, re, sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RAW = os.path.join(os.path.dirname(os.path.abspath(__file__)), "raw")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "eval", "goldset.json")

# topic -> [ {doc, section, kw, anchor, n} ]
TARGETS = {
    "A1_일간본성": [
        {"doc": "滴天髓", "anchor": "戊土固重", "n": 1},
        {"doc": "穷通宝鉴", "section": "三春戊土", "kw": ["戊土", "甲", "丙"], "n": 1},
        {"doc": "穷通宝鉴", "section": "三夏戊土", "kw": ["戊土", "壬", "癸"], "n": 1},
    ],
    "A2_조후": [
        {"doc": "穷通宝鉴", "section": "三冬戊土", "kw": ["丙", "甲", "严寒", "冰冻", "冬"], "n": 2},
        {"doc": "三命通會", "section": "论五行生克", "kw": ["寒", "水", "火"], "n": 1},
    ],
    "A3_억부": [
        {"doc": "滴天髓", "section": "衰旺論", "kw": ["旺", "衰", "强", "弱"], "n": 1},
        {"doc": "滴天髓", "section": "中和論", "kw": ["中和", "旺", "衰"], "n": 1},
        {"doc": "滴天髓", "section": "眾寡論", "kw": ["寡", "眾", "强", "弱"], "n": 1},
    ],
    "A4_격국": [
        {"doc": "滴天髓", "section": "格局論", "kw": ["格", "局"], "n": 2},
        {"doc": "淵海子平", "section": "论日为主", "kw": ["格", "日", "官", "财"], "n": 1},
    ],
    "A5_용신": [
        {"doc": "滴天髓", "section": "體用論", "kw": ["用", "體", "喜", "忌"], "n": 2},
        {"doc": "淵海子平", "section": "论大运", "kw": ["用神", "格"], "n": 1},
    ],
    "A6_식상": [
        {"doc": "淵海子平", "section": "论食神", "kw": ["食神"], "n": 2},
        {"doc": "淵海子平", "section": "论伤官", "kw": ["伤官"], "n": 1},
    ],
    "A7_재성": [
        {"doc": "淵海子平", "section": "论正财", "kw": ["财"], "n": 2},
    ],
    "A8_관성": [
        {"doc": "淵海子平", "section": "正官论", "kw": ["官"], "n": 1},
        {"doc": "淵海子平", "section": "论七杀", "kw": ["煞", "杀"], "n": 1},
        {"doc": "淵海子平", "section": "论官星太过", "kw": ["官"], "n": 1},
    ],
    "A9_인성": [
        {"doc": "淵海子平", "section": "论印綬", "kw": ["印"], "n": 2},
    ],
    "A10_육친": [
        {"doc": "淵海子平", "section": "六亲总篇", "kw": ["六亲", "妻", "父", "母"], "n": 1},
        {"doc": "淵海子平", "section": "论妻妾", "kw": ["妻"], "n": 1},
        {"doc": "淵海子平", "section": "论子息", "kw": ["子"], "n": 1},
    ],
    "A11_형충합": [
        {"doc": "滴天髓", "section": "戰合論", "kw": ["合", "戰", "沖", "冲"], "n": 1},
        {"doc": "淵海子平", "section": "论日为主", "kw": ["合", "冲"], "n": 1},
    ],
    "A12_통변": [
        {"doc": "滴天髓", "section": "歲運論", "kw": ["歲", "運", "岁", "运"], "n": 2},
    ],
    "A13_일주시주": [
        {"doc": "三命通會_卷八", "section": "六戊日丁巳时断", "kw": ["戊辰日", "丁巳", "戊日"], "n": 3},
    ],
    "A14_대운": [
        {"doc": "淵海子平", "section": "论大运", "kw": ["大运", "运"], "n": 2},
    ],
    "A15_비겁": [
        {"doc": "淵海子平", "section": "论劫财", "kw": ["劫财", "比肩"], "n": 2},
    ],
    "A16_오행장부": [
        {"doc": "三命通會", "section": "论疾病先知五脏六腑所属干支", "kw": ["五脏", "五藏", "病", "疾"], "n": 2},
    ],
    "B1_戊土": [
        {"doc": "滴天髓", "anchor": "戊土固重", "n": 1},
    ],
    "B2_子月": [
        {"doc": "穷通宝鉴", "section": "三冬戊土", "anchor": "十一二月", "n": 1},
        {"doc": "三命通會_卷二", "section": "论五行生克", "anchor": "子", "n": 1},
    ],
    "B3_戊辰日": [
        {"doc": "三命通會_卷八", "section": "六戊日丁巳时断", "kw": ["戊辰日"], "n": 1},
    ],
    "B4_丁巳時": [
        {"doc": "三命通會_卷八", "section": "六戊日丁巳时断", "kw": ["丁巳时", "戊日丁巳"], "n": 1},
    ],
    "B5_土旺無木": [
        {"doc": "穷通宝鉴", "section": "三春戊土", "kw": ["甲", "疏", "土"], "n": 1},
        {"doc": "穷通宝鉴", "section": "三冬戊土", "kw": ["甲", "土", "丙"], "n": 1},
    ],
    "B6_비겁탈재": [
        {"doc": "淵海子平", "section": "论劫财", "kw": ["财", "劫"], "n": 2},
    ],
    "B7_三合水局": [
        {"doc": "淵海子平", "section": "论日为主", "kw": ["三合", "申子辰", "合"], "n": 1},
        {"doc": "滴天髓", "section": "方局論", "kw": ["局", "三合", "方"], "n": 1},
    ],
    "B8_食神生財": [
        {"doc": "淵海子平", "section": "论食神", "kw": ["财", "食神"], "n": 2},
    ],
}

MUST_NOT = {
    "A1_일간본성": ["纳音", "空亡"], "A2_조후": ["纳音", "六亲"],
    "A3_억부": ["纳音", "空亡"], "A4_격국": ["纳音", "神煞"],
    "A5_용신": ["纳音", "神煞"], "A6_식상": ["纳音", "空亡"],
    "A7_재성": ["纳音", "神煞"], "A8_관성": ["纳音", "空亡"],
    "A9_인성": ["纳音", "神煞"], "A10_육친": ["纳音", "空亡"],
    "A11_형충합": ["纳音", "神煞"], "A12_통변": ["纳音", "空亡"],
    "A13_일주시주": ["纳音", "神煞"], "A14_대운": ["纳音", "空亡"],
    "A15_비겁": ["纳音", "神煞"], "A16_오행장부": ["纳音", "空亡"],
    "B1_戊土": ["纳音", "空亡"], "B2_子月": ["纳音", "神煞"],
    "B3_戊辰日": ["纳音", "空亡"], "B4_丁巳時": ["纳音", "神煞"],
    "B5_土旺無木": ["纳音", "空亡"],
}

# 주제 핵심어가 우연히 들어간 무관 문장을 거르는 제외어
EXCLUDE = {
    "A11_형충합": ["倒冲", "飞天禄马", "井栏叉"],
}

TERMS = ["戊土","丙火","丁火","庚金","甲木","乙木","壬水","癸水","子水","正财","偏财",
         "食神","伤官","正印","偏印","正官","七杀","比肩","劫财","用神","格局","月令",
         "大运","流年","身强","身弱","调候","泄气","通关","三合","半合","相冲","相害",
         "印綬","食伤","财官","纳音","神煞"]

# 기대 quote가 반드시 포함해야 하는 핵심어 (주제 오라벨 방지)
STRICT = {
    "A1_일간본성": ["戊土"],
    "A2_조후":     ["寒", "暖", "调候", "調候", "丙", "冬", "冰"],
    "A3_억부":     ["旺", "衰", "强", "強", "弱"],
    "A4_격국":     ["格"],
    "A5_용신":     ["用神", "用", "喜", "忌", "相神", "體用"],
    "A6_식상":     ["食神", "傷官", "伤官", "食", "傷"],
    "A7_재성":     ["财", "財"],
    "A8_관성":     ["官", "杀", "煞", "殺"],
    "A9_인성":     ["印"],
    "A10_육친":    ["六亲", "六親", "妻", "父", "母", "子"],
    "A11_형충합":  ["合", "冲", "沖", "刑", "害", "戰"],
    "A12_통변":    ["岁", "歲", "运", "運", "流年"],
    "A13_일주시주": ["戊辰", "丁巳"],
    "A14_대운":    ["大运", "大運", "运", "運"],
    "A15_비겁":    ["比肩", "劫财", "劫財", "劫"],
    "A16_오행장부": ["五脏", "五臟", "病", "疾"],
    "B1_戊土":     ["戊"],
    "B2_子月":     ["十一", "十二", "寒", "冰"],
    "B3_戊辰日":   ["戊辰"],
    "B4_丁巳時":   ["丁巳"],
    "B5_土旺無木": ["土", "甲", "木"],
    "B6_비겁탈재": ["财", "財"],
    "B7_三合水局": ["水局", "申子辰", "三合水"],
    "B8_食神生財": ["食神", "财", "財"],
}


def load(doc_filter):
    out = []
    for p in sorted(glob.glob(os.path.join(RAW, "*.txt"))):
        base = os.path.basename(p).replace(".txt", "")
        if not base.startswith(doc_filter):
            continue
        sec = ""
        for line in open(p, encoding="utf-8", errors="ignore"):
            s = line.strip()
            if not s:
                continue
            m = re.match(r"^=+\s*(.+?)\s*=+$", s)
            if m:
                sec = m.group(1); continue
            if 20 <= len(s) <= 500:
                out.append((base, sec, s))
            elif len(s) > 500:
                for part in re.split(r"(?<=[。！？])", s):
                    part = part.strip()
                    if 20 <= len(part) <= 500:
                        out.append((base, sec, part))
    return out


pool = {}
for tgt_list in TARGETS.values():
    for t in tgt_list:
        pool.setdefault(t["doc"], load(t["doc"]))

HERE = os.path.dirname(os.path.abspath(__file__))


def _apply_chart(path=None):
    """원국에서 B축 타깃을 만든다. --chart <json> 또는 data/saju.json."""
    try:
        import chart as _c
    except ImportError:
        return None
    if "--chart" in sys.argv:
        path = sys.argv[sys.argv.index("--chart") + 1]
    path = path or os.path.join(HERE, "..", "data", "saju.json")
    try:
        p = _c.load(path=path)
    except SystemExit:
        return None
    for k in [k for k in list(TARGETS) if k.startswith("B")]:
        TARGETS.pop(k, None)
        STRICT.pop(k, None)
        MUST_NOT.pop(k, None)
    for t in _c.b_targets(p):
        key = t.pop("key")
        TARGETS[key] = [t]
        STRICT[key] = t.get("strict", [])
        MUST_NOT[key] = ["纳音", "空亡"]
    return p


_APPLIED = _apply_chart()

if __name__ == "__main__":
    items, n = [], 1
    for topic, tgts in TARGETS.items():
        for t in tgts:
            paras = pool.get(t["doc"], [])
            if t.get("section"):
                paras = [x for x in paras if t["section"] in x[1]]
            if t.get("anchor"):
                paras = [x for x in paras if t["anchor"] in x[2]]
            elif t.get("kw"):
                paras = [x for x in paras if any(k in x[2] for k in t["kw"])]
            if not paras:
                print(f"  !! {topic} / {t['doc']} {t.get('section','')}: 후보 0")
                continue
            made = 0
            want = max(1, t["n"] * int(os.environ.get("GOLDSET_SCALE", "1")))
            for base, sec, txt in paras:
                if made >= want:
                    break
                keys = [t["anchor"]] if t.get("anchor") else t.get("kw", [])
                strict = STRICT.get(topic, keys)
                expected = []
                for sent in re.split(r"(?<=[。！？；])", txt):
                    sent = sent.strip()
                    ex = EXCLUDE.get(topic, [])
                    if any(x in sent for x in ex):
                        continue
                    if len(sent) >= 10 and any(k in sent for k in strict):
                        expected.append({"quote": sent,
                                         "topic_tag": topic.split("_", 1)[-1],
                                         "terms": [x for x in TERMS if x in sent]})
                if not expected:
                    continue
                items.append({"id": f"{'A' if topic[0]=='A' else 'B'}{n:02d}",
                              "axis": topic[0], "topic": topic,
                              "source": base + ".txt", "section": sec,
                              "chunk": txt,
                              "question": f"다음 원문에서 '{topic.split('_',1)[-1]}'에 해당하는 구절을 모두 추출하라",
                              "expected": expected,
                              "must_not": MUST_NOT.get(topic, [])})
                n += 1
                made += 1

    # 중복 제거: 같은 (chunk, quote)가 다른 주제 라벨로 두 번 들어가는 것을 막는다
    seen = set()
    keep_flag = [False] * len(items)
    # B축(원국 직결)이 우선권을 갖는다. A축이 같은 문장을 먼저 먹지 않도록.
    order = sorted(range(len(items)), key=lambda i: 0 if items[i]["axis"] == "B" else 1)
    for idx in order:
        it = items[idx]
        keep = [e for e in it["expected"] if (it["chunk"], e["quote"]) not in seen]
        for e in keep:
            seen.add((it["chunk"], e["quote"]))
        it["expected"] = keep
        keep_flag[idx] = bool(keep)
    deduped = [it for it, f in zip(items, keep_flag) if f]
    ca = cb = 0
    for it in deduped:
        if it["axis"] == "A":
            ca += 1; it["id"] = f"A{ca:02d}"
        else:
            cb += 1; it["id"] = f"B{cb:02d}"
    removed = len(items) - len(deduped)
    items = deduped
    if removed:
        print(f"  중복 제거: {removed}문항")

    json.dump(items, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"생성 {len(items)}문항 | quote {sum(len(x['expected']) for x in items)}개 -> {OUT}")
