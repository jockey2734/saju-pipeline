"""골드셋 평가 — 로컬 llama-server에 추출 태스크를 돌리고 채점한다.

채점 항목
  인용 정확도(precision) : 모델이 낸 quote 중 기대 quote에 맞는 비율
  누락률 대신 재현율(recall) : 기대 quote 중 모델이 찾아낸 비율
  환각률(hallucination)   : chunk 원문에 없는 quote를 낸 비율
  스키마 준수             : JSON 파싱 + items 배열
"""
import argparse, json, os, re, subprocess, sys, time, unicodedata, urllib.request

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
GOLD = os.path.join(HERE, "eval", "goldset.json")
OUTDIR = os.path.join(HERE, "eval")
LOG = os.path.join(HERE, "eval_run.log")

BIN = r"C:\llama-cpp\llama-server.exe"
MODEL = r"D:\hf\models\Qwen3.8-27B\Qwen3.8-27B-UD-IQ4_XS.gguf"
PORT = 8082

SYSTEM = """你是命理古籍的摘录器。只做摘录，不做解释。

规则：
1. 只能使用【原文】里出现的文字。原文之外的知识一律禁止。
2. 原文里只要出现与【检索主题】或【关键词】相关的语句，就必须摘录出来，不要自行省略。
3. 每一条 quote 必须与原文逐字一致，不得改写、不得简化、不得合并。
4. 禁止解释、评价、推断、补充。只做摘录。
5. 只输出一个 JSON 对象，前后不得有任何文字。
6. 只有原文确实与主题完全无关时，才返回 "items": []。
7. 输出必须严格采用下列字段，不得增删或改名：
{
  "items": [
    {"quote": "与原文逐字一致的句子", "topic_tag": "检索主题", "terms": ["原文中出现的术语"]}
  ]
}
"""

HINTS = {    "A1_일간본성": ("戊土本性", ["戊土", "土之性", "厚", "燥", "润"]),
    "A2_조후":     ("调候寒暖", ["调候", "寒", "暖", "丙火", "解冻", "严寒"]),
    "A3_억부":     ("旺衰强弱", ["旺", "衰", "强", "弱", "太过", "不及"]),
    "A4_격국":     ("格局", ["格局", "格", "月令"]),
    "A5_용신":     ("用神喜忌", ["用神", "喜", "忌", "相神"]),
    "A6_식상":     ("食神伤官", ["食神", "伤官", "泄秀"]),
    "A7_재성":     ("正财偏财", ["正财", "偏财", "财多", "财旺"]),
    "A8_관성":     ("官星七杀", ["官星", "七杀", "官杀", "制"]),
    "A9_인성":     ("印绶", ["印绶", "正印", "偏印", "印"]),
    "A10_육친":    ("六亲妻财", ["六亲", "妻", "财", "父", "母", "子"]),
    "A11_형충합":  ("刑冲合", ["三合", "半合", "相冲", "相害", "合"]),
    "A12_통변":    ("岁运流年", ["岁运", "流年", "大运", "应期"]),
    "A13_일주시주": ("日柱时柱", ["戊辰日", "丁巳时", "日", "时"]),
    "A14_대운":    ("大运", ["大运", "运", "顺行"]),
    "A15_비겁":    ("比肩劫财", ["比肩", "劫财", "夺财", "分财"]),
    "A16_오행장부": ("五脏疾病", ["五脏", "五藏", "疾病", "病"]),
    "B1_戊土":     ("戊土", ["戊土"]),
    "B2_子月":     ("子月", ["十一月", "子月", "严寒", "冰冻"]),
    "B3_戊辰日":   ("戊辰日", ["戊辰日"]),
    "B4_丁巳時":   ("丁巳时", ["丁巳时", "丁巳"]),
    "B5_土旺無木": ("土旺无木", ["土", "甲", "木", "疏"]),
    "B6_비겁탈재": ("比劫夺财", ["比肩", "劫财", "财"]),
    "B7_三合水局": ("三合水局", ["三合", "水局", "申子辰"]),
    "B8_食神生財": ("食神生财", ["食神", "财"]),
}

WS = re.compile(r"\s+")
PUNCT = "，。；：、「」『』　,.;:"


def norm(s: str) -> str:
    s = unicodedata.normalize("NFC", s)
    s = WS.sub("", s)
    for c in PUNCT:
        s = s.replace(c, "")
    return s


