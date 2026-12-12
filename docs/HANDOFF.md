# 사주 파이프라인 — 인수 문서

다정AI에 사주 기능을 붙일 때 필요한 것만 적었다.
저장소: `github.com/jockey2734/saju-pipeline` (public) · 2026-12-12 기준

---

## 1. 무엇인가

명리 고전 원문을 수집해 **골드셋을 만들고**, 로컬/원격 LLM이 원문을 **정확히 인용하는지** 평가하는 파이프라인.
그 위에 원국 계산·신살·보고서·해석 레이어가 얹혀 있다.

**핵심 설계**: 모델이 근거 밖으로 나가지 못하게 막는다. 해석은 하되, 모든 주장이 실재 원문을 인용해야 한다.

---

## 2. 붙이는 방법 — 함수 2개

```python
from api import analyze, interpret

rep = analyze(datetime.datetime(2001, 1, 5, 11, 5), male=True)
out = interpret(rep, provider="deepseek", api_key=KEY)
```

| 함수 | 하는 일 | 시간 | GPU/네트워크 |
|---|---|---|---|
| `analyze` | 생시 → 원국·대운·신살·근거 후보 | ~30ms | **불필요** |
| `interpret` | 근거 → 해석 (인용 강제 + 검증) | 3~10초 | 필요 |

---

## 3. ⚠ 선행 조건 — 원문 코퍼스는 저장소에 없다

**`research/raw/`는 git에서 제외돼 있다.** 17개 파일, 약 3MB.

없으면 `analyze()`는 원국·신살은 계산하지만 **근거 후보가 전부 빈 배열**이 된다. 그러면 해석이 "근거 부족"만 낸다.

**둘 중 하나:**

```bash
# 0) clone (public)
git clone https://github.com/jockey2734/saju-pipeline

# A) 원본 저장소에서 복사 (가장 간단)
cp -r <사주 저장소>/research/raw ./research/raw

# B) 직접 수집 (위키문헌, 네트워크 필요, 429 백오프 있음)
python research/fetch_v3.py
```

수집본은 위키문헌의 **퍼블릭 도메인** 판본이다(명·청). 라이선스 문제 없음. 단 **판본을 명시**할 것.

---

## 4. 응답 구조

```json
{
  "facts": {
    "pillars": {"년":"庚辰","월":"戊子","일":"戊辰","시":"丁巳"},
    "day_master": "戊土",
    "elements": {"木":0,"火":2,"土":4,"金":1,"水":1},
    "roles": {"食傷":2,"印":2,"財":3,"官殺":2,"比劫":5},
    "daewun": {"direction":"순행","start_months":0.79,"list":[...]}
  },
  "shensha": [{"name":"紅艷","kind":"凶","positions":"년지·일지","note":"..."}],
  "evidence": [{"topic":"B2_子月","candidates":[
      {"source":"穷通宝鉴.txt","section":"三冬戊土",
       "quote":"十一二月严寒冰冻，丙火为专，甲木为佐。"}]}],
  "open_questions": [...]
}
```

해석 결과:

```json
{"output": {"sections":[{"topic":"...","points":[{"claim":"...","evidence":["E1"]}]}],
            "gap":["근거가 부족한 항목"]},
 "issues": [], "evidence_used": 12}
```

---

## 5. 반드시 지킬 것 3개

**① `facts`는 사실, `output`은 해석이다.**
`facts`는 계산 결과고, `output`은 특정 유파의 해석이다. UI에서 **구분해서** 보여줘라. 섞으면 서비스가 거짓말을 하게 된다.

**② `issues`가 비어 있지 않으면 그 응답을 버려라.**
근거 없는 주장이나 존재하지 않는 인용이 섞였다는 뜻이다. 통과시키면 안 된다.

**③ 사주 기능에는 동의·면책이 필요하다.**
미신으로 읽히면 서비스 신뢰도에 손해다. "오락·자기이해 목적" 명시 + 결과를 단정하지 않는 문구.

---

## 6. 개인정보

`analyze()`는 **생년월일시**를 받는다. 개인정보다.

- 저장할지 먼저 결정할 것
- 로그에 남길 거면 마스킹
- `interpret()`는 근거 텍스트만 외부 API로 보낸다. **생년월일 자체는 프롬프트에 안 들어간다** (`facts` 요약만 들어감)

---

## 7. 모델 선택

| 용도 | 권장 |
|---|---|
| 정확도 (해석) | DeepSeek flash — 113문항 기준 precision 0.923 / recall 0.969, 환각 0 |
| 무료·로컬 | Ollama `qwen3.5:9b` — `limit=12`, `max_tokens=1200` |
| 로컬 27B | Qwen3.8-27B IQ4_XS, 16GB VRAM, pp 1260 / tg 30~40 t/s |

작은 모델은 **근거 개수를 줄여라**(`limit`). 길게 주면 근거를 놓친다.

---

## 8. 붙이지 말아야 할 것

- **해석을 사실처럼 노출** — `facts`와 섞지 마라
- **`gap`을 무시** — "근거 없다"는 신고를 숨기면 신뢰를 잃는다
- **검증 없는 자동 발행** — `issues` 확인 없이 사용자에게 보내지 마라

---

## 9. 참고 문서

| 문서 | 내용 |
|---|---|
| `docs/INTEGRATION.md` | 함수 시그니처·JSON 상세 |
| `docs/CORPUS.md` | 원전 목록, 미확보 문헌, 판본 대조 결과 |
| `docs/EXPERIMENTS.md` | 모델 비교 실험 이력과 수치 |
| `docs/PITFALLS.md` | 이미 밟은 함정 10개 (같은 실수 방지) |
| `tests/test_saju_calc.py` | 계산 엔진 회귀 테스트 (GPU 불필요) |

## 10. 품질 현황

| 항목 | 값 |
|---|---|
| 원전 | 17종 / 약 3MB (4대 원전 + 任鐵樵 주석 + 교차 판본) |
| 골드셋 | **113문항 / 155 quote**, 중복 0, 원문 불일치 0 |
| 평가 | precision 0.923 · recall 0.969 (macro) / 0.868 · 0.963 (micro), **환각 0** |
| 계산 검증 | 만세력 일치, 절기 오차 1분 이내, 1949-10-01=甲子日 교차 확인 |

---

## 11. 실행 환경

| 항목 | 값 |
|---|---|
| 개발·검증 환경 | **Python 3.10.8** (Windows) |
| UNHA 서버 | **Python 3.14.4** — 미검증 |
| 외부 의존성 | **없음** (표준 라이브러리만) |

stdlib만 쓰므로 3.14에서도 돌 것으로 보지만, **검증된 건 3.10이다.**
서버에 붙이기 전에 아래로 먼저 확인할 것:

```bash
git clone https://github.com/jockey2734/saju-pipeline && cd saju-pipeline
python3 tests/test_saju_calc.py     # 계산 엔진 9개 항목
```

이 테스트는 GPU·네트워크가 필요 없다. 전부 통과하면 계산 부분은 안전하다.
`interpret()`는 HTTP만 쓰므로 파이썬 버전 영향이 거의 없다.
