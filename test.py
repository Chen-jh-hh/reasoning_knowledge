# backend/test.py
import asyncio
import sys
import os

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from reasoning_knowledge.feishu_knowledge_tool import FeishuHelpSearchTool

async def test_feishu_help_search_tool():
    """测试飞书帮助中心搜索工具"""
    print("=== 测试飞书帮助中心搜索工具 ===\n")
    
    # 创建工具实例
    tool = FeishuHelpSearchTool()
    
    # 测试用例
    test_queries = [
        "创建云文档",
        "如何分享云文档到IM",
        "飞书日历怎么用"
    ]
    
    for query in test_queries:
        print(f"🔍 搜索查询: '{query}'")
        print("-" * 50)
        
        # 执行搜索
        result = tool.run(query)
        
        # 检查是否有错误
        if "error" in result:
            print(f"❌ 错误: {result['error']}")
        else:
            print(f"✅ 找到 {result['count']} 个参考链接")
            
            # 显示答案
            if result.get("answer"):
                print(f"\n📝 答案: {result['answer'][:300]}...")
            
            # 显示参考链接
            references = result.get("references", [])
            for i, ref in enumerate(references, 1):
                print(f"\n{i}. 标题: {ref['title']}")
                print(f"   链接: {ref['url']}")
        
        print("\n" + "="*60 + "\n")

if __name__ == "__main__":
    # 运行测试
    asyncio.run(test_feishu_help_search_tool())