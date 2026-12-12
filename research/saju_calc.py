"""생년월일시 → 사주팔자 · 대운.

절기는 태양 황경(Meeus, Astronomical Algorithms ch.25)으로 계산한다.
정확도: 분 단위. 절입 경계 ±수 분 이내 출생은 만세력 대조 필요.

의존성 없음(표준 라이브러리만).
"""
import argparse
import datetime as dt
import math
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

STEMS = "甲乙丙丁戊己庚辛壬癸"
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"

# 월을 여는 節 12개: (이름, 태양황경, 月支)
JIE = [("立春", 315, "寅"), ("驚蟄", 345, "卯"), ("淸明", 15, "辰"),
       ("立夏", 45, "巳"), ("芒種", 75, "午"), ("小暑", 105, "未"),
       ("立秋", 135, "申"), ("白露", 165, "酉"), ("寒露", 195, "戌"),
       ("立冬", 225, "亥"), ("大雪", 255, "子"), ("小寒", 285, "丑")]


def jd_from_dt(t: dt.datetime) -> float:
    """UTC datetime → Julian Day."""
    y, m = t.year, t.month
    d = t.day + (t.hour + t.minute / 60 + t.second / 3600) / 24
    if m <= 2:
        y -= 1
        m += 12
    a = y // 100
    b = 2 - a + a // 4
    return math.floor(365.25 * (y + 4716)) + math.floor(30.6001 * (m + 1)) + d + b - 1524.5


def dt_from_jd(jd: float) -> dt.datetime:
    z = math.floor(jd + 0.5)
    f = jd + 0.5 - z
    if z < 2299161:
        a = z
    else:
        alpha = math.floor((z - 1867216.25) / 36524.25)
        a = z + 1 + alpha - alpha // 4
    b = a + 1524
    c = math.floor((b - 122.1) / 365.25)
    dd = math.floor(365.25 * c)
    e = math.floor((b - dd) / 30.6001)
    day = b - dd - math.floor(30.6001 * e) + f
    month = e - 1 if e < 14 else e - 13
    year = c - 4716 if month > 2 else c - 4715
    d_int = int(math.floor(day))
    frac = (day - d_int) * 24
    h = int(frac)
    mi = int((frac - h) * 60)
    s = int(round(((frac - h) * 60 - mi) * 60))
    base = dt.datetime(year, month, d_int, 0, 0, 0)
    return base + dt.timedelta(hours=h, minutes=mi, seconds=s)


def sun_longitude(jd: float) -> float:
    """태양 겉보기 황경(도). Meeus 저정밀."""
    T = (jd - 2451545.0) / 36525.0
    L0 = 280.46646 + 36000.76983 * T + 0.0003032 * T * T
    M = 357.52911 + 35999.05029 * T - 0.0001537 * T * T
    Mr = math.radians(M % 360)
    C = ((1.914602 - 0.004817 * T - 0.000014 * T * T) * math.sin(Mr)
         + (0.019993 - 0.000101 * T) * math.sin(2 * Mr)
         + 0.000289 * math.sin(3 * Mr))
    true_long = L0 + C
    omega = 125.04 - 1934.136 * T
    return (true_long - 0.00569 - 0.00478 * math.sin(math.radians(omega))) % 360


def solar_term(year: int, target_deg: float, tz_hours: float = 9) -> dt.datetime:
    """해당 연도에서 태양황경이 target_deg가 되는 시각(현지시각)."""
    # 대략적 시작점: 황경 0도(춘분) ≈ 3월 20일
    guess = dt.datetime(year, 1, 1) + dt.timedelta(days=(target_deg - 280) * 365.2422 / 360)
    jd = jd_from_dt(guess)
    for _ in range(60):
        lon = sun_longitude(jd)
        diff = (target_deg - lon + 180) % 360 - 180
        if abs(diff) < 1e-7:
            break
        jd += diff / 0.98564736          # 태양 일일 이동량
    return dt_from_jd(jd) + dt.timedelta(hours=tz_hours)


def equation_of_time(jd: float) -> float:
    """균시차(분). Meeus ch.28 간이식."""
    g = math.radians((357.529 + 0.98560028 * (jd - 2451545.0)) % 360)
    return 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g)
                     - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g))


def true_solar(birth: dt.datetime, lon: float = 127.0, tz_hours: float = 9) -> dt.datetime:
    """표준시 → 진태양시. 경도보정 + 균시차."""
    jd = jd_from_dt(birth - dt.timedelta(hours=tz_hours))
    minutes = equation_of_time(jd) + (lon - tz_hours * 15.0) * 4.0
    return birth + dt.timedelta(minutes=minutes)


def ganzhi_index(n: int):
    return STEMS[n % 10], BRANCHES[n % 12]


