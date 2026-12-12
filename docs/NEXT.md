# 다음 할 일

## 진행 상태

| # | 항목 | 상태 | 산출물 |
|---|---|---|---|
| 1 | 원전 수집 | ✅ | `research/fetch_v3.py` (429 백오프) |
| 2 | 주제별 후보 추출 | ✅ | `research/build_chunks.py` |
| 3 | 골드셋 생성 | ✅ | `research/build_goldset.py` |
| 4 | 긴 청크 골드셋 | ✅ | `research/build_goldset_long.py` |
| 5 | 인용 무결성 검증 | ✅ | `research/verify_quotes.py` |
| 6 | 모델 평가 | ✅ | `research/run_eval.py` |
| 7 | 결과 비교표 | ✅ | `research/compare.py` |
| 8 | 근거 수집 | ✅ | `research/run_query.py` |
| 9 | 신살 계산 | ✅ | `research/shensha.py` |

## 남은 것

### A. ~~다중 원국 지원~~ — ✅ 완료

`research/chart.py` + `research/saju_calc.py`. 생시에서 원국·대운을 계산하고,
그 원국으로 B축 타깃을 만든다. `build_goldset.py --chart <json>`.

**검증**: `python research/saju_calc.py --date 2001-01-05 --time 11:05`
→ 庚辰 戊子 戊辰 丁巳 / 순행 0.79개월 (만세력 일치)

### A-0. (구) 다중 원국 지원

`build_goldset.py`의 `TARGETS`가 특정 원국 기준으로 고정돼 있다.
원국을 인자로 받아 B축을 동적 생성하도록 바꾼다.

**검증**: 서로 다른 원국 2개로 각각 실행해 골드셋이 달라지는지 확인.

### B. 신살 계산기 입력 분리

`shensha.py`가 `../data/saju.json`을 읽는다. 없으면 예시값을 쓴다.
→ CLI 인자(`--year 庚辰 --month 戊子 ...`)로 받도록 바꾸면 서비스에 바로 쓸 수 있다.

**검증**: `python research/shensha.py --year 庚辰 --month 戊子 --day 戊辰 --hour 丁巳`

### C. 라이선스

- 코드: MIT 또는 Apache-2.0 선택
- 원전 텍스트: 퍼블릭 도메인 (명·청 판본). 출처 표기
- `research/raw/`는 저장소에 없다 → 사용자가 직접 수집

### D. 재현성

`fetch_v3.py`는 위키문헌 API에 의존한다. 판본이 바뀌면 골드셋도 바뀔 수 있다.
→ 수집 시 sha256 기록 권장.

---

## 원칙 (변경 금지)

1. **원문 인용을 만들어내지 않는다.** 모든 quote는 코퍼스에 실재해야 한다
2. **계산은 코드로.** 모델에게 절기·일진·대운을 계산시키지 않는다
3. **해석 판단은 하지 않는다.** 이 저장소는 수집·추출·검증까지다
4. **판본 오류를 경계한다.** `verify_quotes`의 OK는 "우리 판본에 있음"이지 "정설"이 아니다
