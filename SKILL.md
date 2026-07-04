---
name: multi-llm-compare
description: 把一个问题同时发给多家大模型（Kimi/DeepSeek/小米MiMo/GLM等），收集各家回答，由 Claude 当裁判点评排名，并附上 Claude 自己的答案，生成对比 HTML。当用户说"多模型对比：<问题>"、"对比问题：<问题>"、"让几个大模型都答一下"、"多个模型比一比"时触发。
---

# multi-llm-compare 多模型对比

一个问题扇出给多家大模型 → 收集回答 → Claude 当裁判 → 生成对比 HTML。

## 工具位置
`F:\AI\projects\multi-llm`，命令在该目录下用 `py` 执行。配置在 `config.yaml`（含各家 API Key，已 gitignore）。

## 触发
用户说「多模型对比：<问题>」「对比问题：<问题>」等，`<问题>` 即要问各家的内容。

## 工作流

### 1. 扇出调用各家模型
```bash
cd /f/AI/projects/multi-llm && py fanout.py "<用户的问题>"
```
- 并发调用 config.yaml 里的所有 provider，结果存 `reports/fanout.json`
- 每家含 answer / ms / tokens / error

### 2. Claude 写自己的答案 + 当裁判
读 `reports/fanout.json`，然后：
- **写 Claude 自己对该问题的答案**（`my_answer`，单列展示、不参与评判）
- **当裁判评判各家**（`verdict`）：给 `summary`（总体点评）和 `ranking`（按名次排好的 [{name, comment}]）
- 评判要客观：从准确性、完整性、是否切题、简洁度等维度；**不要评判 Claude 自己的答案**
- 把上述合并进一个 `reports/final.json`（在 fanout.json 基础上加 `my_answer` 和 `verdict` 两个字段）

合并可用：
```bash
py -c "import json;d=json.load(open('reports/fanout.json',encoding='utf-8'));d['my_answer']=...;d['verdict']=...;json.dump(d,open('reports/final.json','w',encoding='utf-8'),ensure_ascii=False,indent=2)"
```
（或直接用 Write 写出 reports/final.json）

### 3. 渲染 HTML
```bash
cd /f/AI/projects/multi-llm && py render.py
```
生成 `reports/对比.html`。

### 4. 发给用户
飞书环境下发到当前对话（**必须 --as bot**）：
```bash
cp reports/对比.html "/f/test/.claude/多模型对比.html"
lark-cli im +messages-send --as bot --chat-id <chat_id> --file "多模型对比.html"
rm -f "/f/test/.claude/多模型对比.html"
```
再在聊天里用文字给一句话结论（谁最好、简要理由）。

## 注意
- 国内 API 已在 fanout.py 里用 `trust_env=False` 绕开代理
- config.yaml 含密钥，**绝不提交/外发**
- 火山方舟等平台 model 要用完整带版本号 id（如 `glm-5-2-260617`）；可 `GET /v3/models` 查
- 想加/删模型：改 config.yaml 的 providers

## 仓库
（私有，本地自用）
