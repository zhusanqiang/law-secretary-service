# converter.py - 格式识别与内容提取逻辑
import json
import re
from typing import Dict, Any

def identify_format(text: str) -> str:
    text_stripped = text.strip()
    
    if text_stripped.startswith('{') or text_stripped.startswith('['):
        try:
            json.loads(text_stripped)
            return 'json'
        except ValueError:
            pass
    
    md_pattern = r'^```(?:\w+)?\n(.*?)\n```$'
    match = re.search(md_pattern, text_stripped, re.DOTALL)
    if match:
        return 'markdown_code_block'

    if re.search(r'<[^>]+>', text_stripped):
        return 'html'

    return 'plain_text'

def extract_content(text: str, format_type: str) -> str:
    if format_type == 'json':
        try:
            parsed_json = json.loads(text.strip())
            # 如果JSON的值是字符串，可能就是内容
            if isinstance(parsed_json, str):
                return parsed_json
            # 如果是对象，可能需要提取特定键，这里简单返回格式化后的JSON
            # 或者，如果结构已知，可以提取特定部分
            # 示例：return parsed_json.get("answer", "") 或 parsed_json.get("revision", [""])[0] if isinstance(parsed_json.get("revision"), list) else parsed_json.get("revision", "")
            # 暂时返回格式化后的JSON字符串
            return json.dumps(parsed_json, ensure_ascii=False, indent=2)
        except ValueError:
            return text
    elif format_type == 'markdown_code_block':
        match = re.search(r'^```(?:\w+)?\n(.*?)\n```$', text.strip(), re.DOTALL)
        if match:
            return match.group(1).strip()
        else:
            return text
    elif format_type == 'html':
        clean_text = re.sub(r'<[^>]+>', '', text)
        return clean_text.strip()
    elif format_type == 'plain_text':
        return text.strip()
    
    return text