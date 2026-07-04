"""debate.py —— 多模型辩论的余额预检 + 单轮并发调度。

子命令：
  py debate.py estimate            余额预检 + 预估调用次数/花费（跑前用）
  py debate.py round <in> <out>    执行一轮：按各家不同 prompt 并发调用

round 输入 <in> JSON:
  {"providers":[{"name":"Kimi","messages":[{"role","content"},...]}, ...]}
round 输出 <out> JSON:
  {"results":[{"name","model","answer","ms","tokens","error","balance_issue"}, ...],
   "any_balance_issue": bool}

余额不足检测：命中 402 或错误里含 余额/欠费/insufficient/balance/quota/exceeded 等关键字。
国内 API 一律 trust_env=False 绕代理。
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

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = Path(__file__).resolve().parent
ROUNDS = 3  # 辩论轮数（不含第0轮独立作答）

_BAL_KW = ["余额", "欠费", "insufficient", "balance", "quota", "exceeded",
           "arrears", "not enough", "无可用", "额度"]


def _key(raw: str) -> str:
    if isinstance(raw, str) and raw.startswith("env:"):
        return os.environ.get(raw[4:], "")
    return raw or ""


def load_config() -> dict:
    return yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))


def _is_balance_err(status: int, text: str) -> bool:
    if status == 402:
        return True
    t = (text or "").lower()
    return any(k.lower() in t for k in _BAL_KW)


def call(provider: dict, messages: list, req: dict) -> dict:
    name, model = provider["name"], provider["model"]
    url = provider["base_url"].rstrip("/") + "/chat/completions"
    max_tokens = int(os.environ.get("MLL_MAX_TOKENS") or req.get("max_tokens", 600))
    payload = {"model": model, "messages": messages,
               "max_tokens": max_tokens,
               "temperature": req.get("temperature", 0.3)}
    start = time.perf_counter()
    try:
        with httpx.Client(trust_env=False, timeout=req.get("timeout", 90)) as c:
            r = c.post(url, headers={"Authorization": "Bearer " + _key(provider["api_key"])},
                       json=payload)
        ms = round((time.perf_counter() - start) * 1000)
        if r.status_code == 200:
            d = r.json()
            return {"name": name, "model": model,
                    "answer": d["choices"][0]["message"]["content"].strip(),
                    "ms": ms, "tokens": d.get("usage", {}).get("total_tokens"),
                    "error": None, "balance_issue": False}
        bal = _is_balance_err(r.status_code, r.text)
        return {"name": name, "model": model, "answer": "", "ms": ms,
                "error": f"HTTP {r.status_code}: {r.text[:200]}", "balance_issue": bal}
    except Exception as e:
        ms = round((time.perf_counter() - start) * 1000)
        return {"name": name, "model": model, "answer": "", "ms": ms,
                "error": f"{type(e).__name__}: {str(e)[:200]}", "balance_issue": False}


def run_round(providers_msgs: list, req: dict) -> dict:
    with ThreadPoolExecutor(max_workers=len(providers_msgs) or 1) as ex:
        results = list(ex.map(lambda pm: call(pm["_p"], pm["messages"], req), providers_msgs))
    return {"results": results, "any_balance_issue": any(r["balance_issue"] for r in results)}


# ---------- estimate ----------
def deepseek_balance(provider: dict) -> str:
    try:
        with httpx.Client(trust_env=False, timeout=20) as c:
            r = c.get(provider["base_url"].rstrip("/") + "/user/balance",
                      headers={"Authorization": "Bearer " + _key(provider["api_key"])})
        if r.status_code == 200:
            d = r.json()
            infos = d.get("balance_infos", [])
            if infos:
                b = infos[0]
                return f"余额 {b.get('total_balance')} {b.get('currency')}"
            return "可查询（无明细）"
        return f"查询失败 HTTP{r.status_code}"
    except Exception as e:
        return f"查询异常 {str(e)[:60]}"


def probe(provider: dict) -> dict:
    """极小探测：1 token，判断能用/余额不足。"""
    req = {"max_tokens": 1, "temperature": 0, "timeout": 30}
    r = call(provider, [{"role": "user", "content": "hi"}], req)
    if r["error"] is None:
        return {"name": provider["name"], "status": "✅ 可用"}
    if r["balance_issue"]:
        return {"name": provider["name"], "status": "⛔ 余额不足/欠费，需充值"}
    return {"name": provider["name"], "status": f"⚠️ 探测报错: {r['error'][:80]}"}


def estimate():
    cfg = load_config()
    providers = cfg.get("providers", [])
    n = len(providers)
    calls = n * (1 + ROUNDS)  # 第0轮 + ROUNDS 轮辩论
    print("=== 余额预检 ===")
    for p in providers:
        line = probe(p)
        extra = ""
        if "deepseek" in p["base_url"].lower():
            extra = " | " + deepseek_balance(p)
        print(f"  {line['name']}: {line['status']}{extra}")
    print("\n=== 花费预估 ===")
    print(f"  参与模型: {n} 家；辩论轮数: {ROUNDS} 轮（+第0轮独立作答）")
    print(f"  预计总调用次数: 约 {calls} 次（每家 {1+ROUNDS} 次）")
    print(f"  粗略 token: 约 {calls*1500//1000}k~{calls*3000//1000}k（后几轮要读别家观点，输入变长）")
    print("  这几家单价都很低，通常总花费在几毛到一两元级别；具体以各家账单为准。")
    print("\n⚠️ 若上面有『余额不足』的模型，请先充值，再开始辩论。")


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    if not argv:
        print("用法: py debate.py estimate | round <in.json> <out.json>", file=sys.stderr)
        return 1
    cmd = argv[0]
    if cmd == "estimate":
        estimate()
        return 0
    if cmd == "round":
        cfg = load_config()
        req = cfg.get("request", {})
        pmap = {p["name"]: p for p in cfg.get("providers", [])}
        data = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
        pms = []
        for item in data["providers"]:
            p = pmap.get(item["name"])
            if p:
                pms.append({"_p": p, "messages": item["messages"]})
        out = run_round(pms, req)
        Path(argv[2]).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps({"any_balance_issue": out["any_balance_issue"],
                          "ok": sum(1 for r in out["results"] if not r["error"]),
                          "fail": sum(1 for r in out["results"] if r["error"])}, ensure_ascii=False))
        return 0
    print("未知命令", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
