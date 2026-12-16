# -*- coding: utf-8 -*-
"""DeepSeek API 客户端（带重试退避）。

key 从环境变量或仓库根目录 .env 读取（DEEPSEEK_API_KEY=...），不写进任何正文文件。
查找顺序：环境变量 → 仓库根目录 .env（.env 不入库）。
"""
import io, os, sys, json, time, urllib.request, urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
ENV_CANDIDATES = [
    os.path.join(ROOT, ".env"),
]
BASE = "https://api.deepseek.com"
RETRYABLE_SSL = ("UNEXPECTED_EOF_WHILE_READING", "EOF occurred", "Connection reset",
                 "timed out", "Temporary failure", "handshake")


def load_key():
    key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
    if key:
        return key
    for path in ENV_CANDIDATES:
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8-sig") as f:  # utf-8-sig 兼容可能存在的 BOM
            for line in f:
                line = line.strip()
                if line.startswith("DEEPSEEK_API_KEY="):
                    return line.split("=", 1)[1].strip()
    raise RuntimeError("未找到 DEEPSEEK_API_KEY（环境变量或仓库根目录 .env）")


def _once(messages, model, temperature, max_tokens, timeout):
    key = load_key()
    body = json.dumps({
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": False,
    }).encode("utf-8")
    req = urllib.request.Request(
        BASE + "/chat/completions",
        data=body,
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + key},
        method="POST",
    )
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.loads(r.read().decode("utf-8"))
    ms = int((time.time() - t0) * 1000)
    text = data["choices"][0]["message"]["content"]
    usage = data.get("usage", {})
    usage["latency_ms"] = ms
    usage["model_returned"] = data.get("model")
    return text, usage


def chat(messages, model="deepseek-flash", temperature=0.0, max_tokens=4096,
         timeout=180, attempts=5, quiet=False):
    """返回 (text, usage)；失败时 text=None，usage 里带 error 与尝试记录。"""
    last = None
    tried = []
    for i in range(attempts):
        try:
            return _once(messages, model, temperature, max_tokens, timeout)
        except urllib.error.HTTPError as e:
            msg = f"HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:200]}"
            retry = e.code in (429, 500, 502, 503, 504)
        except Exception as e:
            msg = f"{type(e).__name__}: {e}"
            retry = any(k in msg for k in RETRYABLE_SSL)
        tried.append(msg)
        last = msg
        if not retry:
            break
        if i < attempts - 1:
            wait = 2 ** (i + 1)
            if not quiet:
                print(f"    [retry {i+1}/{attempts-1}] {msg[:70]} … {wait}s", flush=True)
            time.sleep(wait)
    return None, {"error": last, "attempts": tried}


if __name__ == "__main__":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    text, usage = chat([{"role": "user", "content": "只回四个字：连通正常"}], max_tokens=32)
    print("text:", text)
    print("usage:", usage)
