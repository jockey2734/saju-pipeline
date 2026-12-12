"""원국 입력 → B축 타깃 생성.

build_goldset.py가 특정 원국에 고정돼 있던 문제를 없앤다.
임의의 사주팔자를 넣으면 그 원국에 맞는 B축 주제/핵심어를 계산한다.
"""
import argparse
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

STEM_ELEM = {"甲": "木", "乙": "木", "丙": "火", "丁": "火", "戊": "土",
             "己": "土", "庚": "金", "辛": "金", "壬": "水", "癸": "水"}
STEM_YANG = {"甲": True, "丙": True, "戊": True, "庚": True, "壬": True,
             "乙": False, "丁": False, "己": False, "辛": False, "癸": False}
HIDDEN = {"子": "癸", "丑": "己癸辛", "寅": "甲丙戊", "卯": "乙", "辰": "戊乙癸",
          "巳": "丙戊庚", "午": "丁己", "未": "己丁乙", "申": "庚壬戊",
          "酉": "辛", "戌": "戊辛丁", "亥": "壬甲"}

MONTH_NAMES = {
    "寅": ["正月", "寅月", "孟春"], "卯": ["二月", "卯月", "仲春"],
    "辰": ["三月", "辰月", "季春"], "巳": ["四月", "巳月", "孟夏"],
    "午": ["五月", "午月", "仲夏"], "未": ["六月", "未月", "季夏"],
    "申": ["七月", "申月", "孟秋"], "酉": ["八月", "酉月", "仲秋"],
    "戌": ["九月", "戌月", "季秋"], "亥": ["十月", "亥月", "孟冬"],
    "子": ["十一月", "子月", "仲冬"], "丑": ["十二月", "丑月", "季冬"],
}
SANHE = {"申子辰": "水", "寅午戌": "火", "亥卯未": "木", "巳酉丑": "金"}
# 半合(생·묘 조합) — 三合이 안 차도 재성/관성 방향을 만든다
BANHE = {"子辰": "水", "申子": "水", "寅午": "火", "午戌": "火",
         "卯未": "木", "亥卯": "木", "酉丑": "金", "巳酉": "金"}
# 滴天髓 각 일간 도입구
STEM_ANCHOR = {"甲": "甲木參天", "乙": "乙木雖柔", "丙": "丙火猛烈", "丁": "丁火柔中",
               "戊": "戊土固重", "己": "己土卑濕", "庚": "庚金帶煞", "辛": "辛金軟弱",
               "壬": "壬水通河", "癸": "癸水至弱"}

GEN = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}
CTRL = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}


def relation(dm_elem, other):
    """일간 대비 타 오행의 십신 계열."""
    if other == dm_elem:
        return "比劫"
    if GEN[other] == dm_elem:
        return "印"
    if GEN[dm_elem] == other:
        return "食傷"
    if CTRL[dm_elem] == other:
        return "財"
    return "官殺"


def load(pillars=None, path=None):
    if pillars:
        return pillars
    if path and os.path.exists(path):
        d = json.load(open(path, encoding="utf-8"))["pillars"]
        return {k: (d[v]["stem"], d[v]["branch"])
                for k, v in (("년", "year"), ("월", "month"), ("일", "day"), ("시", "hour"))}
    raise SystemExit("원국이 필요합니다: --chart <json> 또는 --year/--month/--day/--hour")


def analyse(p):
    dm = p["일"][0]
    dm_elem = STEM_ELEM[dm]
    branches = [p[k][1] for k in ("년", "월", "일", "시")]

    # 오행 분포: 천간 4 + 지지 정기(첫 글자)
    counts = {e: 0 for e in "木火土金水"}
    for k in ("년", "월", "일", "시"):
        counts[STEM_ELEM[p[k][0]]] += 1
        counts[STEM_ELEM[HIDDEN[p[k][1]][0]]] += 1

    # 십신 계열 분포
    roles = []
    for k in ("년", "월", "일", "시"):
        roles.append(relation(dm_elem, STEM_ELEM[p[k][0]]))
        for h in HIDDEN[p[k][1]]:
            roles.append(relation(dm_elem, STEM_ELEM[h]))
    role_count = {r: roles.count(r) for r in set(roles)}

    triple = next((v for k, v in SANHE.items() if set(k) <= set(branches)), None)
    if not triple:
        bs = "".join(branches)
        for pair, elem in BANHE.items():
            if pair[0] in bs and pair[1] in bs:
                triple = elem + "(半合)"
                break
    return {"dm": dm, "dm_elem": dm_elem, "counts": counts,
            "roles": role_count, "sanhe": triple, "branches": branches}


