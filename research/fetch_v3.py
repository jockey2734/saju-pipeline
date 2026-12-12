"""위키문헌 원전 수집 v3 — 정확한 페이지 + 429 백오프."""
import json, os, sys, time, urllib.parse, urllib.request

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

API = "https://zh.wikisource.org/w/api.php"
OUT = r"C:\Users\User\Desktop\사주\research\raw"
LOG = r"C:\Users\User\Desktop\사주\research\fetch.log"
os.makedirs(OUT, exist_ok=True)
UA = {"User-Agent": "saju-study/1.0 (personal research; contact: local)"}

TITLES = []
for n in ["一", "二", "三", "四", "五", "六", "七", "八", "九", "十", "十一", "十二"]:
    TITLES.append(f"三命通會/卷{n}")
for n in range(1, 13):
    TITLES.append(f"三命通會 (四庫全書本)/卷{n}")
TITLES += ["淵海子平", "子平眞詮", "滴天髓", "滴天髓闡微", "欄江網"]


def log(msg):
    print(msg)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(msg + "\n")


def get(params, tries=4):
    params = dict(params, format="json")
    url = API + "?" + urllib.parse.urlencode(params)
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429:
                wait = 15 * (2 ** i)
                log(f"    429 -> wait {wait}s")
                time.sleep(wait)
            else:
                raise
        except Exception as e:
            log(f"    err {e}")
            time.sleep(10)
    raise RuntimeError("give up")


def extract(title):
    d = get({"action": "query", "prop": "extracts", "explaintext": 1,
             "titles": title, "redirects": 1})
    for _, p in d.get("query", {}).get("pages", {}).items():
        return p.get("title"), p.get("extract", "")
    return title, ""


log(f"\n=== start {time.strftime('%H:%M:%S')} ===")
for t in TITLES:
    try:
        real, text = extract(t)
        if len(text) < 300:
            log(f"SKIP {real} ({len(text)} chars)")
            time.sleep(4)
            continue
        name = real.replace("/", "_").replace(" ", "_")
        with open(os.path.join(OUT, f"{name}.txt"), "w", encoding="utf-8") as f:
            f.write(text)
        log(f"OK   {real}: {len(text):,} chars")
    except Exception as e:
        log(f"ERR  {t}: {e}")
    time.sleep(4)
log(f"=== done {time.strftime('%H:%M:%S')} ===")
