#!/usr/bin/env python3
"""
rewriter.py — 芒果日志官方稿风格化引擎

核心流程: cleanup_official(text) → stylize_official(clean, raw, top_k)
组合函数: polish(text) = cleanup + stylize

LLM: http://192.168.34.100:8001/v1 (OpenAI 兼容)
纯 Python + urllib，无第三方依赖
"""

import json
import urllib.request
import urllib.parse
import sys
import os
import re
import argparse

# ============ 配置 ============
LLM_BASE_URL = "http://192.168.34.100:8001/v1"
LLM_MODEL = "Qwen3.6-35B-A3B-Claude-4.7-Distill.Q8_0.gguf"
RAG_URL = "http://localhost:8000/search"
RAG_COLLECTION = "hunan_mango"

STYLE_GUIDE_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "docs", "style-guide.md")

# ============ STYLIZE 系统提示词（内嵌第12章10条硬约束）============
STYLIZE_SYSTEM_PROMPT = """你是一位资深的湖南广电芒果日志官方稿件撰写专家。你的任务是将清理后的初稿改写为符合芒果日志风格的正式官方稿件。

【芒果日志风格化10条硬约束】

1. **称谓硬约束**：龚政文必须带完整职务前缀「湖南广播影视集团（台）党委书记、董事长」；蔡怀军用「集团（台）党委副书记、总经理」；机构首次出现用全称。

2. **政治锚定硬约束**：每篇稿件必须包含至少1处政治表述，从「习近平新时代中国特色社会主义思想」「习近平文化思想」「党的二十大精神」「省委省政府部署」中选取，置于段首或段尾。

3. **数据硬约束**：每个主体段落必须包含至少1组阿拉伯数字数据（如「营收同比增长24%」「用户达7560万」），禁止用汉字大写数字替代。

4. **排比硬约束**：全文至少出现1处排比结构，从以下模板中选用——破折号排比（——XX、XX、XX）、序号排比（一是…二是…三是…）、双动词对仗（拥抱AI，驾驭AI）、以X为Y（以五新战略为牵引）、从X到Y（从工具应用到智媒跃升）。

5. **战略词硬约束**：全文必须包含至少2个顶层战略词，优先使用「数智化平台型媒体集团」「系统性变革」「文化和科技融合」「五新战略」「双前锋」「顶压前行」。

6. **开头硬约束**：首段采用「时间+事件+人物+核心动作」格式，以具体日期开头（如「5月22日，」），禁用口语化过渡。

7. **结尾硬约束**：末段必须使用古汉风意象升华，从「山河」「星河」「热土」「长河」「时代回响」「家国记忆」「新程」「华章」中选取意象词，构成对仗或呼应结构。

8. **句式硬约束**：优先使用30-50字长句营造庄重感，排比分项可用10-20字短句；禁止口语碎句；使用破折号「——」展开分述。

9. **动词硬约束**：用「指出/强调/表示/部署/推进/落实/贯彻」替代「说/讲/搞/做/让」；用「取得显著成效/实现多点突破」替代口语评价。

10. **禁止硬约束**：绝对禁止网络用语、第一人称口语（我们/我）、感叹号连用、英文标点混用。

【参考风格样本】
以下是从芒果日志中检索到的相关段落，请参考其风格进行改写：

{rag_examples}

【原始初稿】
{raw_text}

请直接输出改写后的正式官方稿件，不要添加任何说明或注释。"""


CLEANUP_SYSTEM_PROMPT = """你是一位专业的公文润色编辑。你的任务是将口语化、自媒体风格的初稿清理为规范的书面语初稿。

规则：
1. 去除口语化表达（咱们、真的牛、搞得不错、干劲很足等）
2. 将网络用语转为正式表达
3. 补全缺失的主语和宾语
4. 统一人称（用机构名替代"我们"）
5. 保留所有事实信息和数据，不要增删内容
6. 输出纯文本，不要添加任何说明

请直接输出清理后的文本。"""


# ============ LLM 调用 ============

def call_llm(system_prompt: str, user_prompt: str, temperature: float = 0.7) -> str:
    """调用 OpenAI 兼容的 LLM 接口"""
    url = f"{LLM_BASE_URL}/chat/completions"
    
    payload = json.dumps({
        "model": LLM_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "temperature": temperature,
        "max_tokens": 4096
    }).encode('utf-8')
    
    req = urllib.request.Request(
        url,
        data=payload,
        headers={'Content-Type': 'application/json'},
        method='POST'
    )
    
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            result = json.loads(resp.read().decode('utf-8'))
        content = result['choices'][0]['message']['content']
        # 去除可能的 <think/> 标签
        content = re.sub(r'<think.*?</think\s*>', '', content, flags=re.DOTALL)
        return content.strip()
    except Exception as e:
        print(f"LLM 调用失败: {e}", file=sys.stderr)
        raise


# ============ RAG 检索 ============

