"""원문 코퍼스에서 주제별 후보 구절 추출 — 골드셋 원료."""
import glob, json, os, re, sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

RAW = r"C:\Users\User\Desktop\사주\research\raw"
OUT = r"C:\Users\User\Desktop\사주\research\chunks"
os.makedirs(OUT, exist_ok=True)

# 간체자 기준 키워드 (위키문헌 판본이 간체)
TOPICS = {
    "A1_일간본성": ["戊土"],
    "A2_조후":     ["解冻", "调候", "严寒", "冬月"],
    "A3_억부":     ["身强", "身弱", "泄气", "通关", "太过", "不及"],
    "A4_격국":     ["格局", "正财格", "月令", "财格"],
    "A5_용신":     ["用神", "相神", "喜神", "忌神"],
    "A6_식상":     ["食神", "泄秀", "庚金"],
    "A7_재성":     ["正财", "财多", "财旺", "子水"],
    "A8_관성":     ["官星", "制土", "官杀"],
    "A9_인성":     ["印绶", "正印", "丁火", "偏印"],
    "A10_육친":    ["妻财", "六亲", "夫妻", "夫妇"],
    "A11_형충합":  ["相害", "半合", "三合", "相冲"],
    "A12_통변":    ["应期", "岁运", "流年"],
    "A13_일주시주": ["戊辰", "丁巳"],
    "A14_대운":    ["大运", "顺行", "起运"],
    "A15_비겁":    ["比肩", "劫财", "夺财", "分财"],
    "A16_오행장부": ["五脏", "五藏", "藏府"],
    "B_子月戊土":  ["十一月", "子月", "仲冬"],
}

MIN_LEN, MAX_LEN = 20, 400


def paragraphs(path):
    """문서를 문단 단위로. '== 제목 ==' 은 섹션으로 보존."""
    section = ""
    out = []
    with open(path, encoding="utf-8", errors="ignore") as f:
        for line in f:
            s = line.strip()
            if not s:
                continue
            m = re.match(r"^=+\s*(.+?)\s*=+$", s)
            if m:
                section = m.group(1)
                continue
            # 너무 긴 줄은 문장 단위로 쪼갬
            if len(s) > MAX_LEN:
                for part in re.split(r"(?<=[。！？])", s):
                    part = part.strip()
                    if MIN_LEN <= len(part) <= MAX_LEN:
                        out.append((section, part))
            elif len(s) >= MIN_LEN:
                out.append((section, s))
    return out


corpus = {}
for p in sorted(glob.glob(os.path.join(RAW, "*.txt"))):
    corpus[os.path.basename(p)] = paragraphs(p)

print(f"문서 {len(corpus)}개, 문단 {sum(len(v) for v in corpus.values()):,}개")

for topic, kws in TOPICS.items():
    items, seen = [], set()
    for doc, paras in corpus.items():
        for sec, text in paras:
            if any(k in text for k in kws) and text not in seen:
                seen.add(text)
                items.append({"doc": doc, "section": sec, "text": text})
    path = os.path.join(OUT, f"{topic}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=1)
    print(f"  {topic:14s} {len(items):5d}건 -> {topic}.json")
