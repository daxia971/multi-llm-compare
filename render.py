"""render.py —— 把对比结果渲染成 HTML。

输入 JSON（默认 reports/final.json，可传参指定）结构：
{
  "question": "……",
  "results": [ {"name","model","answer","ms","tokens","error"}, ... ],   // 被评判的各家
  "my_answer": "……",                        // Claude 自己的答案（单列，不参评）
  "verdict": {                               // 裁判结论
     "summary": "……",                       // 总体点评
     "ranking": [ {"name","comment"}, ... ]  // 排名+每家点评（按名次排好）
  }
}
用法： py render.py [final.json] [输出.html]
"""

from __future__ import annotations

import html
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def esc(s) -> str:
    return html.escape(str(s if s is not None else "")).replace("\n", "<br>")


def render(data: dict) -> str:
    q = data.get("question", "")
    results = data.get("results", [])
    my = data.get("my_answer", "")
    verdict = data.get("verdict", {}) or {}

    # 裁判排名
    rank_html = ""
    for i, r in enumerate(verdict.get("ranking", []), 1):
        medal = {1: "🥇", 2: "🥈", 3: "🥉"}.get(i, f"{i}.")
        rank_html += (f"<div class='rk'><span class='m'>{medal}</span>"
                      f"<b>{esc(r.get('name'))}</b>：{esc(r.get('comment'))}</div>")

    # 各家答案卡
    cards = ""
    for r in results:
        err = r.get("error")
        body = f"<div class='err'>❌ {esc(err)}</div>" if err else f"<div class='ans'>{esc(r.get('answer'))}</div>"
        meta = f"{esc(r.get('model'))} · {r.get('ms','?')}ms"
        if r.get("tokens"):
            meta += f" · {r['tokens']}tok"
        cards += (f"<div class='card'><div class='ch'><span class='nm'>{esc(r.get('name'))}</span>"
                  f"<span class='mt'>{meta}</span></div>{body}</div>")

    my_block = ""
    if my:
        my_block = (f"<div class='card claude'><div class='ch'><span class='nm'>🤖 Claude（我的答案）</span>"
                    f"<span class='mt'>仅供参考 · 不参与评判</span></div><div class='ans'>{esc(my)}</div></div>")

    return f"""<!DOCTYPE html>
<html lang="zh"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>多模型对比</title>
<style>
  *{{margin:0;padding:0;box-sizing:border-box;}}
  body{{font-family:-apple-system,"PingFang SC","Microsoft YaHei",sans-serif;background:#f3f5fb;color:#222;line-height:1.7;padding:16px;}}
  .wrap{{max-width:860px;margin:0 auto;}}
  .head{{background:linear-gradient(135deg,#5b6cff,#7d4bd0);color:#fff;border-radius:18px;padding:22px;margin-bottom:16px;}}
  .head .lb{{font-size:13px;opacity:.9;}}
  .head h1{{font-size:20px;margin-top:4px;}}
  .verdict{{background:#fff;border-radius:16px;padding:20px;margin-bottom:16px;box-shadow:0 4px 14px rgba(80,80,140,.1);border-left:5px solid #5b6cff;}}
  .verdict h2{{font-size:18px;color:#5b6cff;margin-bottom:10px;}}
  .verdict .sum{{font-size:15px;color:#333;margin-bottom:12px;}}
  .rk{{background:#f4f5ff;border-radius:10px;padding:9px 12px;margin:6px 0;font-size:14.5px;}}
  .rk .m{{margin-right:6px;}}
  .grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px;margin-bottom:12px;}}
  .card{{background:#fff;border-radius:14px;padding:14px 16px;box-shadow:0 3px 10px rgba(80,80,140,.08);}}
  .card.claude{{border:2px dashed #b9a3f0;background:#fbf9ff;grid-column:1/-1;}}
  .ch{{display:flex;justify-content:space-between;align-items:baseline;margin-bottom:8px;border-bottom:1px solid #eee;padding-bottom:6px;}}
  .nm{{font-weight:800;font-size:15px;color:#3a3a5a;}}
  .mt{{font-size:12px;color:#99a;}}
  .ans{{font-size:14.5px;color:#333;white-space:normal;}}
  .err{{font-size:13.5px;color:#c0392b;}}
  .foot{{text-align:center;color:#aab;font-size:12px;padding:16px 0;}}
</style></head>
<body><div class="wrap">
  <div class="head"><div class="lb">🔀 多模型对比</div><h1>{esc(q)}</h1></div>
  <div class="verdict">
    <h2>⚖️ Claude 裁判结论</h2>
    <div class="sum">{esc(verdict.get('summary'))}</div>
    {rank_html}
  </div>
  <div class="grid">{cards}</div>
  {my_block}
  <div class="foot">🔀 各家模型独立作答 · Claude 评判 · 我的答案仅供参考不参评</div>
</div></body></html>"""


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    src = Path(argv[0]) if argv else ROOT / "reports" / "final.json"
    out = Path(argv[1]) if len(argv) > 1 else ROOT / "reports" / "对比.html"
    data = json.loads(src.read_text(encoding="utf-8"))
    out.write_text(render(data), encoding="utf-8")
    print(str(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
