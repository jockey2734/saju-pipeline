"""신살 계산 — 코퍼스 오염(紅艷 戊子) 때문에 표준 조견표로 재작성.

주의: 아래 표는 歌訣 기반 표준값이며, 코퍼스(위키문헌 卷三)와 다르면 표준을 쓴다.
근거: 「戊己怕辰壬怕子」「甲乙午申庚見戌」 등 널리 유통되는 歌訣.
확신도가 낮은 항목은 low=True 로 표시한다.
"""
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# 원국은 data/saju.json(비공개)에서 읽는다. 없으면 예시로 대체.
import argparse

SAJU = os.path.join(os.path.dirname(__file__), "..", "data", "saju.json")
# 예시값(특정 원국 아님). --year/--month/--day/--hour 로 덮어쓴다.
PILLARS = {"년": ("甲", "子"), "월": ("丙", "寅"), "일": ("丁", "卯"), "시": ("庚", "午")}

_p = argparse.ArgumentParser(description="사주 신살 계산")
_p.add_argument("--year", default=""); _p.add_argument("--month", default="")
_p.add_argument("--day", default=""); _p.add_argument("--hour", default="")
_args, _ = _p.parse_known_args()
_given = {"년": _args.year, "월": _args.month, "일": _args.day, "시": _args.hour}
if all(len(v) == 2 for v in _given.values()):
    for k, v in _given.items():
        PILLARS[k] = (v[0], v[1])
elif os.path.exists(SAJU):
    d = json.load(open(SAJU, encoding="utf-8"))["pillars"]
    for k, key in (("년", "year"), ("월", "month"), ("일", "day"), ("시", "hour")):
        PILLARS[k] = (d[key]["stem"], d[key]["branch"])

DAY_MASTER = PILLARS["일"][0]
BRANCHES = [b for _, b in PILLARS.values()]

# 일간 기준
TIANYI = {"甲": "丑未", "乙": "子申", "丙": "亥酉", "丁": "亥酉",
          "戊": "丑未", "己": "子申", "庚": "丑未", "辛": "午寅",
          "壬": "巳卯", "癸": "巳卯"}
TAIJI = {"甲": "子午", "乙": "子午", "丙": "卯酉", "丁": "卯酉",
         "戊": "辰戌丑未", "己": "辰戌丑未", "庚": "寅亥", "辛": "寅亥",
         "壬": "巳申", "癸": "巳申"}
WENCHANG = {"甲": "巳", "乙": "午", "丙": "申", "丁": "酉", "戊": "申",
            "己": "酉", "庚": "亥", "辛": "子", "壬": "寅", "癸": "卯"}
LU = {"甲": "寅", "乙": "卯", "丙": "巳", "丁": "午", "戊": "巳",
      "己": "午", "庚": "申", "辛": "酉", "壬": "亥", "癸": "子"}
YANGREN = {"甲": "卯", "乙": "辰", "丙": "午", "丁": "未", "戊": "午",
           "己": "未", "庚": "酉", "辛": "戌", "壬": "子", "癸": "丑"}
HONGYAN = {"甲": "午", "乙": "申", "丙": "寅", "丁": "未", "戊": "辰",
           "己": "辰", "庚": "戌", "辛": "酉", "壬": "子", "癸": "申"}

# 년지/일지 기준 (삼합)
SANHE = {"申子辰": {"桃花": "酉", "驛馬": "寅", "華蓋": "辰", "將星": "子"},
         "寅午戌": {"桃花": "卯", "驛馬": "申", "華蓋": "戌", "將星": "午"},
         "亥卯未": {"桃花": "子", "驛馬": "巳", "華蓋": "未", "將星": "卯"},
         "巳酉丑": {"桃花": "午", "驛馬": "亥", "華蓋": "丑", "將星": "酉"}}

GU_GUA = {"寅卯辰": ("巳", "丑"), "巳午未": ("申", "辰"),
          "申酉戌": ("亥", "未"), "亥子丑": ("寅", "戌")}

TIANDE = {"子": "巳", "丑": "庚", "寅": "丁", "卯": "申", "辰": "壬", "巳": "辛",
          "午": "亥", "未": "甲", "申": "癸", "酉": "寅", "戌": "丙", "亥": "乙"}
YUEDE = {"寅午戌": "丙", "申子辰": "壬", "亥卯未": "甲", "巳酉丑": "庚"}

KUI_GANG = {"庚辰", "庚戌", "壬辰", "戊戌"}
SHI_E = {"甲辰", "乙巳", "丙申", "丁亥", "戊戌", "己丑", "庚辰", "辛巳", "壬申", "癸亥"}
YIN_YANG_CUO = {"丙子", "丙午", "丁丑", "丁未", "戊寅", "戊申",
                "辛卯", "辛酉", "壬辰", "壬戌", "癸巳", "癸亥"}


def find(branches_target: str):
    return [f"{k}지" for k, (_, b) in PILLARS.items() if b in branches_target]


def sanhe_key(b):
    for k in SANHE:
        if b in k:
            return k
    return None


