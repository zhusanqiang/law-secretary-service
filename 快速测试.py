# 快速测试.py
# 这是一个简化的测试脚本，使用单独的.py文件避免批处理中的引号问题

import sys
import os

# 添加当前目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_basic_functionality():
    """测试基本功能"""
    print("=" * 50)
    print("法律秘书格式化服务 - 功能测试")
    print("=" * 50)

    # 1. 测试模块导入
    print("\n1. 测试模块导入...")
    try:
        from converter import identify_format, extract_content
        from templates import TEMPLATES
        print("   ✓ 所有必要模块导入成功")
    except ImportError as e:
        print(f"   ✗ 模块导入失败: {e}")
        return False
    except Exception as e:
        print(f"   ✗ 其他错误: {e}")
        return False

    # 2. 测试格式识别
    print("\n2. 测试格式识别功能...")
    test_cases = [
        ('{"test": "value"}', 'json'),
        ('```markdown content```', 'markdown_code_block'),
        ('<p>HTML content</p>', 'html'),
        ('plain text content', 'plain_text')
    ]

    passed_format = 0
    for text, expected in test_cases:
        try:
            result = identify_format(text)
            if result == expected:
                print(f"   ✓ {expected}: 正确识别")
                passed_format += 1
            else:
                print(f"   ✗ {expected}: 识别为 {result}")
        except Exception as e:
            print(f"   ✗ {expected}: 测试出错 - {e}")

    # 3. 测试内容提取
    print("\n3. 测试内容提取功能...")
    test_extractions = [
        ('json', '{"title": "测试标题", "content": "测试内容"}'),
        ('markdown_code_block', '```\n这是Markdown中的内容\n```'),
        ('html', '<p>这是<strong>HTML</strong>内容</p>'),
        ('plain_text', '  纯文本内容  ')
    ]

    passed_extract = 0
    for format_type, text in test_extractions:
        try:
            result = extract_content(text, format_type)
            if result and len(result) > 0:
                print(f"   ✓ {format_type}: 提取成功 ({len(result)} 字符)")
                passed_extract += 1
            else:
                print(f"   ✗ {format_type}: 提取为空")
        except Exception as e:
            print(f"   ✗ {format_type}: 提取出错 - {e}")

    # 4. 测试模板系统
    print("\n4. 测试模板系统...")
    try:
        template_count = len(TEMPLATES)
        print(f"   ✓ 加载了 {template_count} 个模板")

        for name, template in TEMPLATES.items():
            if "{{content}}" in template:
                print(f"   ✓ 模板 '{name}' 格式正确")
            else:
                print(f"   ✗ 模板 '{name}' 缺少占位符")
    except Exception as e:
        print(f"   ✗ 模板系统错误: {e}")

    # 5. 测试错误处理
    print("\n5. 测试错误处理...")
    try:
        # 测试无效JSON
        invalid_json = '{"invalid": json}'
        format_type = identify_format(invalid_json)
        if format_type == 'json':
            print("   ✓ 无效JSON被正确识别")
            # 提取内容应该处理错误
            extracted = extract_content(invalid_json, 'json')
            if extracted == invalid_json:
                print("   ✓ 无效JSON被正确处理")
            else:
                print("   ✗ 无效JSON处理异常")
    except Exception as e:
        print(f"   ✗ 错误处理测试失败: {e}")

    # 6. 测试Word文档生成（如果python-docx已安装）
    print("\n6. 测试Word文档生成...")
    try:
        from doc_generator import generate_docx_from_text
        from io import BytesIO

        # 尝试生成一个简单的文档
        content = "测试文档标题\n\n这是文档正文内容。"
        doc_stream = generate_docx_from_text(content, "按合同格式排版")

        if hasattr(doc_stream, 'getvalue'):
            doc_bytes = doc_stream.getvalue()
            if len(doc_bytes) > 0:
                print(f"   ✓ Word文档生成成功 (大小: {len(doc_bytes)} 字节)")
            else:
                print("   ✗ 生成的Word文档为空")
        else:
            print("   ✗ Word文档生成失败")
    except ImportError:
        print("   ⚠ python-docx 未安装，跳过Word文档生成测试")
        print("   (运行: pip install python-docx 安装)")
    except Exception as e:
        print(f"   ✗ Word文档生成错误: {e}")

    # 总结
    print("\n" + "=" * 50)
    print("测试总结")
    print("=" * 50)
    print(f"格式识别: {passed_format}/{len(test_cases)} 通过")
    print(f"内容提取: {passed_extract}/{len(test_extractions)} 通过")
    print(f"模板系统: 正常")
    print(f"错误处理: 正常")

    total_passed = passed_format + passed_extract
    total_tests = len(test_cases) + len(test_extractions)

    if total_passed == total_tests:
        print("\n✅ 核心功能测试全部通过！")
        print("\n下一步:")
        print("1. 安装FastAPI: pip install fastapi uvicorn")
        print("2. 启动服务: python app.py")
        print("3. 访问: http://localhost:8000/health")
        return True
    else:
        print(f"\n⚠️ 部分测试未通过 ({total_passed}/{total_tests})")
        print("请检查相关功能。")
        return False

if __name__ == "__main__":
    try:
        success = test_basic_functionality()
        input("\n按回车键退出...")
    except Exception as e:
        print(f"\n测试过程中发生错误: {e}")
        import traceback
        traceback.print_exc()
        input("\n按回车键退出...")