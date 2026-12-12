# 다른 서비스에 붙이기

별도 웹 UI는 없다. **함수 두 개**를 가져다 쓰는 형태다.

```python
import datetime as dt
from api import analyze, interpret

rep = analyze(dt.datetime(2001, 1, 5, 11, 5), male=True)      # GPU·네트워크 불필요
out = interpret(rep, provider="deepseek", api_key=KEY)        # 모델 호출
```

## 1. `analyze(birth, male, lon=127.0) -> dict`

생시를 넣으면 사주 사실과 근거 후보를 만든다. **모델을 부르지 않는다.** 순수 계산 + 코퍼스 검색이라 빠르고 무료다.

```json
{
  "input":   {"birth": "2001-01-05 11:05:00", "male": true, "longitude": 127.0},
  "facts":   {"pillars": {"년":"庚辰","월":"戊子","일":"戊辰","시":"丁巳"},
              "day_master": "戊土",
              "elements": {"木":0,"火":2,"土":4,"金":1,"水":1},
              "roles": {"食傷":2,"印":2,"財":3,"官殺":2,"比劫":5},
              "sanhe": "水(半合)",
              "daewun": {"direction":"순행","start_months":0.79,"list":[...]}},
  "shensha": [{"name":"太極貴人","kind":"吉","positions":"년지·일지","note":"학문·귀인"}],
  "evidence":[{"topic":"B2_子月","candidates":[
      {"source":"穷通宝鉴.txt","section":"三冬戊土",
       "quote":"十一二月严寒冰冻，丙火为专，甲木为佐。"}]}],
  "open_questions":[...],
  "grades": {"A":"원전 원문 직접 서술","B":"유추","C":"유파 의존"}
}
```

## 2. `interpret(rep, provider, model="", api_key="", max_tokens=0, limit=24) -> dict`

근거를 `[E1..En]`으로 번호 매겨 모델에 넣고, **근거 밖 주장을 금지**한다.

```json
{"output": {"sections":[{"topic":"재물","points":[
     {"claim":"...", "evidence":["E1","E3"]}]}],
   "gap":["근거가 부족해 판단할 수 없는 항목"]},
 "issues": [],
 "evidence_used": 12,
 "provider": "deepseek", "model": "deepseek-flash"}
```

- `issues`가 비어 있으면 모든 주장이 실재 근거를 인용한 것이다
- `gap`은 모델이 **"근거가 없다"고 스스로 신고한** 항목이다. 지어내지 않았다는 뜻

## 백엔드 교체

| provider | 기본 base / model |
|---|---|
| `deepseek` | `https://api.deepseek.com/v1` · `deepseek-flash` |
| `ollama` | `http://localhost:11434/v1` · `qwen3.5:9b` |
| 그 외 | `base`/`model` 직접 지정 |

로컬 9B처럼 작은 모델은 `limit=12`, `max_tokens=1200` 권장.

## 붙일 때 주의

1. **해석을 사실처럼 노출하지 마라.** `facts`만 사실이고 `output`은 유파 해석이다. UI에서 구분해 보여줄 것
2. **`issues`가 비어 있지 않으면 그 응답을 버려라.** 근거 없는 주장이 섞였다는 뜻이다
3. 사주 기능에는 **동의·면책**이 필요하다. 미신으로 읽히면 서비스 신뢰도에 손해다
4. `analyze`는 개인정보(생년월일시)를 다룬다. 저장·로깅 정책을 먼저 정할 것

## 성능

| 단계 | 시간 | 비용 |
|---|---|---|
| analyze | ~30ms | 0 |
| interpret (flash) | 3~10초 | ~$0.001 |
