"""Qwen3.8-27B IQ4_XS 부팅/속도/VRAM 스모크 테스트."""
import subprocess, time, json, urllib.request, sys

BIN   = r"C:\llama-cpp\llama-server.exe"
MODEL = r"D:\hf\models\Qwen3.8-27B\Qwen3.8-27B-UD-IQ4_XS.gguf"
PORT  = 8082
LOG   = r"C:\Users\User\Desktop\사주\scripts\qwen38-boot.log"

args = [BIN, "-m", MODEL, "-c", "32768", "--host", "127.0.0.1", "--port", str(PORT),
        "-ngl", "999", "--jinja", "-fa", "on", "-ctk", "q4_0", "-ctv", "q4_0",
        "--parallel", "1", "--cache-reuse", "256", "-ub", "1024"]

log = open(LOG, "w", encoding="utf-8")
p = subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT)

t0 = time.time()
ok = False
for _ in range(300):
    if p.poll() is not None:
        break
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health", timeout=3) as r:
            if r.status == 200:
                ok = True
                break
    except Exception:
        pass
    time.sleep(1)

print("health:", ok, "| load_s:", round(time.time() - t0, 1))
if not ok:
    if p.poll() is not None:
        print("server exited code", p.returncode)
        log.close()
        print(open(LOG, encoding="utf-8", errors="ignore").read()[-3000:])
    else:
        print("timeout waiting for health")
        p.terminate()
    sys.exit(1)

def vram():
    return subprocess.run(
        ["nvidia-smi", "--query-gpu=memory.used,memory.total", "--format=csv,noheader"],
        capture_output=True, text=True).stdout.strip()

print("vram:", vram())

def complete(prompt, n=64):
    body = json.dumps({"prompt": prompt, "n_predict": n,
                       "temperature": 0.1, "stream": False}).encode()
    req = urllib.request.Request(f"http://127.0.0.1:{PORT}/completion", data=body,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.load(r)

# 1) 속도: 긴 프롬프트
long_prompt = ("다음 글을 30자 이내로 요약하라.\n\n"
               + "명리학은 음양오행과 천간지지를 사용하여 사주의 구조를 해석한다. " * 80)
d = complete(long_prompt, 64)
tm = d.get("timings", {})
print(f"speed: pp {tm.get('prompt_per_second', 0):.1f} t/s | "
      f"tg {tm.get('predicted_per_second', 0):.1f} t/s | "
      f"prompt_tok {tm.get('prompt_n', 0)}")
print("out:", (d.get("content") or "").strip()[:150])

# 2) 스모크: 文言文 이해
d2 = complete("原文：「戊土生於子月，天氣嚴寒，喜丙火解凍，忌壬癸泛濫。」\n"
              "請用一句話說明這句話的命理含意。", 100)
print("\n文言smoke:", (d2.get("content") or "").strip()[:400])

print("\nvram peak:", vram())
p.terminate()
try:
    p.wait(15)
except Exception:
    p.kill()
log.close()
time.sleep(2)
print("after kill:", vram())