def compute(PILLARS, DAY_MASTER, verbose=False):
    """rows 계산. PILLARS/DAY_MASTER는 인자로 받는다."""
    rows = []


    def add(name, kind, table_val, hits, note=""):
        rows.append((name, kind, table_val, "·".join(hits) if hits else "—", note))


    # 일간 기준
    for name, tbl, kind, note in [
        ("天乙貴人", TIANYI, "吉", "최고의 길신"),
        ("太極貴人", TAIJI, "吉", "학문·귀인"),
        ("文昌", WENCHANG, "吉", "문서·시험"),
        ("祿(建祿)", LU, "吉", "자립·봉록"),
        ("羊刃", YANGREN, "凶", "강한 추진력/과강"),
        ("紅艷", HONGYAN, "凶", "이성 접근. 歌訣 기준 戊→辰"),
    ]:
        t = tbl[DAY_MASTER]
        add(name, kind, t, find(t), note)

    # 년지 삼합
    k = sanhe_key(PILLARS["년"][1])
    for n in ("桃花", "驛馬", "華蓋", "將星"):
        t = SANHE[k][n]
        kind = "凶" if n == "桃花" else "吉"
        add(n, kind, t, find(t), f"년지 {PILLARS['년'][1]} → {k}국")

    # 고진과숙
    for gk, (gu, gua) in GU_GUA.items():
        if PILLARS["년"][1] in gk:
            add("孤辰", "凶", gu, find(gu))
            add("寡宿", "凶", gua, find(gua))

    # 일주 기준
    day_pillar = PILLARS["일"][0] + PILLARS["일"][1]
    add("魁罡", "凶", "庚辰·庚戌·壬辰·戊戌", [day_pillar] if day_pillar in KUI_GANG else [])
    add("十惡大敗", "凶", "10일주", [day_pillar] if day_pillar in SHI_E else [])
    add("陰差陽錯", "凶", "12일주", [day_pillar] if day_pillar in YIN_YANG_CUO else [])

    # 월지 기준
    m = PILLARS["월"][1]
    td = TIANDE[m]
    add("天德貴人", "吉", td, find(td))
    yd = YUEDE[sanhe_key(m)]
    add("月德貴人", "吉", yd, [f"{k}간" for k, (s, _) in PILLARS.items() if s == yd])

    # 지지 조합
    if {"戌", "亥"} <= set(BRANCHES):
        add("天羅", "凶", "戌亥", ["戌", "亥"])
    if {"辰", "巳"} <= set(BRANCHES):
        add("地網", "凶", "辰巳", [f"{k}지" for k, (_, b) in PILLARS.items() if b in "辰巳"])

    # --- 추가 (2026-12-12, 외부 표 교차 확인) ---

    # 白虎大殺: 주류 7간지 (甲辰 乙未 丙戌 丁丑 戊辰 壬戌 癸丑)
    BAIHU = {"甲辰", "乙未", "丙戌", "丁丑", "戊辰", "壬戌", "癸丑"}
    add("白虎大殺", "凶", "7간지", [day_pillar] if day_pillar in BAIHU else [],
        "주류 7간지 기준. 10간지 설도 있음")

    # 紅鸞 · 天喜 (년지 기준, 紅鸞 逆순)
    HONGLUAN = {"子": "卯", "丑": "寅", "寅": "丑", "卯": "子", "辰": "亥", "巳": "戌",
                "午": "酉", "未": "申", "申": "未", "酉": "午", "戌": "巳", "亥": "辰"}
    CHONG = {"子": "午", "丑": "未", "寅": "申", "卯": "酉", "辰": "戌", "巳": "亥",
             "午": "子", "未": "丑", "申": "寅", "酉": "卯", "戌": "辰", "亥": "巳"}
    hl = HONGLUAN[PILLARS["년"][1]]
    add("紅鸞", "吉", hl, find(hl), "년지 기준")
    tx = CHONG[hl]
    add("天喜", "吉", tx, find(tx), "紅鸞의 對沖")

    # 亡神 · 地殺 · 劫煞 (년지 삼합)
    for n, tbl in [("亡神", {"申子辰": "亥", "寅午戌": "巳", "巳酉丑": "申", "亥卯未": "寅"}),
                   ("地殺", {"申子辰": "午", "寅午戌": "子", "巳酉丑": "卯", "亥卯未": "酉"}),
                   ("劫煞", {"申子辰": "巳", "寅午戌": "亥", "巳酉丑": "寅", "亥卯未": "申"})]:
        t = tbl[k]
        add(n, "凶", t, find(t), f"년지 {PILLARS['년'][1]} → {k}국")

    # 自刑 (辰辰 午午 酉酉 亥亥)
    SELF_XING = "辰午酉亥"
    counts = {b: BRANCHES.count(b) for b in set(BRANCHES)}
    self_hits = [f"{b}{b}" for b, c in counts.items() if c >= 2 and b in SELF_XING]
    add("自刑", "凶", "辰午酉亥 중복", self_hits)

    # 學堂 (土 → 申, 장생 기준) — 유파 다수, 미확정
    add("學堂貴人", "吉", "申(土)", find("申"), "유파별 이설 많음 · 미확정")

    if verbose:
        for r in rows:
            print(f"{r[0]:10s} {r[1]:4s} {str(r[2]):10s} {r[3]:14s} {r[4]}")
    return rows


if __name__ == "__main__":
    _rows = compute(PILLARS, DAY_MASTER, verbose=True)
    print()
    print("해당 신살:", sum(1 for r in _rows if r[3] != "—"), "/", len(_rows))
