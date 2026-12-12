"""서비스 진입점 — 함수 2개.

    from api import analyze, interpret

    rep = analyze(datetime.datetime(2001, 1, 5, 11, 5), male=True)
    out = interpret(rep, provider="deepseek", api_key=os.environ["DS_KEY"])

`analyze` 는 GPU/네트워크가 필요 없다(순수 계산 + 코퍼스 검색).
`interpret` 만 모델을 호출한다.
"""
import datetime as dt
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import interp as I      # noqa: E402
import report as R      # noqa: E402


def analyze(birth: dt.datetime, male: bool = True, lon: float = 127.0) -> dict:
    """생시 → 보고서 dict. 모델 호출 없음.

    반환 구조:
      input   {birth, male, longitude}
      facts   {pillars, day_master, elements, roles, sanhe, daewun}
      shensha [{name, kind, positions, note}]
      evidence[{topic, candidates:[{source, section, quote}]}]
      open_questions, grades
    """
    return R.build(birth, male, lon)


def interpret(rep: dict, provider: str = "deepseek", model: str = "",
              api_key: str = "", max_tokens: int = 0, limit: int = 24) -> dict:
    """보고서 → 해석 dict. 근거 인용을 강제하고 검증 결과를 함께 돌려준다.

    반환: {output:{sections:[{topic, points:[{claim, evidence}]}], gap:[]},
           issues:[...], evidence_used:int, provider, model}
    """
    cfg = I.PROVIDERS.get(provider, {})
    base = cfg.get("base", "")
    model = model or cfg.get("model", "")
    if not base or not model:
        raise ValueError("provider 또는 base/model 지정 필요")
    mt = max_tokens or (6000 if provider == "deepseek" else 1200)
    res = I.generate(rep, base, model, api_key, mt, limit)
    res.update({"provider": provider, "model": model})
    return res


def _cli():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", required=True)
    ap.add_argument("--time", default="12:00")
    ap.add_argument("--male", type=int, default=1)
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    y, m, d = map(int, a.date.split("-"))
    hh, mi = map(int, a.time.split(":"))
    rep = analyze(dt.datetime(y, m, d, hh, mi), bool(a.male))
    import json
    s = json.dumps(rep, ensure_ascii=False, indent=1)
    if a.out:
        open(a.out, "w", encoding="utf-8").write(s)
        print("저장:", a.out)
    else:
        print(s[:600])


if __name__ == "__main__":
    _cli()
