# multi-llm 多模型对比

一个问题同时发给多家大模型，收集各家回答，由一个模型当裁判点评排名，生成对比 HTML。

## 组成
- `fanout.py` — 读 config.yaml，并发调用各家 OpenAI 兼容 API，输出 JSON
- `render.py` — 把结果（各家答案 + 裁判结论 + 附加答案）渲染成对比 HTML
- `config.yaml` — 各家 base_url / api_key / model（**含密钥，勿提交**）
- `SKILL.md` — 作为 Claude Code 技能：说「多模型对比：<问题>」即可触发

## 用法
```bash
pip install -r requirements.txt
cp config.example.yaml config.yaml   # 填各家 API Key
py fanout.py "你的问题"               # 得到各家答案 reports/fanout.json
# （Claude 写自己的答案+裁判，合成 reports/final.json）
py render.py                          # 生成 reports/对比.html
```

## 特点
- 各家并发、自动计时/统计 token
- 国内 API 自动绕开本机代理（trust_env=False）
- 裁判由强模型担任，且不评判自己的答案（避免偏袒）
- 单文件 HTML 报告，可分享

## 许可
MIT
