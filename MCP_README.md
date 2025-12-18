# 法律秘书格式化服务 - 多租户平台 (MCP)

## 概述

法律秘书格式化服务已升级为支持多租户的平台，允许多个组织或个人独立使用服务，同时保持数据隔离和自定义配置。

## 主要特性

### 🏢 多租户支持
- 独立的租户空间
- 数据完全隔离
- 自定义配置和模板

### 🔐 安全认证
- API密钥认证
- JWT令牌支持
- 请求速率限制

### 📊 使用监控
- 实时使用统计
- 配额管理
- 计费支持

### 🎨 自定义模板
- 私有模板库
- 公开模板共享
- 模板分类管理

### 📱 管理界面
- 直观的Web管理面板
- 使用情况仪表板
- API密钥管理

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 初始化数据库（首次运行）

```bash
python start_mcp.py --init-db
```

### 3. 启动服务

```bash
# 生产模式
python start_mcp.py

# 开发模式（热重载）
python start_mcp.py --reload

# 调试模式
python start_mcp.py --debug
```

### 4. 访问服务

- **API文档**: http://localhost:8000/docs
- **管理界面**: http://localhost:8000/admin
- **健康检查**: http://localhost:8000/health

## API文档

### 认证接口

#### 创建租户
```http
POST /api/v1/tenants
Content-Type: application/json

{
    "name": "公司名称",
    "email": "admin@company.com",
    "billing_plan": "free",  // free, basic, premium, enterprise
    "settings": {
        "max_requests_per_day": 1000,
        "allow_custom_templates": true
    }
}
```

#### 登录获取令牌
```http
POST /api/v1/auth/login
Content-Type: application/x-www-form-urlencoded

email=admin@company.com&api_key=YOUR_API_KEY&api_secret=YOUR_API_SECRET
```

### 格式化接口

#### 格式化文档（多租户版本）
```http
POST /api/v2/format
Authorization: Bearer YOUR_JWT_TOKEN
Content-Type: application/json

{
    "ai_output": "这是要格式化的内容",
    "instruction": "使用合同格式",
    "output_format": "text",  // text 或 docx
    "template_id": "可选的模板ID"
}
```

#### 使用API密钥认证
```http
POST /api/v2/format
X-API-Key: YOUR_API_KEY
X-API-Secret: YOUR_API_SECRET
Content-Type: application/json

{
    "ai_output": "这是要格式化的内容",
    "instruction": "使用合同格式"
}
```

### 模板管理

#### 获取模板列表
```http
GET /api/v1/templates
Authorization: Bearer YOUR_JWT_TOKEN
```

#### 创建模板
```http
POST /api/v1/templates
Authorization: Bearer YOUR_JWT_TOKEN
Content-Type: application/json

{
    "name": "自定义合同",
    "content": "合同内容模板 {{content}}",
    "category": "contract",
    "is_public": false
}
```

### 使用统计

#### 获取使用统计
```http
GET /api/v1/usage?days=30
Authorization: Bearer YOUR_JWT_TOKEN
```

## 计费计划

| 功能 | 免费版 | 基础版 | 专业版 | 企业版 |
|------|-------|--------|--------|--------|
| 每日请求限制 | 100 | 1000 | 10000 | 无限制 |
| 自定义模板 | 5个 | 50个 | 无限制 | 无限制 |
| API密钥数量 | 1个 | 3个 | 10个 | 无限制 |
| 使用统计 | 基础 | 详细 | 详细+导出 | 详细+导出+API |
| 技术支持 | 社区 | 邮件 | 优先 | 专属 |

## 管理界面使用指南

### 1. 登录管理界面
访问 http://localhost:8000/admin，使用邮箱、API Key和API Secret登录。

### 2. 仪表板
- 查看今日使用次数
- 监控请求成功率
- 查看平均响应时间
- 跟踪使用配额

### 3. 租户管理
- 更新租户信息
- 修改计费计划
- 查看使用限制

### 4. 模板管理
- 创建自定义模板
- 管理模板分类
- 设置公开/私有
- 编辑和删除模板

### 5. 使用统计
- 查看历史使用数据
- 分析请求趋势
- 监控错误率
- 导出统计报告

### 6. API密钥管理
- 查看当前API密钥
- 重新生成密钥
- 管理多个API凭证

## 部署指南

### Docker部署

```dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 8000

CMD ["python", "start_mcp.py"]
```

### 环境变量

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| DATABASE_URL | 数据库连接字符串 | sqlite:///./mcp_platform.db |
| JWT_SECRET_KEY | JWT密钥 | 自动生成 |
| DEBUG | 调试模式 | false |

### 生产环境配置

1. 使用PostgreSQL数据库
```bash
export DATABASE_URL="postgresql://user:password@localhost/mcp_db"
```

2. 设置强密钥
```bash
export JWT_SECRET_KEY="your-secret-key-here"
```

3. 使用HTTPS
```bash
python start_mcp.py --ssl-keyfile=key.pem --ssl-certfile=cert.pem
```

## 开发指南

### 添加新的API端点

1. 在 `mcp_app.py` 中定义路由
2. 使用依赖注入获取当前租户
3. 实现业务逻辑

示例：
```python
@app.get("/api/v1/custom")
async def custom_endpoint(
    current_tenant: Tenant = Depends(get_current_tenant)
):
    return {"message": f"Hello {current_tenant.name}!"}
```

### 自定义中间件

在 `mcp/middleware/middleware.py` 中创建新的中间件类。

### 扩展数据模型

在 `mcp/models/database.py` 中定义新的数据模型。

## 故障排除

### 常见问题

1. **数据库连接失败**
   - 检查DATABASE_URL配置
   - 确保数据库服务正在运行

2. **认证失败**
   - 验证API密钥是否正确
   - 检查租户是否处于活跃状态

3. **速率限制**
   - 检查使用配额
   - 考虑升级计费计划

4. **模板未找到**
   - 确认模板ID正确
   - 检查模板权限（私有/公开）

### 日志查看

```bash
# 查看应用日志
tail -f logs/app.log

# 查看错误日志
tail -f logs/error.log
```

## 更新日志

### v2.0.0 (2024-01-18)
- ✨ 新增多租户支持
- ✨ 添加管理界面
- ✨ 实现使用统计和监控
- ✨ 支持自定义模板
- 🔒 增强安全性
- 📊 完善计费体系

### v1.0.0 (2023-12-15)
- 🎉 初始版本发布
- 📝 基础格式化功能
- 📄 Word文档生成

## 贡献指南

欢迎提交Issue和Pull Request！

1. Fork项目
2. 创建特性分支
3. 提交更改
4. 推送到分支
5. 创建Pull Request

## 许可证

MIT License

## 联系我们

- 邮箱: support@law-secretary.com
- 文档: https://docs.law-secretary.com
- GitHub: https://github.com/law-secretary/formatting-service