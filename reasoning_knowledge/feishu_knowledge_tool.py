# backend/reasoning_knowledge/feishu_knowledge_tool.py
import requests
from bs4 import BeautifulSoup
from typing import Dict, List, Any
import urllib.parse
import json


class FeishuHelpSearchTool:
    """飞书帮助中心搜索工具"""
    
    def __init__(self):
        self.name = "feishu_help_search"
        self.description = "用于搜索飞书帮助中心内容。"


    def _run(self, query: str) -> Dict[str, Any]:
        """
        调用帮助中心智能助手对话接口
        """
        try:
            # 构造质询URL
            encoded_query = urllib.parse.quote(query)
            chat_url = f"https://www.feishu.cn/hc/zh-CN/chat"
            
            # 设置请求头，模拟浏览器访问
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
                "Accept-Language": "zh-CN,zh;q=0.8,en-US;q=0.5,en;q=0.3",
                "Accept-Encoding": "gzip, deflate",
                "Connection": "keep-alive",
                "Upgrade-Insecure-Requests": "1",
                "Referer": "https://www.feishu.cn/hc/zh-CN/",
            }
            
            # 发送请求
            response = requests.get(chat_url, headers=headers, timeout=10)
            response.raise_for_status()
            
            # 解析HTML
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # 提取智能助手回答
            answer_elem = soup.find('div', class_='chat-content')
            if not answer_elem:
                # 尝试其他选择器
                answer_elem = soup.find('div', id='assistant-response')
            
            answer = ""
            if answer_elem:
                answer = answer_elem.get_text(strip=True)
            else:
                # 查找所有可能的答案元素
                possible_answers = soup.find_all(['p', 'div', 'li'], class_=lambda x: x and ('content' in x or 'answer' in x))
                for elem in possible_answers:
                    text = elem.get_text(strip=True)
                    if len(text) > 10:  # 过滤掉太短的文本
                        answer += text + "\n"
            
            # 提取参考链接
            reference_elems = soup.find_all('a', href=True)
            references = []
            for elem in reference_elems:
                href = elem.get('href', '')
                title = elem.get_text(strip=True)
                
                # 确保链接是完整的URL
                if href.startswith('/'):
                    href = 'https://www.feishu.cn' + href
                
                # 过滤出帮助中心的文章链接
                if '/hc/zh-CN/articles/' in href or '/hc/zh-CN/community/' in href:
                    references.append({
                        "title": title,
                        "url": href,
                        "snippet": ""
                    })
            
            return {
                "query": query,
                "answer": answer,
                "references": references,
                "count": len(references),
            }
            
        except Exception as e:
            return {"query": query, "error": f"质询失败: {str(e)}", "results": []}

    def run(self, query: str) -> Dict[str, Any]:
        """同步执行"""
        return self._run(query)

    async def arun(self, query: str) -> Dict[str, Any]:
        """异步执行"""
        return self._run(query)