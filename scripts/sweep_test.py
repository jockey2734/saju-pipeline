"""Qwen3.8-27B 설정 스윕: ctx/ubatch 변경이 VRAM과 속도에 미치는 영향."""
import subprocess, time, json, urllib.request, sys, os

BIN   = r"C:\llama-cpp\llama-server.exe"
MODEL = r"D:\hf\models\Qwen3.8-27B\Qwen3.8-27B-UD-IQ4_XS.gguf"
PORT  = 8082
LOGD  = r"C:\Users\User\Desktop\사주\scripts"

CONFIGS = [
    ("ctx8k_ub128",  ["-c", "8192",  "-b", "2048", "-ub", "128"]),
    ("ctx16k_ub256", ["-c", "16384", "-b", "2048", "-ub", "256"]),
    ("ctx32k_ub128", ["-c", "32768", "-b", "2048", "-ub", "128"]),
]

TEXT = "명리학은 음양오행과 천간지지를 사용하여 사주의 구조를 해석한다. "

def vram():
    return subprocess.run(
        ["nvidia-smi", "--query-gpu=memory.used,memory.total", "--format=csv,noheader"],
        capture_output=True, text=True).stdout.strip()

def complete(prompt, n=48):
    body = json.dumps({"prompt": prompt, "n_predict": n,
                       "temperature": 0.1, "stream": False}).encode()
    req = urllib.request.Request(f"http://127.0.0.1:{PORT}/completion", data=body,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.load(r)

for name, extra in CONFIGS:
    logp = os.path.join(LOGD, f"qwen38-{name}.log")
    args = [BIN, "-m", MODEL, "--host", "127.0.0.1", "--port", str(PORT),
            "-ngl", "999", "--jinja", "--reasoning", "off",
            "-fa", "on", "-ctk", "q4_0", "-ctv", "q4_0",
            "--parallel", "1", "--cache-reuse", "256"] + extra

    log = open(logp, "w", encoding="utf-8")
    p = subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT)
    try:
        t0 = time.time()
        ok = False
        for _ in range(240):
            if p.poll() is not None:
                break
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health", timeout=3) as r:
                    if r.status == 200:
                        ok = True; break
            except Exception:
                pass
            time.sleep(1)
        load = round(time.time() - t0, 1)
        if not ok:
            print(f"[{name}] FAILED (code {p.poll()}) load {load}s")
            log.close()
            print(open(logp, encoding="utf-8", errors="ignore").read()[-800:])
            continue

        v0 = vram()
        d  = complete("요약: " + TEXT * 60, 48)
        tm = d.get("timings", {})
        print(f"[{name}] load {load}s | VRAM {v0} | "
              f"pp {tm.get('prompt_per_second',0):.1f} t/s | "
              f"tg {tm.get('predicted_per_second',0):.1f} t/s | "
              f"ptok {tm.get('prompt_n',0)}")
    finally:
        p.terminate()
        try:
            p.wait(15)
        except Exception:
            p.kill()
        log.close()
        time.sleep(3)
