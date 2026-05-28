#!/usr/bin/env python3
"""chunker.py — 将 hunan_mango MD 文件按 ~450 中文字切块"""

import os
import re
import json

INPUT_DIR = "/home/ywj/rag-server/docs/hunan_mango"
OUTPUT_DIR = "/home/ywj/official-prose-writer/corpus/chunks"
TARGET_CHARS = 450  # 目标每块中文字数


def cn_count(s: str) -> int:
    """统计中文字符数"""
    return len(re.findall(r'[一-鿿]', s))


def split_paragraphs(text: str) -> list:
    """按空行分段"""
    paragraphs = re.split(r'\n\s*\n', text.strip())
    return [p.strip() for p in paragraphs if p.strip()]


def split_sentences(text: str) -> list:
    """按中英文句号、感叹号、问号切分"""
    sentences = re.split(r'(?<=[。！？.!?])', text)
    return [s.strip() for s in sentences if s.strip()]


def chunk_text(text: str, story_name: str, origin_file: str) -> list:
    """将文本按 ~450 中文字切块，优先在段落边界切"""
    paragraphs = split_paragraphs(text)
    
    # 过滤掉 front matter 和标题行
    filtered = []
    in_frontmatter = False
    for p in paragraphs:
        # front matter 用 --- 分隔
        stripped = p.strip()
        if stripped == '---':
            in_frontmatter = not in_frontmatter
            continue
        if in_frontmatter:
            continue
        # 过滤标题行（# 开头）
        lines = p.split('\n')
        content_lines = [l for l in lines if not l.startswith('#')]
        content_text = '\n'.join(content_lines).strip()
        if content_text:
            filtered.append(content_text)
    
    if not filtered:
        return []
    
    full_text = '\n\n'.join(filtered)
    
    chunks = []
    current = ""
    current_chars = 0
    chunk_index = 0
    
    for para in filtered:
        para_chars = cn_count(para)
        
        if current_chars + para_chars > TARGET_CHARS and current_chars > 0:
            # 保存当前块
            chunk_text = current.strip()
            if cn_count(chunk_text) >= 20:  # 最小块 20 字（适应短文）
                chunks.append({
                    "story": story_name,
                    "chunk_index": chunk_index,
                    "chars": cn_count(chunk_text),
                    "origin_file": origin_file,
                    "text": chunk_text
                })
                chunk_index += 1
            # 如果当前段落本身超长，需要进一步切分
            if para_chars > TARGET_CHARS:
                sentences = split_sentences(para)
                current = ""
                current_chars = 0
                for sent in sentences:
                    sent_chars = cn_count(sent)
                    if current_chars + sent_chars > TARGET_CHARS and current_chars > 0:
                        chunk_text = current.strip()
                        if cn_count(chunk_text) >= 20:
                            chunks.append({
                                "story": story_name,
                                "chunk_index": chunk_index,
                                "chars": cn_count(chunk_text),
                                "origin_file": origin_file,
                                "text": chunk_text
                            })
                            chunk_index += 1
                        current = sent
                        current_chars = sent_chars
                    else:
                        current = current + sent if current else sent
                        current_chars = cn_count(current)
            else:
                current = para
                current_chars = para_chars
        else:
            current = current + "\n\n" + para if current else para
            current_chars = cn_count(current)
    
    # 保存最后一块
    if current.strip() and cn_count(current.strip()) >= 10:
        chunks.append({
            "story": story_name,
            "chunk_index": chunk_index,
            "chars": cn_count(current.strip()),
            "origin_file": origin_file,
            "text": current.strip()
        })
    
    return chunks


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    all_chunks = []
    
    md_files = sorted([f for f in os.listdir(INPUT_DIR) if f.endswith('.md')])
    print(f"找到 {len(md_files)} 个 MD 文件")
    
    for filename in md_files:
        filepath = os.path.join(INPUT_DIR, filename)
        with open(filepath, 'r', encoding='utf-8') as f:
            text = f.read()
        
        # 提取标题作为 story_name
        title_match = re.search(r'^title:\s*(.+)$', text, re.MULTILINE)
        story_name = title_match.group(1).strip() if title_match else filename.replace('.md', '')
        
        chunks = chunk_text(text, story_name, filename)
        all_chunks.extend(chunks)
    
    print(f"共生成 {len(all_chunks)} 个 chunks")
    
    # 保存为 JSON
    output_path = os.path.join(OUTPUT_DIR, "all_chunks.json")
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(all_chunks, f, ensure_ascii=False, indent=2)
    print(f"已保存到 {output_path}")
    
    # 保存为单独文件
    for chunk in all_chunks:
        safe_name = re.sub(r'[^\w\u4e00-\u9fff]', '_', chunk['story'])[:50]
        chunk_file = os.path.join(OUTPUT_DIR, f"{chunk['origin_file'].replace('.md','')}_{chunk['chunk_index']:03d}.txt")
        with open(chunk_file, 'w', encoding='utf-8') as f:
            f.write(f"# 来源: {chunk['story']}\n")
            f.write(f"# 文件: {chunk['origin_file']}\n")
            f.write(f"# 字数: {chunk['chars']}\n\n")
            f.write(chunk['text'])
    
    # 统计
    if all_chunks:
        char_counts = [c['chars'] for c in all_chunks]
        print(f"字符数统计: 最小={min(char_counts)}, 最大={max(char_counts)}, 平均={sum(char_counts)/len(char_counts):.0f}")


if __name__ == '__main__':
    main()
