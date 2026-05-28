# 🥭 Mango Copywriting System (芒果系文案生产系统)

官方文稿风格化 + 公文排版渲染管线。基于 OpenClaw + Typst + RAG 构建。

## 架构总览

```
素材/草稿
  ↓
mango-writer (风格化改写)
  ↓
typeset-engine (版式渲染)
  ↓
PDF / DOCX / PPTX
```

### 核心组件

| 组件 | 说明 | 技术 |
|------|------|------|
| **mango-writer** | 官方文稿风格化 OpenClaw Skill | RAG + LLM Prompt |
| **typeset-engine** | 多主题 PDF/DOCX/PPTX 渲染引擎 | Typst + Python |
| **official-prose-writer** | 原始风格化管线（参考实现） | Python + RAG |

### 文档管线

```
素材 → cleanup(口语化清理) → stylize(芒果风格注入) → typeset-engine(渲染) → PDF/DOCX
```

- **mango-writer**：负责前两阶段（cleanup + stylize），输出风格化文本
- **typeset-engine**：负责最终排版渲染，支持公文（GB/T 9704）、研报、PPT等多种模板

## 目录结构

```
├── mango-writer/           # OpenClaw Skill — 官方文稿风格化
│   ├── SKILL.md            # 技能定义
│   └── references/
│       └── style-guide.md # 芒果风格指南（416行）
│
├── typeset-engine/         # 渲染引擎（独立项目）
│   ├── Dockerfile          # Docker 构建
│   ├── docker-compose.yaml
│   ├── templates/          # Typst 模板（公文/研报/PPT等）
│   ├── fonts/             # 中文字体（宋/黑/仿/楷/标宋）
│   ├── skill/              # OpenClaw Skill 定义
│   └── tests/              # 测试用例
│
├── official-prose-writer/  # 原始 Python 风格化项目（参考）
│   ├── scripts/            # chunker/retrieve/rewriter
│   ├── corpus/chunks/      # 芒果日志语料片段
│   └── docs/               # 原始风格指南
│
└── docs/                   # 项目文档
    └── 芒果系文案生产系统-改造方案全景分析.md
```

## 依赖

- **RAG 服务**：Qdrant + BGE-M3 向量检索（collection: hunan_mango）
- **LLM**：Qwen3.6-35B 或兼容模型
- **Typst**：PDF 渲染（容器内已安装）
- **OpenClaw**：Skill 运行框架

## 改造路线

当前系统部署在 VPS（Ubuntu Server），计划迁移至 Mac 本地开发 + Codex 改造架构：

```
VPS 现有系统
  ↓ git push
GitHub (本仓库)
  ↓ git clone
Mac 本地
  ↓ Codex 改造
  ↓ 本地测试
  ↓ git push
VPS pull / Docker 部署
```

## 相关仓库

- [OpenClaw](https://github.com/openclaw/openclaw) — AI 助手框架
- [typeset-engine 原始仓库](https://github.com/typst) — Typst 排版引擎

## 许可

内部项目，仅供久游网/电广传媒使用。
