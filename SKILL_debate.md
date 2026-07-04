---
name: multi-llm-debate
description: 让多家大模型就一个问题多轮辩论、有分歧就互相反驳，Claude 主持收敛并给最终见解，生成辩论过程 HTML。跑前先预检余额并报预估花费、等用户确认；余额不足则停下提醒充值。当用户说"多模型辩论：<问题>"、"让几个模型辩论一下"、"多模型辩论确认方案"时触发。
---

# multi-llm-debate 多模型辩论收敛

在 multi-llm 基础上：多模型多轮辩论 → 有分歧互相反驳 → Claude 收敛 → 最终见解。

## 工具位置
`F:\AI\projects\multi-llm`，`py` 执行。共用 config.yaml（含各家 key，gitignore）。
`debate.py`（余额预检 + 单轮调度）、`render_debate.py`（渲染）。默认辩论 3 轮。

## 输出风格：过程恒精简 + 最终固定 3 块

**辩论过程（各轮各家发言）→ 一律精简、省钱**：
- 每轮 prompt 追加「请用大白话，先给结论/立场，再列 2~3 条核心要点，≤150 字，不要长篇。」
- 过程 max_tokens 用 config 默认（600，可保持精简）。辩论多轮最烧钱，过程务必精简。

**最终输出（由 Claude 写，不额外花模型的钱）→ 固定 3 块，适度详细、大白话**（写进 debate_final.json）：
1. `my_view` —— ① 我(Claude)自己的观点/答案
2. `consensus` —— ② 各家观点总结（共识点 / 仍存分歧）
3. `evaluation` —— ③ 对各家的评价（谁答得好、差在哪）

「适度详细」：讲清核心即可，别过长。用户若说「更详细」可再展开（这部分是 Claude 写的，不消耗那 4 家 token）。

## 严格遵守的流程

### 第 0 步：跑前预检 + 报花费（必须，先停）
```bash
cd /f/AI/projects/multi-llm && py debate.py estimate
```
把余额状态 + 预估调用次数/花费**报给用户，等用户明确说"可以/开始"再继续**。
- 若某家显示『余额不足』或余额很低 → **提醒用户先充值**，不要硬跑。

### 第 1 步：第0轮 独立作答
构造 round 输入（每家相同 prompt = 用户问题），写 `reports/r0_in.json`：
```json
{"providers":[{"name":"Kimi","messages":[{"role":"user","content":"<问题>"}]}, ...每家都要...]}
```
```bash
py debate.py round reports/r0_in.json reports/r0_out.json
```
检查输出 `any_balance_issue`：**若为 true → 立即停，告诉用户哪家余额不足，等充值后说"可以"再继续**。

### 第 2 步：分歧判定（关键门槛）
读第 0 轮各家答案，由 Claude 判断**是否存在"大分歧"**：
- **大分歧** = 核心结论/立场相反或互斥（例如 A 说"能"、B 说"不能"；或给出对立方案）。
- **非大分歧** = 结论/立场基本一致，只是侧重点、措辞、举例不同。

判定结果分两条路：
- ✅ **无大分歧（立场基本一致）→ 直接跳到第 3 步收敛，不辩论**（省钱、也没必要）。在收敛里说明"各家立场一致，无需辩论"。
- ⚔️ **有大分歧 → 进入辩论，最多 3 轮**：
  1. 给每家构造新 messages：原问题 + 各家上轮观点摘要 + **具体争议点** + 请你针对分歧【辩护/反驳/修正】
  2. `py debate.py round reports/rN_in.json reports/rN_out.json`
  3. **每轮检查 any_balance_issue**，为 true 就停、提醒充值、等"可以"再继续
  4. 每轮后重新判定：若已收敛一致，提前结束辩论，不必凑满 3 轮。

### 第 3 步：收敛 + 最终 3 块 + 渲染
Claude 综合所有轮，写最终 3 块字段：`my_view`（我的观点）、`consensus`（各家总结:共识/分歧）、`evaluation`（对各家评价），
连同各轮 results 组装成 `reports/debate_final.json`（结构见 render_debate.py 顶部），然后：
```bash
py render_debate.py
```
生成 `reports/辩论.html`。

### 第 4 步：发给用户
```bash
cp reports/辩论.html "/f/test/.claude/多模型辩论.html"
lark-cli im +messages-send --as bot --chat-id <chat_id> --file "多模型辩论.html"
rm -f "/f/test/.claude/多模型辩论.html"
```
并在聊天里给一句话最终结论。

## 铁律
- **跑前必报花费、等确认**；**任何一轮余额不足立即停、提醒充值、等用户说"可以"再继续**
- config.yaml 含密钥，绝不外发
- 辩论要真的把"别家观点+争议点"喂回去，让模型有的放矢地反驳，而不是重复原答案
