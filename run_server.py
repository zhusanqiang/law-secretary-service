#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
法律秘书格式化服务 - 启动脚本
使用方式: python run_server.py
"""

import sys
import os
import json
import time
import threading
import subprocess
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import json

# 导入我们的模块
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from converter import identify_format, extract_content
from templates import TEMPLATES
from doc_generator import generate_docx_from_text

class FormatServiceHandler(BaseHTTPRequestHandler):
    """简化的HTTP处理器"""

    def do_GET(self):
        """处理GET请求"""
        if self.path == '/health':
            self.send_response(200)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.end_headers()
            response = {"status": "ok", "message": "服务运行正常"}
            self.wfile.write(json.dumps(response, ensure_ascii=False).encode('utf-8'))
        else:
            self.send_error(404, "Not Found")

    def do_POST(self):
        """处理POST请求"""
        if self.path == '/format':
            try:
                # 读取请求体
                content_length = int(self.headers['Content-Length'])
                post_data = self.rfile.read(content_length)

                # 解析JSON
                request_data = json.loads(post_data.decode('utf-8'))
                ai_output = request_data.get('ai_output', '')
                instruction = request_data.get('instruction', '')
                output_format = request_data.get('output_format', 'text')

                # 处理请求
                result = self.process_format_request(ai_output, instruction, output_format)

                if output_format.lower() == 'docx':
                    # 返回Word文档
                    self.send_response(200)
                    self.send_header('Content-Type', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document')
                    self.send_header('Content-Disposition', 'attachment; filename=generated_document.docx')
                    self.end_headers()
                    self.wfile.write(result.getvalue())
                else:
                    # 返回JSON
                    self.send_response(200)
                    self.send_header('Content-Type', 'application/json; charset=utf-8')
                    self.end_headers()
                    response = json.dumps(result, ensure_ascii=False)
                    self.wfile.write(response.encode('utf-8'))

            except Exception as e:
                self.send_response(500)
                self.send_header('Content-Type', 'application/json; charset=utf-8')
                self.end_headers()
                error_response = {"error": str(e), "status": "error"}
                self.wfile.write(json.dumps(error_response, ensure_ascii=False).encode('utf-8'))
        else:
            self.send_error(404, "Not Found")

    def process_format_request(self, ai_output, instruction, output_format):
        """处理格式化请求的核心逻辑"""
        # 1. 识别格式
        detected_format = identify_format(ai_output)
        print(f"[DEBUG] 识别到的AI输出格式: {detected_format}")

        # 2. 提取内容
        extracted_content = extract_content(ai_output, detected_format)
        print(f"[DEBUG] 提取后的内容:\n{extracted_content}\n")

        # 3. 应用模板（如果输出格式是text）
        final_output = extracted_content
        template_name = None
        if output_format.lower() == "text":
            for key in TEMPLATES:
                if key in instruction:
                    template_name = key
                    break

            if template_name:
                print(f"[INFO] 找到模板: {template_name}")
                template = TEMPLATES[template_name]
                final_output = template.replace("{{content}}", extracted_content)
            else:
                print(f"[INFO] 未找到匹配的文本模板")

        # 4. 根据输出格式返回结果
        if output_format.lower() == "docx":
            print(f"[INFO] 生成Word文档，指令: {instruction}")
            return generate_docx_from_text(final_output, instruction)
        else:
            return {"formatted_content": final_output, "template_used": template_name}

    def log_message(self, format, *args):
        """自定义日志格式"""
        print(f"[{time.strftime('%H:%M:%S')}] {format % args}")

def run_server():
    """运行服务器"""
    try:
        server = HTTPServer(('localhost', 8000), FormatServiceHandler)
        print("🚀 服务器启动成功!")
        print("=" * 50)
        print("服务地址: http://localhost:8000")
        print("健康检查: http://localhost:8000/health")
        print("格式化接口: http://localhost:8000/format (POST)")
        print("=" * 50)
        print("按 Ctrl+C 停止服务")
        print()

        server.serve_forever()
    except KeyboardInterrupt:
        print("\n\n⏹️  服务器已停止")
    except Exception as e:
        print(f"\n❌ 服务器启动失败: {e}")

def test_server():
    """测试服务器功能"""
    print("\n📋 开始测试服务器功能...")

    import requests
    import json

    base_url = "http://localhost:8000"

    # 测试1: 健康检查
    print("\n1. 测试健康检查接口...")
    try:
        response = requests.get(f"{base_url}/health")
        if response.status_code == 200:
            print("✓ 健康检查通过")
        else:
            print(f"✗ 健康检查失败: {response.status_code}")
            return False
    except Exception as e:
        print(f"✗ 健康检查错误: {e}")
        return False

    # 测试2: 文本格式化
    print("\n2. 测试文本格式化...")
    test_data = {
        "ai_output": '{"title": "测试合同", "content": "这是合同正文内容"}',
        "instruction": "使用合同格式",
        "output_format": "text"
    }

    try:
        response = requests.post(f"{base_url}/format", json=test_data)
        if response.status_code == 200:
            result = response.json()
            print("✓ 文本格式化成功")
            print(f"  使用的模板: {result.get('template_used')}")
            print(f"  输出预览: {result.get('formatted_content', '')[:100]}...")
        else:
            print(f"✗ 文本格式化失败: {response.status_code}")
            return False
    except Exception as e:
        print(f"✗ 文本格式化错误: {e}")
        return False

    # 测试3: Word文档生成
    print("\n3. 测试Word文档生成...")
    test_docx = {
        "ai_output": "测试合同\n\n第一条 合同内容\n\n第二条 违约责任",
        "instruction": "按合同格式排版并生成 Word 文档",
        "output_format": "docx"
    }

    try:
        response = requests.post(f"{base_url}/format", json=test_docx)
        if response.status_code == 200:
            # 保存文档
            with open("test_output.docx", "wb") as f:
                f.write(response.content)
            print("✓ Word文档生成成功")
            print("  文件保存为: test_output.docx")
        else:
            print(f"✗ Word文档生成失败: {response.status_code}")
            return False
    except Exception as e:
        print(f"✗ Word文档生成错误: {e}")
        return False

    print("\n✅ 所有测试通过！服务运行正常。")
    return True

def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description='法律秘书格式化服务')
    parser.add_argument('--test', action='store_true', help='运行测试')
    args = parser.parse_args()

    if args.test:
        # 直接运行核心功能测试，不启动服务器
        print("📋 运行核心功能测试...")
        exec(open('test_simple.py').read())
    else:
        print("法律秘书格式化服务")
        print("=" * 50)
        print("启动选项:")
        print("1. 直接启动服务器")
        print("2. 先运行核心测试")
        print("3. 运行服务器并测试")

        choice = input("\n请选择 (1-3): ").strip()

        if choice == "2":
            print("\n📋 运行核心功能测试...")
            exec(open('test_simple.py').read())
            print("\n" + "=" * 50)
            print("按回车键继续启动服务器...")
            input()
            run_server()
        elif choice == "3":
            print("\n📋 运行核心功能测试...")
            exec(open('test_simple.py').read())

            print("\n" + "=" * 50)
            print("正在启动服务器...")

            # 在新线程中启动服务器
            server_thread = threading.Thread(target=run_server, daemon=True)
            server_thread.start()

            # 等待服务器启动
            time.sleep(2)

            # 测试服务器
            if test_server():
                print("\n✅ 服务器测试通过！继续运行中...")
                print("按 Ctrl+C 停止服务")
                try:
                    while True:
                        time.sleep(1)
                except KeyboardInterrupt:
                    print("\n\n⏹️  服务器已停止")
        else:
            run_server()

if __name__ == "__main__":
    main()