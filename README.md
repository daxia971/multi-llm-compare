# multi-llm 多模型对比 & 辩论

把一个问题发给多家大模型（Kimi / DeepSeek / 小米MiMo / GLM 等，任意 OpenAI 兼容 API），
收集各家回答，由一个模型当裁判点评/收敛，生成对比或辩论过程 HTML。

## 两个能力

### 1) 对比（fanout + 裁判）
一个问题 → 各家并发作答 → 裁判点评排名 → 生成对比 HTML。
- `fanout.py` 并发调用各家；`render.py` 渲染对比 HTML

### 2) 辩论（有分歧才辩）
一个问题 → 各家先独立作答 → **判断是否有大分歧**：
- 立场基本一致 → 直接收敛，不辩论（省钱）
- 立场相反/互斥 → 最多辩 3 轮，每轮互相反驳，直到收敛
→ 生成辩论过程 HTML。
- `debate.py`（余额预检 + 单轮并发调度）；`render_debate.py` 渲染

## 两种输出模式（都用大白话，核心观点必留）
- **精简模式（默认）**：结论 + 3~5 条核心要点，≤200 字，省 token（`max_tokens=600`）
- **大白话模式**：把核心观点讲清、可举例，约 400 字（运行前 `export MLL_MAX_TOKENS=1200`）

## 省钱设计
- 输出默认精简，`max_tokens` 封顶
- 辩论会先判分歧，无分歧不空辩
- `debate.py estimate` 跑前预检余额（DeepSeek 可查具体余额）+ 预估调用次数；余额不足即停

## 用法
```bash
pip install -r requirements.txt
cp config.example.yaml config.yaml   # 填各家自己的 API Key
py fanout.py "你的问题"               # 各家答案 -> reports/fanout.json
py render.py                          # -> reports/对比.html
# 辩论：
py debate.py estimate                 # 先看余额/预估
py debate.py round <in.json> <out.json>
py render_debate.py                   # -> reports/辩论.html
```

## 作为 Claude Code 技能
`SKILL.md`（对比）与 `SKILL_debate.md`（辩论）可放进 skills 目录，用大白话触发：
> 「多模型对比：<问题>」 / 「多模型辩论：<问题>」（加"大白话版"切换详细模式）

## 安全
- 真实 API Key 只放本地 `config.yaml`（已 `.gitignore`），**不入库**
- 火山方舟等平台 model 用完整带版本号 id（如 `glm-5-2-260617`），可 `GET /v3/models` 查

## 许可
MIT
