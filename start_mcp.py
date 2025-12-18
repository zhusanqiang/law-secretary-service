#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
启动多租户平台
"""

import os
import sys
import uvicorn
import argparse

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def main():
    parser = argparse.ArgumentParser(description='启动法律秘书格式化服务 - 多租户平台')
    parser.add_argument('--host', default='0.0.0.0', help='服务器地址')
    parser.add_argument('--port', type=int, default=8000, help='服务器端口')
    parser.add_argument('--reload', action='store_true', help='开启热重载（开发模式）')
    parser.add_argument('--debug', action='store_true', help='开启调试模式')
    parser.add_argument('--init-db', action='store_true', help='初始化数据库（首次运行）')
    parser.add_argument('--mode', choices=['web', 'mcp'], default='web', help='运行模式：web（Web API模式）或mcp（MCP工具模式）')

    args = parser.parse_args()

    if args.mode == 'mcp':
        # 运行MCP工具模式
        print("=" * 60)
        print("法律秘书格式化服务 - MCP工具模式")
        print("=" * 60)
        print("正在启动MCP服务器...")
        print("按 Ctrl+C 停止服务\n")
        
        # 设置环境变量
        if args.debug:
            os.environ["DEBUG"] = "true"
            
        # 启动MCP服务器
        from mcp.server import Server
        import asyncio
        from mcp.server.stdio import stdio_server
        from mcp.tools import register_tools
        
        # 创建服务器实例
        server = Server("law-secretary-formatter")
        register_tools(server)
        
        async def run_mcp_server():
            async with stdio_server() as (read_stream, write_stream):
                async with server.create_session(read_stream, write_stream) as session:
                    await session.handle_request_stream()
        
        asyncio.run(run_mcp_server())
    else:
        # 运行Web API模式
        print("=" * 60)
        print("法律秘书格式化服务 - 多租户平台")
        print("=" * 60)
        print(f"服务地址: http://{args.host}:{args.port}")
        print(f"API文档: http://{args.host}:{args.port}/docs")
        print(f"管理界面: http://{args.host}:{args.port}/admin")
        print("=" * 60)

        # 初始化数据库
        if args.init_db:
            print("\n正在初始化数据库...")
            from mcp.database import init_db
            init_db()
            print("✓ 数据库初始化完成")

        # 设置环境变量
        if args.debug:
            os.environ["DEBUG"] = "true"

        print("\n正在启动服务器...")
        print("按 Ctrl+C 停止服务\n")

        # 启动服务器
        uvicorn.run(
            "mcp_app:app",
            host=args.host,
            port=args.port,
            reload=args.reload,
            log_level="debug" if args.debug else "info"
        )

if __name__ == "__main__":
    main()