def parse_json(text: str):
    """모델 출력에서 첫 JSON 객체를 꺼낸다. 코드펜스 허용."""
    if not text:
        return None
    t = text.strip()
    t = re.sub(r"^```(?:json)?\s*", "", t)
    t = re.sub(r"\s*```$", "", t)
    try:
        return json.loads(t)
    except Exception:
        pass
    # 균형 잡힌 첫 { ... }
    depth = 0
    start = None
    for i, ch in enumerate(t):
        if ch == "{":
            if depth == 0:
                start = i
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0 and start is not None:
                try:
                    return json.loads(t[start:i + 1])
                except Exception:
                    start = None
    return None


def ask(prompt: str, base: str, api_key: str = "", model: str = "local",
        max_tokens: int = 900) -> str:
    body = json.dumps({
        "model": model,
        "messages": [{"role": "system", "content": SYSTEM},
                     {"role": "user", "content": prompt}],
        "temperature": 0.1,
        "max_tokens": max_tokens,
        "stream": False,
    }).encode()
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    req = urllib.request.Request(f"{base}/chat/completions", data=body, headers=headers)
    with urllib.request.urlopen(req, timeout=300) as r:
        d = json.load(r)
    msg = d["choices"][0]["message"]
    return msg.get("content") or ""


def split_text(text: str, size: int = 400):
    """문장 경계에서 size자 안팎으로 자른다. 긴 원문 다단 호출용."""
    parts, buf = [], ""
    for sent in re.split(r"(?<=[。！？；\n])", text):
        if not sent:
            continue
        if buf and len(buf) + len(sent) > size:
            parts.append(buf)
            buf = sent
        else:
            buf += sent
    if buf:
        parts.append(buf)
    return parts


def extract_quotes(output: str):
    """모델 출력에서 quote 문자열만 뽑는다. 잘린 JSON도 정규식으로 복구."""
    parsed = parse_json(output)
    if isinstance(parsed, dict) and isinstance(parsed.get("items"), list):
        out = []
        for it in parsed["items"]:
            q = it.get("quote") if isinstance(it, dict) else None
            if isinstance(q, str) and q.strip():
                out.append(q.strip())
        return out, True
    out = []
    for m in re.finditer(r'"quote"\s*:\s*"((?:[^"\\]|\\.)*)"', output):
        try:
            q = json.loads('"' + m.group(1) + '"').strip()
        except Exception:
            continue
        if q:
            out.append(q)
    return out, False


def score(item, output, chunk_text):
    got, schema_ok = extract_quotes(output)

    exp = [e["quote"] for e in item["expected"]]
    nchunk = norm(chunk_text)

    def hit(a, b):  # a가 b 안에 들어가거나 그 반대
        na, nb = norm(a), norm(b)
        return bool(na) and (na in nb or nb in na)

    matched_got = [g for g in got if any(hit(g, e) for e in exp)]
    matched_exp = [e for e in exp if any(hit(g, e) for g in got)]
    halluc = [g for g in got if norm(g) not in nchunk]
    extra = [g for g in got if norm(g) in nchunk and g not in matched_got]

    # 주제 핵심어를 포함한 quote 비율 — 긴 원문에서 precision 대신 쓸 지표
    try:
        from build_goldset import STRICT
        keys = STRICT.get(item["topic"], [])
    except Exception:
        keys = []
    on_topic = sum(1 for q in got if not keys or any(k in q for k in keys))

    return {
        "id": item["id"], "topic": item["topic"], "source": item["source"],
        "schema_ok": schema_ok,
        "n_got": len(got), "n_exp": len(exp),
        "precision": len(matched_got) / len(got) if got else 0.0,
        "recall": len(matched_exp) / len(exp) if exp else 0.0,
        "on_topic_rate": on_topic / len(got) if got else 1.0,
        # 원문에 실제로 있는 quote 비율 — 인용 충실도
        "faithfulness": (len(got) - len(halluc)) / len(got) if got else 1.0,
        "extra_in_chunk": len(extra),
        "hallucinations": halluc,
        "output": output[:1500],
    }


