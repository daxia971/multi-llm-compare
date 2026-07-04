"""render_debate.py —— 把多轮辩论过程渲染成 HTML。

输入 JSON（默认 reports/debate_final.json）：
{
  "question": "...",
  "rounds": [
    {"label":"第0轮 · 独立作答", "note":"", "results":[{"name","answer","ms","error"}, ...]},
    {"label":"第1轮 · 辩论", "note":"争议点：……", "results":[...]},
    ...
  ],
  "my_view": "① 我(Claude)自己的观点/答案",
  "consensus": "② 各家观点总结（共识点 / 仍存分歧）",
  "evaluation": "③ 对各家的评价（谁答得好、差在哪）"
}
用法： py render_debate.py [in.json] [out.html]
"""

from __future__ import annotations

import html
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def esc(s) -> str:
    return html.escape(str(s if s is not None else "")).replace("\n", "<br>")


def render(d: dict) -> str:
    q = d.get("question", "")
    rounds_html = ""
    for rd in d.get("rounds", []):
        cards = ""
        for r in rd.get("results", []):
            body = (f"<div class='err'>❌ {esc(r.get('error'))}</div>" if r.get("error")
                    else f"<div class='ans'>{esc(r.get('answer'))}</div>")
            cards += (f"<div class='card'><div class='nm'>{esc(r.get('name'))}"
                      f"<span class='mt'>{r.get('ms','?')}ms</span></div>{body}</div>")
        note = f"<div class='note'>🎯 {esc(rd.get('note'))}</div>" if rd.get("note") else ""
        rounds_html += (f"<div class='round'><h2>{esc(rd.get('label'))}</h2>{note}"
                        f"<div class='grid'>{cards}</div></div>")

    return f"""<!DOCTYPE html>
<html lang="zh"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>多模型辩论</title>
<style>
  *{{margin:0;padding:0;box-sizing:border-box;}}
  body{{font-family:-apple-system,"PingFang SC","Microsoft YaHei",sans-serif;background:#f2f3f9;color:#222;line-height:1.7;padding:16px;}}
  .wrap{{max-width:900px;margin:0 auto;}}
  .head{{background:linear-gradient(135deg,#6a3de8,#c0398f);color:#fff;border-radius:18px;padding:22px;margin-bottom:16px;}}
  .head .lb{{font-size:13px;opacity:.9;}} .head h1{{font-size:20px;margin-top:4px;}}
  .round{{margin-bottom:18px;}}
  .round h2{{font-size:17px;color:#6a3de8;margin-bottom:8px;padding-left:10px;border-left:4px solid #6a3de8;}}
  .note{{background:#fff4e6;border-radius:10px;padding:8px 12px;font-size:14px;color:#8a5a00;margin-bottom:10px;}}
  .grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:10px;}}
  .card{{background:#fff;border-radius:12px;padding:12px 14px;box-shadow:0 2px 8px rgba(90,70,160,.08);}}
  .nm{{font-weight:800;font-size:14px;color:#3a3a5a;display:flex;justify-content:space-between;align-items:baseline;border-bottom:1px solid #eee;padding-bottom:5px;margin-bottom:6px;}}
  .mt{{font-size:11px;color:#aab;font-weight:400;}}
  .ans{{font-size:14px;color:#333;}} .err{{font-size:13px;color:#c0392b;}}
  .consensus{{background:#eefaf0;border-radius:16px;padding:20px;margin:16px 0;border-left:5px solid #2e9e5b;}}
  .consensus h2{{color:#2e9e5b;font-size:18px;margin-bottom:10px;}}
  .verdict{{background:#fff;border-radius:16px;padding:20px;margin-bottom:16px;border-left:5px solid #6a3de8;box-shadow:0 4px 14px rgba(90,70,160,.1);}}
  .verdict h2{{color:#6a3de8;font-size:18px;margin-bottom:10px;}}
  .foot{{text-align:center;color:#aab;font-size:12px;padding:16px 0;}}
</style></head>
<body><div class="wrap">
  <div class="head"><div class="lb">🥊 多模型辩论收敛</div><h1>{esc(q)}</h1></div>
  {rounds_html}
  <div class="verdict"><h2>💡 我的观点</h2><div>{esc(d.get('my_view'))}</div></div>
  <div class="consensus"><h2>🤝 各家观点总结（共识 / 分歧）</h2><div>{esc(d.get('consensus'))}</div></div>
  <div class="verdict"><h2>⚖️ 对各家的评价</h2><div>{esc(d.get('evaluation'))}</div></div>
  <div class="foot">🥊 各模型多轮辩论 · Claude 主持收敛并给出最终见解</div>
</div></body></html>"""


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    src = Path(argv[0]) if argv else ROOT / "reports" / "debate_final.json"
    out = Path(argv[1]) if len(argv) > 1 else ROOT / "reports" / "辩论.html"
    out.write_text(render(json.loads(src.read_text(encoding="utf-8"))), encoding="utf-8")
    print(str(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
