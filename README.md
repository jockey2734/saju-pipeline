# saju-research

명리 고전 원문을 수집하고, 로컬 LLM이 **원문을 정확히 인용·추출**하는지 측정하는 도구 모음.

해석 자체가 아니라 **추출 정확성**을 잰다. 환각 인용이 섞이면 사주 분석 전체가 무너지기 때문.

## 파이프라인

```
fetch  →  raw/       위키문헌에서 원전 수집
chunks →  chunks/    주제 키워드로 후보 문단 추출
goldset → eval/      문항 생성 (quote는 원문에서 직접)
verify →             quote 무결성 검증 (부분문자열 대조)
run_eval →           모델별 추출 결과 채점
```

## 스크립트

| 파일 | 역할 |
|---|---|
| `research/fetch_v3.py` | 위키문헌 API 수집 (429 백오프 포함) |
| `research/build_chunks.py` | 주제별 후보 문단 추출 |
| `research/shortlist.py` | 후보 검토용 숏리스트 |
| `research/build_goldset.py` | 골드셋 생성 (섹션 지정 → 문장 추출) |
| `research/verify_quotes.py` | quote가 원문에 존재하는지 검증 |
| `research/eval/goldset_spec.md` | 설계 문서 — 두 축, 채점 기준 |
| `research/prompts/A_extract.md` | 추출 프롬프트 |

## 수집 원전

위키문헌(`zh.wikisource.org`)에서 **중국어 원문을 직접 수집**. 명·청 판본으로 **퍼블릭 도메인**.

| 문헌 | 저자/시대 | 비고 |
|---|---|---|
| 三命通會 | 萬民英 (명) | 卷1~9 |
| 淵海子平 | 남송 계열 | 십신·격국·육친 |
| 窮通寶鑑 | 청 | 조후 용신 |
| 滴天髓 | 명·청 | 억부·통변 |

`research/raw/`는 git에서 제외한다. `fetch_v3.py`로 재수집 가능.

### 판본 대조

**중국어 원전을 그대로 읽고, 조견표는 중국 자료와 교차 검증한다.**
번역본을 거치지 않으므로 용어 왜곡이 없다.

이 과정에서 실제 판본 오류를 하나 잡았다. 수집한 三命通會 卷三의 紅艷煞
조견표가 「戊子」로 되어 있었으나, 널리 유통되는 歌訣은 「**戊己怕辰壬怕子**」로
戊는 **辰**이다. 같은 행의 「壬巳」도 표준 「壬子」와 달랐다.

→ 문자열 대조만으로는 잡히지 않는 오류다(`verify_quotes`는 "우리 판본에 있음"만
확인한다). 그래서 神煞처럼 **고정 규칙이 있는 항목은 2차 출처와 교차 확인**하도록
분리했고, 이 한계를 `docs/PITFALLS.md`에 기록했다.

수집·검증 절차와 미확보 문헌은 `docs/CORPUS.md` 참조.

## 골드셋

`research/eval/goldset.json`

- **52문항 / 82 quote**
- A축(주제 균등) 40문항 — 일간본성·조후·억부·격국·용신·식상·재성·관성·인성·육친·형충합·통변·일주시주·대운·비겁·오행장부
- B축(특정 원국 직결) 12문항 — 일간·월지·일주·시주·오행 조합별. 샘플 원국 기준이며 `build_goldset.py`의 `TARGETS`로 교체 가능

각 문항은 `chunk`(원문), `expected`(기대 quote), `must_not`(원문에 없는 개념)을 가진다.

## 채점

| 항목 | 합격선 |
|---|---|
| 인용 정확도 | ≥ 95% |
| 누락률 | ≤ 10% |
| **환각률** | **0** |
| 스키마 준수 | 100% |
| 유파 오염 | 0 |

## 실행

```bash
# 1. 원전 수집 (research/raw/)
python research/fetch_v3.py

# 2. 후보 → 골드셋
python research/build_chunks.py
python research/build_goldset.py

# 3. quote 무결성 검증
python research/verify_quotes.py
```

Python 3.10.8, 표준 라이브러리만 사용.
