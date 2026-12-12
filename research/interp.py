"""해석 생성 레이어 — 모델 교체 가능, 인용 강제.

원칙
  1. 모델은 주어진 근거 [E1..En] 밖의 내용을 주장할 수 없다
  2. 모든 주장은 근거 ID를 인용해야 한다
  3. 출력은 검증기를 통과해야 한다 (없는 ID, 원문에 없는 인용 → 탈락 표시)

백엔드는 OpenAI 호환 /v1/chat/completions 하나로 통일한다.
  deepseek  : https://api.deepseek.com/v1 · deepseek-flash
  ollama    : http://localhost:11434/v1 · qwen3.5:9b  (8GB VRAM 양자화)
  openai    : --base-url 로 임의 지정
"""
import argparse
import json
import os
import re
import sys
import urllib.request

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

PROVIDERS = {
    "deepseek": {"base": "https://api.deepseek.com/v1", "model": "deepseek-flash",
                 "key_env": "DS_KEY"},
    "ollama": {"base": "http://localhost:11434/v1", "model": "qwen3.5:9b",
               "key_env": ""},
}

SYSTEM = """你是命理资料的整理助手。你只能依据【证据】里给出的原文条目写作。

规则：
1. 【证据】以外的知识一律禁止使用。
2. 每一条主张必须引用证据编号，格式为 [E3]。
3. 证据没有覆盖的内容，写进 "gap"，不要猜。
4. 不得编造原文引用。需要引用时只写编号。
5. 用韩语写作。
6. 只输出一个 JSON 对象，不要任何其他文字。

输出格式：
{"sections":[{"topic":"재물","points":[{"claim":"...","evidence":["E1"]}]}],
 "gap":["근거가 부족해 판단할 수 없는 항목"]}
"""


def chat(base, model, messages, api_key="", max_tokens=6000, temperature=0.2):
    """(content, 진단dict) 반환. 추론형 모델은 사고에 토큰을 다 쓰고 content가 빌 수 있다."""
    body = json.dumps({"model": model, "messages": messages,
                       "temperature": temperature, "max_tokens": max_tokens,
                       "stream": False}).encode()
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    req = urllib.request.Request(f"{base}/chat/completions", data=body, headers=headers)
    with urllib.request.urlopen(req, timeout=300) as r:
        d = json.load(r)
    ch = d["choices"][0]
    m = ch["message"]
    diag = {"finish": ch.get("finish_reason"),
            "reasoning_len": len(m.get("reasoning_content") or ""),
            "usage": {k: v for k, v in (d.get("usage") or {}).items() if "token" in k}}
    return (m.get("content") or ""), diag


def build_prompt(report, limit=24):
    """근거를 [E1..En]으로 번호 매겨 프롬프트를 만든다."""
    ev = []
    for row in report["evidence"]:
        for c in row["candidates"]:
            ev.append((row["topic"], c["source"], c["section"], c["quote"]))
    ev = ev[:limit]
    lines = []
    for i, (topic, src, sec, q) in enumerate(ev, 1):
        lines.append(f"[E{i}] ({topic}) {q}  — {src} / {sec}")
    f = report["facts"]
    head = (f"사주: {' '.join(f['pillars'].values())}\n"
            f"일간: {f['day_master']} | 오행: {f['elements']} | 십신: {f['roles']}\n"
            f"대운: {f['daewun']['direction']} {f['daewun']['start_months']:.2f}개월 "
            f"{' '.join(f['daewun']['list'])}\n"
            f"신살: {', '.join(x['name'] for x in report.get('shensha', []))}")
    return head, lines, ev


def validate(obj, ev):
    """근거 ID와 인용을 검증한다."""
    n = len(ev)
    issues = []
    for sec in obj.get("sections", []):
        for p in sec.get("points", []):
            ids = re.findall(r"E(\d+)", " ".join(p.get("evidence", [])))
            if not ids:
                issues.append(f"근거 없는 주장: {p.get('claim','')[:40]}")
            for i in ids:
                if not (1 <= int(i) <= n):
                    issues.append(f"존재하지 않는 근거 E{i}")
            # 본문에 원문을 직접 인용한 경우 대조
            for q in re.findall(r"「([^」]{8,})」", p.get("claim", "")):
                if not any(q in e[3] or e[3] in q for e in ev):
                    issues.append(f"원문에 없는 인용: {q[:30]}")
    return issues


def generate(report, base, model, api_key="", max_tokens=6000, limit=24):
    """보고서 dict → 해석 dict. 서비스에서 직접 호출하는 진입점."""
    head, lines, ev = build_prompt(report, limit)
    user = head + "\n\n【证据】\n" + "\n".join(lines)
    out, diag = chat(base, model, [{"role": "system", "content": SYSTEM},
                                   {"role": "user", "content": user}],
                     api_key, max_tokens)
    if not out.strip():
        raise RuntimeError(f"빈 응답: {diag}")
    obj = json.loads(re.sub(r"^```(?:json)?\s*|\s*```$", "", out.strip()))
    return {"output": obj, "issues": validate(obj, ev), "evidence_used": len(ev)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", required=True, help="report.py가 만든 JSON")
    ap.add_argument("--provider", default="deepseek", choices=list(PROVIDERS) + ["openai"])
    ap.add_argument("--base-url", default="")
    ap.add_argument("--model", default="")
    ap.add_argument("--api-key-env", default="")
    ap.add_argument("--max-tokens", type=int, default=0, help="0이면 provider 기본값")
    ap.add_argument("--limit", type=int, default=24, help="프롬프트에 넣을 근거 개수")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--out", default="")
    a = ap.parse_args()

    cfg = PROVIDERS.get(a.provider, {})
    base = a.base_url or cfg.get("base", "")
    model = a.model or cfg.get("model", "")
    key_env = a.api_key_env or cfg.get("key_env", "")
    api_key = os.environ.get(key_env, "") if key_env else ""
    if not base or not model:
        raise SystemExit("base-url/model 필요")

    report = json.load(open(a.report, encoding="utf-8"))
    head, lines, ev = build_prompt(report, a.limit)
    user = head + "\n\n【证据】\n" + "\n".join(lines)
    if a.dry_run:
        print(user)
        return

    mt = a.max_tokens or (6000 if a.provider == "deepseek" else 1200)
    try:
        res = generate(report, base, model, api_key, mt, a.limit)
    except Exception as e:
        print("생성 실패:", e)
        raise SystemExit(1)
    obj, issues = res["output"], res["issues"]
    result = {"provider": a.provider, "model": model, "output": obj,
              "issues": issues, "evidence_used": res["evidence_used"]}

    for sec in obj.get("sections", []):
        print(f"\n## {sec.get('topic','')}")
        for p in sec.get("points", []):
            ev_ids = " ".join(p.get("evidence", []))
            print(f"- {p.get('claim','')}  {ev_ids}")
    if obj.get("gap"):
        print("\n## 근거 부족")
        for g in obj["gap"]:
            print(f"- {g}")
    print(f"\n검증: 근거 {len(ev)}개 | 문제 {len(issues)}건")
    for i in issues[:10]:
        print("  ⚠", i)

    if a.out:
        json.dump(result, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"저장: {a.out}")


if __name__ == "__main__":
    main()