def retrieve_rag(query: str, top_k: int = 3) -> list:
    """调用 RAG 检索接口获取参考段落"""
    payload = json.dumps({
        "question": query,
        "collection": RAG_COLLECTION,
        "top_k": top_k
    }).encode('utf-8')
    
    req = urllib.request.Request(
        RAG_URL,
        data=payload,
        headers={'Content-Type': 'application/json'},
        method='POST'
    )
    
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            result = json.loads(resp.read().decode('utf-8'))
    except Exception as e:
        print(f"RAG 检索失败: {e}", file=sys.stderr)
        return []
    
    results = []
    items = result if isinstance(result, list) else result.get('matches', result.get('results', []))
    for item in items:
        metadata = item.get('metadata', {})
        title = metadata.get('filename', item.get('title', item.get('source', '')))
        body = item.get('text', item.get('body', item.get('content', '')))
        results.append({
            "title": title,
            "score": item.get('score', 0.0),
            "body": body
        })
    return results


def format_rag_examples(results: list) -> str:
    """将 RAG 结果格式化为参考样本"""
    if not results:
        return "（未检索到相关参考样本）"
    
    parts = []
    for i, r in enumerate(results, 1):
        parts.append(f"【样本{i}】（来源：{r['title']}，相关度：{r['score']:.3f}）\n{r['body'][:400]}")
    return "\n\n".join(parts)


# ============ 核心函数 ============

def cleanup_official(text: str, temperature: float = 0.3) -> str:
    """
    清理初稿：去口语腔/自媒体味/碎句
    低温度确保稳定输出
    """
    return call_llm(CLEANUP_SYSTEM_PROMPT, text, temperature=temperature)


def stylize_official(clean_text: str, raw_text: str, top_k: int = 3, retrieve_query: str = None) -> str:
    """
    风格化改写：注入风格指纹 + RAG 示范段
    中温度保留一定创造性
    """
    if retrieve_query is None:
        # 从清理后文本中提取关键词作为检索 query
        retrieve_query = clean_text[:100]
    
    # RAG 检索参考段落
    rag_results = retrieve_rag(retrieve_query, top_k)
    rag_examples = format_rag_examples(rag_results)
    
    # 构建用户提示词
    user_prompt = STYLIZE_SYSTEM_PROMPT.format(
        rag_examples=rag_examples,
        raw_text=raw_text
    )
    
    return call_llm(
        "你是一位资深的湖南广电芒果日志官方稿件撰写专家。请严格按照系统提示词中的10条硬约束进行改写。",
        user_prompt,
        temperature=0.7
    )


def polish(text: str, top_k: int = 3, retrieve_query: str = None) -> str:
    """
    组合函数: cleanup + stylize
    完整的风格化处理流程
    """
    print("🔄 第一步：清理初稿...")
    clean = cleanup_official(text)
    print(f"✅ 清理完成 ({len(clean)} 字)")
    print()
    
    print("🔄 第二步：风格化改写...")
    result = stylize_official(clean, text, top_k, retrieve_query)
    print(f"✅ 风格化完成 ({len(result)} 字)")
    
    return result


# ============ 后处理 ============

def post_process(text: str) -> str:
    """后处理：压空格、统一标点"""
    # 压缩连续空格
    text = re.sub(r' {2,}', ' ', text)
    # 压缩连续空行（最多保留1个空行）
    text = re.sub(r'\n{3,}', '\n\n', text)
    # 统一英文标点为中文标点
    text = text.replace(',', '，').replace(';', '；').replace(':', '：')
    text = text.replace('!', '！').replace('?', '？')
    text = text.replace('(', '（').replace(')', '）')
    # 保留英文句号在数字/字母上下文中的情况
    # 压缩行首尾空格
    lines = [l.strip() for l in text.split('\n')]
    text = '\n'.join(lines)
    # 去除 </think残余
    text = re.sub(r'</?think\s*>', '', text)
    return text.strip()


# ============ 命令行入口 ============

def main():
    parser = argparse.ArgumentParser(description='芒果日志官方稿风格化引擎')
    parser.add_argument('--input', '-i', required=True, help='输入文件路径')
    parser.add_argument('--output', '-o', required=True, help='输出文件路径')
    parser.add_argument('--top-k', '-k', type=int, default=3, help='RAG 检索结果数 (默认 3)')
    parser.add_argument('--query', '-q', default=None, help='RAG 检索关键词 (默认自动提取)')
    parser.add_argument('--cleanup-only', action='store_true', help='仅执行清理，不风格化')
    parser.add_argument('--temperature', '-t', type=float, default=None, help='LLM 温度覆盖')
    args = parser.parse_args()
    
    # 读取输入
    if not os.path.exists(args.input):
        print(f"错误: 输入文件不存在: {args.input}", file=sys.stderr)
        sys.exit(1)
    
    with open(args.input, 'r', encoding='utf-8') as f:
        raw_text = f.read().strip()
    
    print(f"📄 输入文件: {args.input} ({len(raw_text)} 字)")
    
    if args.cleanup_only:
        print("🔄 执行清理...")
        temp = 0.3 if args.temperature is None else args.temperature
        result = cleanup_official(raw_text, temperature=temp)
    else:
        result = polish(raw_text, top_k=args.top_k, retrieve_query=args.query)
    
    # 后处理
    result = post_process(result)
    
    # 写入输出
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, 'w', encoding='utf-8') as f:
        f.write(result)
    
    print(f"\n✅ 输出文件: {args.output} ({len(result)} 字)")
    print(f"\n{'='*60}")
    print("改写结果预览：")
    print(f"{'='*60}")
    print(result[:1000])
    if len(result) > 1000:
        print("...(截断)")


if __name__ == '__main__':
    main()