def start_server(gguf: str, n_cpu_moe: int = 0):
    args = [BIN, "-m", gguf, "-c", "16384", "--host", "127.0.0.1", "--port", str(PORT),
            "-ngl", "999", "--jinja", "--reasoning", "off",
            "-fa", "on", "-ctk", "q4_0", "-ctv", "q4_0",
            "--parallel", "1", "--cache-reuse", "256", "-b", "2048", "-ub", "256"]
    if n_cpu_moe:
        args += ["--n-cpu-moe", str(n_cpu_moe)]
    log = open(LOG, "w", encoding="utf-8")
    p = subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT)
    for _ in range(300):
        if p.poll() is not None:
            raise SystemExit("llama-server exited: " + open(LOG, encoding="utf-8", errors="ignore").read()[-1500:])
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health", timeout=3) as r:
                if r.status == 200:
                    return p, log
        except Exception:
            pass
        time.sleep(1)
    raise SystemExit("timeout waiting for llama-server")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-start", action="store_true", help="이미 실행 중인 서버 사용")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--tag", default="qwen38")
    ap.add_argument("--gguf", default=MODEL, help="로컬 서버 기동에 쓸 gguf")
    ap.add_argument("--n-cpu-moe", type=int, default=0)
    ap.add_argument("--base-url", default="", help="외부/기존 서버의 OpenAI 호환 base (…/v1)")
    ap.add_argument("--api-key", default="", help="Bearer 토큰")
    ap.add_argument("--model", default="local", help="API에 보낼 model 이름")
    ap.add_argument("--max-tokens", type=int, default=900)
    ap.add_argument("--goldset", default=GOLD)
    ap.add_argument("--chunk-size", type=int, default=0,
                    help="0이면 통째로 1회, >0이면 문장 경계로 잘라 다단 호출")
    args = ap.parse_args()

    remote = bool(args.base_url)
    base = args.base_url if remote else f"http://127.0.0.1:{PORT}/v1"
    proc = log = None
    if not remote and not args.no_start:
        t0 = time.time()
        proc, log = start_server(args.gguf, args.n_cpu_moe)
        print(f"서버 준비 {time.time()-t0:.1f}s")

    gold = json.load(open(args.goldset, encoding="utf-8"))
    if args.limit:
        gold = gold[:args.limit]

    results = []
    t0 = time.time()
    try:
        for i, item in enumerate(gold, 1):
            cn, kws = HINTS.get(item["topic"], (item["topic"].split("_", 1)[-1], []))
            head = f"【检索主题】{cn}\n【关键词】{'、'.join(kws)}\n\n"

            if args.chunk_size:
                segments = split_text(item["chunk"], args.chunk_size)
            else:
                segments = [item["chunk"]]

            quotes, schema_any = [], True
            for seg in segments:
                try:
                    out = ask(head + f"【原文】\n{seg}", base, args.api_key,
                              args.model, args.max_tokens)
                except Exception as e:
                    print(f"  ERR {item['id']}: {e}")
                    continue
                qs, ok = extract_quotes(out)
                quotes += qs
                schema_any = schema_any and ok

            merged = json.dumps({"items": [{"quote": q} for q in quotes]},
                                ensure_ascii=False)
            r = score(item, merged, item["chunk"])
            r["schema_ok"] = schema_any   # 세그먼트 단위 실제 준수 여부
            r["segments"] = len(segments)
            results.append(r)
            print(f"[{i:2d}/{len(gold)}] {item['id']} {r['topic']:14s} "
                  f"schema={'Y' if r['schema_ok'] else 'N'} "
                  f"prec={r['precision']:.2f} rec={r['recall']:.2f} "
                  f"halluc={len(r['hallucinations'])}")
    finally:
        if proc:
            proc.terminate()
            try:
                proc.wait(15)
            except Exception:
                proc.kill()
            log.close()

    n = len(results)
    summary = {
        "tag": args.tag,
        "items": n,
        "elapsed_s": round(time.time() - t0, 1),
        "schema_pass": sum(r["schema_ok"] for r in results) / n,
        "precision": sum(r["precision"] for r in results) / n,
        "recall": sum(r["recall"] for r in results) / n,
        "faithfulness": sum(r["faithfulness"] for r in results) / n,
        "on_topic_rate": sum(r.get("on_topic_rate", 1.0) for r in results) / n,
        "extra_in_chunk_quotes": sum(r["extra_in_chunk"] for r in results),
        "items_with_hallucination": sum(1 for r in results if r["hallucinations"]),
        "hallucinated_quotes": sum(len(r["hallucinations"]) for r in results),
        "empty_outputs": sum(1 for r in results if r["n_got"] == 0),
    }
    out = {"summary": summary, "results": results}
    path = os.path.join(OUTDIR, f"results_{args.tag}.json")
    json.dump(out, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    print("\n=== 요약 ===")
    for k, v in summary.items():
        print(f"  {k}: {v:.3f}" if isinstance(v, float) else f"  {k}: {v}")
    print(f"\n저장: {path}")


if __name__ == "__main__":
    main()
