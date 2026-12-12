"""위키문헌에서 명리 원전 수집."""
import json, os, sys, time, urllib.parse, urllib.request

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

API = "https://zh.wikisource.org/w/api.php"
OUT = r"C:\Users\User\Desktop\사주\research\raw"
os.makedirs(OUT, exist_ok=True)
UA = {"User-Agent": "saju-research/1.0 (local study)"}


def api(params):
    params = dict(params, format="json")
    url = API + "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
        return json.load(r)


def search(q, limit=10):
    d = api({"action": "query", "list": "search", "srsearch": q,
             "srlimit": limit, "srnamespace": "0"})
    return [x["title"] for x in d.get("query", {}).get("search", [])]


def extract(title):
    d = api({"action": "query", "prop": "extracts", "explaintext": 1,
             "titles": title, "redirects": 1})
    for _, p in d.get("query", {}).get("pages", {}).items():
        return p.get("title"), p.get("extract", "")
    return title, ""


def save(title, text):
    name = title.replace("/", "_").replace(" ", "_")
    with open(os.path.join(OUT, f"{name}.txt"), "w", encoding="utf-8") as f:
        f.write(text)
    return len(text)


QUERIES = ["三命通會", "窮通寶鑑", "欄江網", "子平眞詮", "子平真詮",
           "滴天髓", "淵海子平", "三命通會 卷"]

titles = set()
for q in QUERIES:
    try:
        got = search(q)
        print(f"[{q}] {got}")
        titles.update(got)
    except Exception as e:
        print(f"[{q}] search error: {e}")
    time.sleep(0.8)

# 三命通會 권별 페이지 강제 추가
for base in ("三命通會", "三命通會 (四庫全書本)"):
    for i in list(range(1, 13)) + [f"卷{n}" for n in ["一","二","三","四","五","六","七","八","九","十","十一","十二"]]:
        titles.add(f"{base}/卷{i}" if isinstance(i, int) else f"{base}/{i}")

# 관련도 낮은 페이지 제외
BAD = ("東醫寶鑒", "司牧寶鑑", "廬山蓮宗", "東國通鑒", "國朝寶鑑",
       "明心寶鑑", "品花寶鑒", "全覽")
titles = {t for t in titles if not any(b in t for b in BAD)}

print(f"\n=== fetching {len(titles)} pages ===")
for t in sorted(titles):
    try:
        real, text = extract(t)
        if len(text) < 200:
            print(f"  SKIP {real} ({len(text)} chars)")
            continue
        n = save(real, text)
        print(f"  OK   {real}: {n:,} chars")
    except Exception as e:
        print(f"  ERR  {t}: {e}")
    time.sleep(0.7)
