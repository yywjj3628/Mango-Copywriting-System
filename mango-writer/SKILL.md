---
name: mango-writer
description: |
  芒果日志官方稿风格化生成系统。将粗糙素材/初稿改写为符合湖南广电芒果风格的正式官方稿件。
  内置 style-guide（60篇芒果日志原文提炼的完整风格指纹）、RAG 检索参考段落、两阶段 LLM 改写管线。
  触发词：「芒果风格」「官方稿」「芒果日志」「写通稿」「改写为芒果风格」「polish official」。
  ⚠️ 依赖本地 RAG 服务（localhost:8000）和本地 LLM（localhost:8001 或 Gateway 配置的模型）。
---

# 芒果日志官方稿风格化系统

## 概述

将粗糙素材/初稿通过 **两阶段管线**（清理 → 风格化）改写为符合湖南广电芒果日志风格的正式官方稿件。

**管线流程：**
```
原始素材/初稿
    ↓
[Phase 1] cleanup — 清理口语化/自媒体味
    ↓ 清洁初稿
[Phase 2] stylize — 注入芒果风格指纹 + RAG 参考段落
    ↓ 芒果风格官方稿
[可选] typeset-engine — 渲染为 PDF/DOCX
```

## 前置依赖

### RAG 服务（必须）
```bash
# 验证 RAG 服务可用
curl -s http://localhost:8000/search -d '{"question":"测试","collection":"hunan_mango","top_k":1}'
```

- Collection: `hunan_mango`（60篇芒果日志原文的向量）
- 端点: `POST http://localhost:8000/search`
- 参数: `{"question": "...", "collection": "hunan_mango", "top_k": N}`

### LLM（必须）
- **推荐**：通过 OpenClaw Gateway 调用（无需手动配 LLM 地址）
- **备选**：本地 LLM（`http://192.168.34.100:8001/v1`，模型 `Qwen3.6-35B-A3B-Claude-4.7-Distill`）
- 调用方式见下方「执行方式」

---

## 触发条件

用户说以下内容时触发：
- 「把这个改成芒果风格」
- 「写篇芒果日志风格的通稿」
- 「帮我风格化这篇官方稿」
- 「polish official」
- 「芒果风格改写」
- 「用芒果日志风格写」

---

## 核心知识文件

```
skills/mango-writer/
├── SKILL.md                    # 本文件
├── references/
│   └── style-guide.md          # ⭐ 芒果日志官方稿风格指纹手册（必读）
└── (pipeline 由 SKILL.md 内的 prompt 驱动，不需要独立脚本)
```

**style-guide.md 内容概要**（完整版在 references/ 下，生成前必须加载）：

| 章节 | 内容 |
|------|------|
| 第1章 风格定位 | 宏大叙事+精确数据+政治站位，三合一 |
| 第2章 称谓系统 | 领导人完整职务前缀、机构称谓体系 |
| 第3章 开头模板 | 5种开头模板（时间+事件式/对仗式/成果倒叙式/战略定位式/场景描绘式） |
| 第4章 排比结构 | 6种排比模板（破折号/序号/既要也要/以X为Y/从X到Y/双动词对仗） |
| 第5章 战略词体系 | 顶层战略词、比喻高频词、正面/管理/描述动词 |
| 第6章 数据呈现规则 | 阿拉伯数字、格式规范 |
| 第7章 政治/价值锚定 | 三层结构（习近平思想→会议精神→集团部署） |
| 第8章 结尾模板 | 古汉风意象升华（山河/星河/热土/长河等） |
| 第9章 段落与句长 | 概述段80-150字、主体段150-300字、结尾段50-100字 |
| 第10章 完整结构模板 | 新闻通稿/领导讲话/活动综述 3种结构 |
| 第11章 禁忌 | 口语/网络用语/第一人称/感叹号连用等 |
| 第12章 10条硬约束 | 浓缩版核心规则（直接嵌入改写 prompt） |
| 第13章 典型句库 | 40+ 真实样本句（开头/战略/数据/比喻/政治锚定/结尾） |

---

## 执行方式

### 方式A：通过 OpenClaw 直接调用（推荐）

不需要跑 Python 脚本，直接在对话中执行两阶段改写：

**Phase 1 — 清理初稿**
1. 读取 `references/style-guide.md` 第12章（10条硬约束）作为背景知识
2. 用 cleanup prompt 对原始素材进行清理（去口语化、补全主语、统一人称）

**Phase 2 — 风格化改写**
1. 调用 RAG 检索相关参考段落：
   ```bash
   curl -s http://localhost:8000/search \
     -H "Content-Type: application/json" \
     -d '{"question":"<从素材提取的关键词>","collection":"hunan_mango","top_k":3}'
   ```