def b_targets(p):
    """B축 타깃 목록 생성."""
    a = analyse(p)
    dm, dm_elem = a["dm"], a["dm_elem"]
    out = []

    out.append({"key": f"B1_{dm}{dm_elem}", "doc": "滴天髓", "anchor": STEM_ANCHOR[dm], "n": 1,
                "strict": [f"{dm}{dm_elem}"]})

    mb = p["월"][1]
    # 窮通寶鑑은 「三春戊土」처럼 계절+일간 섹션으로 되어 있다
    season = {"寅": "春", "卯": "春", "辰": "春", "巳": "夏", "午": "夏", "未": "夏",
              "申": "秋", "酉": "秋", "戌": "秋", "亥": "冬", "子": "冬", "丑": "冬"}[mb]
    names = MONTH_NAMES[mb][:2]
    out.append({"key": f"B2_{mb}月", "doc": "穷通宝鉴",
                "section": f"三{season}{dm}{dm_elem}", "kw": [],
                "n": 1, "strict": names + ["冬", "寒", "冰", "夏", "熱", "秋", "春"]})

    out.append({"key": f"B3_{p['일'][0]}{p['일'][1]}日", "doc": "三命通會", "anchor": f"{p['일'][0]}{p['일'][1]}日",
                "n": 1, "strict": [f"{p['일'][0]}{p['일'][1]}"]})

    out.append({"key": f"B4_{p['시'][0]}{p['시'][1]}時", "doc": "三命通會", "anchor": f"{p['시'][0]}{p['시'][1]}时",
                "n": 1, "strict": [f"{p['시'][0]}{p['시'][1]}"]})

    # 비어 있는 오행 / 과다 오행
    missing = [e for e, c in a["counts"].items() if c == 0]
    over = max(a["counts"], key=a["counts"].get)
    if missing:
        out.append({"key": f"B5_{over}旺無{missing[0]}", "doc": "穷通宝鉴",
                    "anchor": f"{over}旺", "n": 1, "strict": [over + "多", "無" + missing[0], over]})

    if a["roles"].get("比劫", 0) >= 3:
        out.append({"key": "B6_비겁탈재", "doc": "淵海子平", "section": "论劫财",
                    "kw": ["财", "財"], "n": 2, "strict": ["財", "财"]})

    if a["sanhe"]:
        label = "半合" if "半合" in a["sanhe"] else "三合"
        elem = a["sanhe"].replace("(半合)", "")
        triple = next(k for k, v in SANHE.items() if v == elem)
        out.append({"key": f"B7_{label}{elem}局", "doc": "三命通會",
                    "kw": [f"{elem}局", triple], "n": 1,
                    "strict": [f"{elem}局", triple]})

    if a["roles"].get("食傷", 0) >= 1 and a["roles"].get("財", 0) >= 1:
        out.append({"key": "B8_食神生財", "doc": "淵海子平", "section": "论食神",
                    "kw": ["财", "食神"], "n": 2, "strict": ["食神", "財"]})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chart")
    ap.add_argument("--year"); ap.add_argument("--month")
    ap.add_argument("--day"); ap.add_argument("--hour")
    ap.add_argument("--birth", help='"YYYY-MM-DD HH:MM"')
    ap.add_argument("--male", type=int, default=1)
    args = ap.parse_args()

    if args.birth:
        import datetime as _dt
        import saju_calc
        d, t = args.birth.split()
        y, mo, dd = map(int, d.split("-"))
        hh, mi = map(int, t.split(":"))
        born = _dt.datetime(y, mo, dd, hh, mi)
        p = saju_calc.four_pillars(born)
        dw = saju_calc.daewun(born, p, bool(args.male))
        print("생시:", born)
        print("사주:", " ".join(f"{p[k][0]}{p[k][1]}" for k in ("년", "월", "일", "시")))
        print("대운:", "순행" if dw["forward"] else "역행",
              f'{dw["start_months"]:.2f}개월', " ".join(dw["list"][:6]))
        print()
    if args.birth:
        pass
    elif all((args.year, args.month, args.day, args.hour)):
        p = {k: (v[0], v[1]) for k, v in
             (("년", args.year), ("월", args.month), ("일", args.day), ("시", args.hour))}
    else:
        if not args.birth:
            p = load(path=args.chart)
    a = analyse(p)
    print("원국:", " ".join(f"{p[k][0]}{p[k][1]}" for k in ("년", "월", "일", "시")))
    print("일간:", a["dm"], a["dm_elem"], "| 오행:", a["counts"], "| 삼합:", a["sanhe"])
    print("십신:", a["roles"])
    print("\nB축 타깃:")
    for t in b_targets(p):
        print(" ", t["key"], "|", t.get("section") or t.get("anchor") or t.get("kw"))


if __name__ == "__main__":
    main()