def four_pillars(birth: dt.datetime, tz_hours: float = 9,
                 lon: float = 127.0, solar_time: bool = True) -> dict:
    """birth는 현지 표준시. 절기로 년·월, 진태양시로 시주를 정한다."""
    solar = true_solar(birth, lon, tz_hours) if solar_time else birth
    y = birth.year
    # 입춘 이전이면 년주는 전년
    ipchun = solar_term(y, 315, tz_hours)
    year_for_pillar = y if birth >= ipchun else y - 1
    # 년주: 서기 4년 갑자
    y_idx = (year_for_pillar - 4) % 60

    # 월지: birth가 지난 節들 중 가장 최근 것
    month_branch = None
    for i in range(-1, 2):
        for name, deg, br in JIE:
            t = solar_term(y + i, deg, tz_hours)
            if t <= birth:
                if month_branch is None or t > month_branch[0]:
                    month_branch = (t, br)
    br = month_branch[1]
    # 월간: 년간에 따라 寅월 천간 결정 (甲己丙, 乙庚戊, 丙辛庚, 丁壬壬, 戊癸甲)
    y_stem = STEMS[y_idx % 10]
    start = {"甲": "丙", "己": "丙", "乙": "戊", "庚": "戊", "丙": "庚",
             "辛": "庚", "丁": "壬", "壬": "壬", "戊": "甲", "癸": "甲"}[y_stem]
    steps = (BRANCHES.index(br) - 2) % 12      # 寅월 = 0
    m_stem = STEMS[(STEMS.index(start) + steps) % 10]

    # 일주: JDN 기반
    jdn = int(jd_from_dt(birth) + 0.5)
    d_idx = (jdn + 49) % 60
    d_stem, d_branch = STEMS[d_idx % 10], BRANCHES[d_idx % 12]

    # 시주: 일간 기준 시두법 (子시 시작 천간)
    hour_branch_i = ((solar.hour + 1) // 2) % 12
    h_start = {"甲": "甲", "己": "甲", "乙": "丙", "庚": "丙", "丙": "戊",
               "辛": "戊", "丁": "庚", "壬": "庚", "戊": "壬", "癸": "壬"}[d_stem]
    h_stem = STEMS[(STEMS.index(h_start) + hour_branch_i) % 10]
    h_branch = BRANCHES[hour_branch_i]

    return {"년": (STEMS[y_idx % 10], BRANCHES[y_idx % 12]),
            "월": (m_stem, br),
            "일": (d_stem, d_branch),
            "시": (h_stem, h_branch)}


def daewun(birth: dt.datetime, pillars: dict, male: bool, tz_hours: float = 9) -> dict:
    y_stem = pillars["년"][0]
    yang_year = STEMS.index(y_stem) % 2 == 0
    forward = (yang_year and male) or (not yang_year and not male)
    # 다음/이전 節까지의 일수
    target = None
    for i in (-1, 0, 1):
        for name, deg, br in JIE:
            t = solar_term(birth.year + i, deg, tz_hours)
            if (forward and t > birth) or (not forward and t < birth):
                if target is None or (forward and t < target) or (not forward and t > target):
                    target = t
    days = abs((target - birth).total_seconds()) / 86400
    age_months = days * 4            # 3일 = 1년 → 1일 = 4개월
    # 대운 간지
    m_stem_i = STEMS.index(pillars["월"][0])
    m_br_i = BRANCHES.index(pillars["월"][1])
    seq = []
    for k in range(1, 10):
        s = (m_stem_i + k) % 10 if forward else (m_stem_i - k) % 10
        b = (m_br_i + k) % 12 if forward else (m_br_i - k) % 12
        seq.append(f"{STEMS[s]}{BRANCHES[b]}")
    return {"forward": forward, "start_months": round(age_months, 2),
            "start_years": round(age_months / 12, 2), "list": seq}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", required=True, help="YYYY-MM-DD")
    ap.add_argument("--time", default="12:00")
    ap.add_argument("--male", type=int, default=1)
    ap.add_argument("--lon", type=float, default=127.0)
    ap.add_argument("--no-solar", action="store_true")
    a = ap.parse_args()
    y, m, d = map(int, a.date.split("-"))
    hh, mm = map(int, a.time.split(":"))
    birth = dt.datetime(y, m, d, hh, mm)
    p = four_pillars(birth, lon=a.lon, solar_time=not a.no_solar)
    print("생시:", birth)
    print("사주:", " ".join(f"{p[k][0]}{p[k][1]}" for k in ("년", "월", "일", "시")))
    dw = daewun(birth, p, bool(a.male))
    print("대운:", "순행" if dw["forward"] else "역행",
          f"| 대운수 {dw['start_months']:.2f}개월 ({dw['start_years']:.2f}세)")
    print("     ", " ".join(dw["list"][:6]))


if __name__ == "__main__":
    main()