2. 将清理后文本 + RAG 参考段落 + style-guide 核心规则传入 stylize prompt
3. 输出芒果风格官方稿

**后处理：** 压缩连续空格/空行、统一中文标点、去除 `<think/>` 残余

### 方式B：通过 Python 脚本调用

原始脚本位于 `/home/ywj/official-prose-writer/scripts/rewriter.py`：

```bash
# 完整管线（cleanup + stylize）
python3 /home/ywj/official-prose-writer/scripts/rewriter.py \
  -i /path/to/draft.txt -o /path/to/output.txt

# 仅清理
python3 /home/ywj/official-prose-writer/scripts/rewriter.py \
  -i /path/to/draft.txt -o /path/to/cleaned.txt --cleanup-only

# 指定 RAG 检索关键词
python3 /home/ywj/official-prose-writer/scripts/rewriter.py \
  -i /path/to/draft.txt -o /path/to/output.txt -q "小游戏 创新大赛"
```

### 方式C：子代理执行（适合长文本/批量）

用 `sessions_spawn` 派子代理执行，适合处理多个稿件或需要后台运行时。

---

## 内嵌 Prompt（执行时直接使用）

### Cleanup Prompt

```
你是一位专业的公文润色编辑。你的任务是将口语化、自媒体风格的初稿清理为规范的书面语初稿。

规则：
1. 去除口语化表达（咱们、真的牛、搞得不错、干劲很足等）
2. 将网络用语转为正式表达
3. 补全缺失的主语和宾语
4. 统一人称（用机构名替代"我们"）
5. 保留所有事实信息和数据，不要增删内容
6. 输出纯文本，不要添加任何说明

请直接输出清理后的文本。
```

### Stylize Prompt（核心）

将 style-guide 第12章的10条硬约束 + RAG 检索到的参考段落 + 原始素材组合为 stylize prompt。关键结构：

```
你是一位资深的湖南广电芒果日志官方稿件撰写专家。

【芒果日志风格化10条硬约束】
（从 style-guide.md 第12章完整复制）

【参考风格样本】
（RAG 检索结果格式化后插入）

【原始初稿】
（清理后的文本）

请直接输出改写后的正式官方稿件，不要添加任何说明或注释。
```

---

## 输出规范

### 改写后稿件要求

| 要求 | 标准 |
|------|------|
| 称谓 | 领导人带完整职务前缀，机构首次用全称 |
| 政治锚定 | 至少1处政治表述 |
| 数据 | 每个主体段落至少1组阿拉伯数字数据 |
| 排比 | 至少1处排比结构 |
| 战略词 | 至少2个顶层战略词 |
| 开头 | 时间+事件+人物+核心动作 |
| 结尾 | 古汉风意象升华 |
| 句式 | 30-50字长句为主，禁口语碎句 |
| 标点 | 中文标点，禁感叹号连用 |

### 后续处理（可选）

改写完成后，可接入 `typeset-engine`（theme: `gongwen`）渲染为 PDF/DOCX 格式输出。

---

## 踩坑记录

### 1. LLM 地址配置
- `rewriter.py` 硬编码 LLM 地址为 `http://192.168.34.100:8001/v1`
- 通过 OpenClaw 调用时无需此地址，直接使用 Gateway 路由的模型
- 若需修改脚本中的 LLM 地址，编辑 `rewriter.py` 顶部的 `LLM_BASE_URL`

### 2. RAG 服务依赖
- RAG 服务（`localhost:8000`）必须运行，否则 stylize 阶段无参考样本
- 验证命令：`curl -s http://localhost:8000/search -d '{"question":"测试","collection":"hunan_mango","top_k":1}'`
- 若 RAG 不可用，stylize 阶段仍可执行，但质量会下降（无参考样本）

### 3. Qwen 模型 `<think/>` 标签
- Qwen3 系列模型可能输出 `<think/>` 标签
- `rewriter.py` 已内置正则清理：`re.sub(r'<think.*?</think\s*>', '', content, flags=re.DOTALL)`
- 通过 OpenClaw 调用时也需注意此问题

### 4. chunker 仅用于数据准备
- `chunker.py` 将 MD 文件切块存入 `corpus/chunks/`
- 向量化后存入 RAG 的 `hunan_mango` collection
- 日常使用不需要重新运行

---

## 项目信息

- **原始项目**: `/home/ywj/official-prose-writer/`
- **corpus**: 60篇芒果日志原文（`/home/ywj/rag-server/docs/hunan_mango/`）
- **RAG collection**: `hunan_mango`（向量库中）
- **style-guide 基于原文提炼**: 所有样本均为真实原文摘录
