# templates.py - 从外部文件加载模板
import json
import os

# 定义配置文件路径
TEMPLATE_FILE_PATH = os.path.join(os.path.dirname(__file__), 'config', 'templates.json')

def load_templates():
    """从 JSON 文件加载模板"""
    if os.path.exists(TEMPLATE_FILE_PATH):
        try:
            with open(TEMPLATE_FILE_PATH, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"[ERROR] 加载模板文件失败: {e}")
            return {}
    else:
        print(f"[WARN] 模板文件不存在: {TEMPLATE_FILE_PATH}")
        return {}

# 加载模板字典
TEMPLATES = load_templates()

# 提供一个函数用于重新加载（可选，方便更新模板）
def reload_templates():
    global TEMPLATES
    TEMPLATES = load_templates()
    print("[INFO] 模板已重新加载")