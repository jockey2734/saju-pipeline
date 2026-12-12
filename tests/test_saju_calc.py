"""사주 계산 엔진 회귀 테스트. GPU 불필요.

실행: python tests/test_saju_calc.py
실패하면 exit 1.
"""
import datetime as dt
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "research"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import saju_calc as S  # noqa: E402

FAIL = []


def check(name, got, want, tol=None):
    ok = (abs(got - want) <= tol) if tol is not None else (got == want)
    print(f"{'OK  ' if ok else 'FAIL'} {name}: {got!r}" + ("" if ok else f" ≠ {want!r}"))
    if not ok:
        FAIL.append(name)


# 1. 원국 (만세력 대조 완료)
p = S.four_pillars(dt.datetime(2001, 1, 5, 11, 5))
check("2001-01-05 11:05", "".join(p[k][0] + p[k][1] for k in ("년", "월", "일", "시")),
      "庚辰戊子戊辰丁巳")

# 2. 진태양시 보정이 시주를 바꾼다 (보정 없으면 午時)
p_no = S.four_pillars(dt.datetime(2001, 1, 5, 11, 5), solar_time=False)
check("보정 없음 → 午時", p_no["시"][1], "午")

# 3. 절기 정밀도 (공식값: 소한 2001-01-05 15:49)
st = S.solar_term(2001, 285)
diff_min = abs((st - dt.datetime(2001, 1, 5, 15, 49)).total_seconds()) / 60
check("2001 소한 오차(분)", round(diff_min, 1), 0, tol=5)

# 4. 입춘 경계에서 년주가 바뀐다 (2001 입춘 03:28)
before = S.four_pillars(dt.datetime(2001, 2, 4, 1, 0))
after = S.four_pillars(dt.datetime(2001, 2, 4, 6, 0))
check("입춘 전 년주", before["년"][0] + before["년"][1], "庚辰")
check("입춘 후 년주", after["년"][0] + after["년"][1], "辛巳")

# 5. 대운 방향 (양간 남자 순행 / 양간 여자 역행)
male = S.daewun(dt.datetime(2001, 1, 5, 11, 5), p, True)
female = S.daewun(dt.datetime(2001, 1, 5, 11, 5), p, False)
check("2001 남 순행", male["forward"], True)
check("2001 여 역행", female["forward"], False)
check("대운수(개월)", round(male["start_months"], 2), 0.79, tol=0.05)

# 6. 일주 독립 검증: 1949-10-01 = 甲子日
q = S.four_pillars(dt.datetime(1949, 10, 1, 12, 0))
check("1949-10-01 일주", q["일"][0] + q["일"][1], "甲子")

print()
if FAIL:
    print(f"실패 {len(FAIL)}건: {FAIL}")
    sys.exit(1)
print("전부 통과")
