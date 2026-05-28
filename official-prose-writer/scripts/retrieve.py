#!/usr/bin/env python3
"""retrieve.py — 调用 RAG 检索接口获取芒果日志相关段落"""

import json
import urllib.request
import urllib.parse
import sys


RAG_URL = "http://localhost:8000/search"
DEFAULT_COLLECTION = "hunan_mango"
DEFAULT_TOP_K = 5


def retrieve(query: str, top_k: int = DEFAULT_TOP_K, collection: str = DEFAULT_COLLECTION) -> list:
    """
    调用 RAG 检索接口
    
    Args:
        query: 搜索关键词
        top_k: 返回结果数
        collection: 向量库 collection 名
    
    Returns:
        list: [{"title": str, "score": float, "body": str}, ...]
    """
    payload = json.dumps({
        "question": query,
        "collection": collection,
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
        print(f"检索失败: {e}", file=sys.stderr)
        return []
    
    # 解析返回结果（兼容 matches / results 两种格式）
    results = []
    if isinstance(result, list):
        items = result
    elif isinstance(result, dict):
        items = result.get('matches', result.get('results', []))
    else:
        items = []
    
    for item in items:
        metadata = item.get('metadata', {})
        title = metadata.get('filename', item.get('title', item.get('source', '未知来源')))
        body = item.get('text', item.get('body', item.get('content', '')))
        results.append({
            "title": title,
            "score": item.get('score', 0.0),
            "body": body
        })
    
    return results


def print_results(results: list):
    """格式化打印检索结果"""
    if not results:
        print("未找到相关结果")
        return
    
    for i, r in enumerate(results, 1):
        print(f"\n{'='*60}")
        print(f"[{i}] 相关度: {r['score']:.4f}")
        print(f"来源: {r['title']}")
        print(f"{'='*60}")
        print(r['body'][:500])
        if len(r['body']) > 500:
            print("...(截断)")


def main():
    import argparse
    parser = argparse.ArgumentParser(description='芒果日志 RAG 检索')
    parser.add_argument('query', nargs='?', default='AI 战略', help='搜索关键词')
    parser.add_argument('-k', '--top-k', type=int, default=DEFAULT_TOP_K, help=f'返回结果数 (默认 {DEFAULT_TOP_K})')
    parser.add_argument('-c', '--collection', default=DEFAULT_COLLECTION, help=f'Collection 名 (默认 {DEFAULT_COLLECTION})')
    parser.add_argument('--json', action='store_true', help='以 JSON 格式输出')
    args = parser.parse_args()
    
    print(f"检索: query=\"{args.query}\", top_k={args.top_k}, collection={args.collection}")
    results = retrieve(args.query, args.top_k, args.collection)
    
    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        print_results(results)
    
    # 返回结果概要
    if results:
        scores = [r['score'] for r in results]
        print(f"\n共 {len(results)} 条结果, 相关度范围: {min(scores):.4f} ~ {max(scores):.4f}")


if __name__ == '__main__':
    main()
