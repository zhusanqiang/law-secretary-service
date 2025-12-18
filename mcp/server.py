#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MCP服务器 - 法律秘书格式化服务的MCP工具服务器
"""

import asyncio
import logging
from mcp import ClientSession, StdioServerParameters
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import InitializationOptions, ClientCapabilities, ServerCapabilities

from mcp.tools import register_tools

# 设置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 创建MCP服务器实例
server = Server("law-secretary-formatter")

# 注册工具
register_tools(server)

async def main():
    """主函数 - 启动MCP服务器"""
    logger.info("启动法律秘书格式化服务MCP服务器...")
    
    # 配置服务器参数
    params = StdioServerParameters(
        server_name="law-secretary-formatter",
        version="1.0.0"
    )
    
    # 启动stdio服务器
    async with stdio_server() as (read_stream, write_stream):
        async with server.create_session(
            read_stream, write_stream
        ) as session:
            # 等待会话结束
            await session.handle_request_stream()

if __name__ == "__main__":
    asyncio.run(main())