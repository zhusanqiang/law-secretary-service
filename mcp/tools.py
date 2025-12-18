# mcp/tools.py - MCP工具定义
"""
MCP工具定义，将法律秘书格式化服务的核心功能封装成可通过MCP协议调用的工具
"""

from typing import Optional, Dict, Any, Union
from mcp.types import Tool, TextResource, ResourceReference
from mcp.server import Server
from mcp.server.stdio import stdio_server
import asyncio
import json

# 导入核心功能模块
from converter import identify_format, extract_content
from doc_generator import generate_docx_from_text

async def format_legal_document(
    ai_output: str,
    instruction: str,
    output_format: str = "text"
) -> Dict[str, Any]:
    """
    格式化法律文档
    
    Args:
        ai_output: AI生成的原始输出
        instruction: 用户指令
        output_format: 输出格式 ("text" 或 "docx")
    
    Returns:
        格式化结果
    """
    try:
        # 1. 识别格式
        detected_format = identify_format(ai_output)
        
        # 2. 提取内容
        extracted_content = extract_content(ai_output, detected_format)
        
        # 3. 生成输出
        if output_format == "docx":
            # 生成Word文档
            docx_stream = generate_docx_from_text(extracted_content, instruction)
            # 将BytesIO转换为base64编码的字符串
            import base64
            docx_base64 = base64.b64encode(docx_stream.getvalue()).decode('utf-8')
            
            return {
                "success": True,
                "format": "docx",
                "content": docx_base64,
                "detected_format": detected_format,
                "message": "文档已成功生成"
            }
        else:
            # 返回纯文本
            return {
                "success": True,
                "format": "text",
                "content": extracted_content,
                "detected_format": detected_format,
                "message": "文档已成功格式化"
            }
            
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "message": f"格式化过程中发生错误: {str(e)}"
        }

def register_tools(server: Server):
    """注册MCP工具"""
    
    # 注册格式化工具
    @server.call_tool()
    async def handle_format_legal_document(arguments: dict) -> list:
        """
        处理法律文档格式化请求
        """
        result = await format_legal_document(
            ai_output=arguments.get("ai_output", ""),
            instruction=arguments.get("instruction", ""),
            output_format=arguments.get("output_format", "text")
        )
        
        return [TextResource(
            text=json.dumps(result, ensure_ascii=False, indent=2),
            uri="result://format_legal_document"
        )]

    # 定义工具规范
    format_tool = Tool(
        name="format_legal_document",
        description="将AI生成的法律相关文本进行格式化、校验并生成Word文档",
        inputSchema={
            "type": "object",
            "properties": {
                "ai_output": {
                    "type": "string",
                    "description": "AI生成的原始输出内容"
                },
                "instruction": {
                    "type": "string",
                    "description": "用户关于如何格式化文档的指令"
                },
                "output_format": {
                    "type": "string",
                    "enum": ["text", "docx"],
                    "description": "期望的输出格式，默认为text",
                    "default": "text"
                }
            },
            "required": ["ai_output", "instruction"]
        }
    )
    
    # 将工具添加到服务器
    server.add_tool(format_tool)