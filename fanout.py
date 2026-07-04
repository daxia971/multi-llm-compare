"""fanout.py —— 把一个问题并发扇出给多家大模型，收集回复。

用法：
    py fanout.py "你的问题"
    # 或从 stdin： echo "问题" | py fanout.py

输出：JSON 打到 stdout，同时存到 reports/fanout.json。
各家都走 OpenAI 兼容 /chat/completions；国内 API 自动绕开本机代理。
"""

from __future__ import annotations

import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx
import yaml

ROOT = Path(__file__).resolve().parent


def _resolve_key(raw: str) -> str:
    if isinstance(raw, str) and raw.startswith("env:"):
        return os.environ.get(raw[4:], "")
    return raw or ""


def load_config() -> dict:
    return yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))


def ask_one(provider: dict, question: str, req: dict) -> dict:
    name = provider["name"]
    model = provider["model"]
    url = provider["base_url"].rstrip("/") + "/chat/completions"
    key = _resolve_key(provider["api_key"])
    # 输出长度：环境变量 MLL_MAX_TOKENS 可临时覆盖（大白话/详细模式用）
    max_tokens = int(os.environ.get("MLL_MAX_TOKENS") or req.get("max_tokens", 600))
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": question}],
        "max_tokens": max_tokens,
        "temperature": req.get("temperature", 0.3),
    }
    start = time.perf_counter()
    # 国内 API：trust_env=False 绕开代理
    try:
        with httpx.Client(trust_env=False, timeout=req.get("timeout", 90)) as c:
            r = c.post(url, headers={"Authorization": f"Bearer {key}",
                                     "Content-Type": "application/json"}, json=payload)
        ms = (time.perf_counter() - start) * 1000
        if r.status_code == 200:
            data = r.json()
            answer = data["choices"][0]["message"]["content"].strip()
            usage = data.get("usage", {})
            return {"name": name, "model": model, "answer": answer,
                    "ms": round(ms), "tokens": usage.get("total_tokens"), "error": None}
        return {"name": name, "model": model, "answer": "", "ms": round(ms),
                "error": f"HTTP {r.status_code}: {r.text[:200]}"}
    except Exception as e:
        ms = (time.perf_counter() - start) * 1000
        return {"name": name, "model": model, "answer": "", "ms": round(ms),
                "error": f"{type(e).__name__}: {str(e)[:200]}"}


def run(question: str) -> dict:
    cfg = load_config()
    providers = cfg.get("providers", [])
    req = cfg.get("request", {})
    with ThreadPoolExecutor(max_workers=len(providers) or 1) as ex:
        results = list(ex.map(lambda p: ask_one(p, question, req), providers))
    out = {"question": question, "results": results}
    rp = ROOT / "reports"
    rp.mkdir(exist_ok=True)
    (rp / "fanout.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    return out


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    question = " ".join(argv).strip() or sys.stdin.read().strip()
    if not question:
        print("用法: py fanout.py \"你的问题\"", file=sys.stderr)
        return 1
    out = run(question)
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
