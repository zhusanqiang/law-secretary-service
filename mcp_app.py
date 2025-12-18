# mcp_app.py - 多租户平台主应用
from fastapi import FastAPI, Depends, HTTPException, status, Request, Form
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
import uvicorn
import os

# 导入多租户模块
from mcp.database import init_db, get_db
from mcp.models.database import Tenant, Template, UsageLog
from mcp.auth.auth import get_current_tenant, AuthService
from mcp.tenant.service import TenantService
from mcp.tenant.template_service import TemplateService
from mcp.middleware.middleware import (
    TenantMiddleware,
    LoggingMiddleware,
    RateLimitMiddleware,
    ErrorHandlerMiddleware,
    SecurityHeadersMiddleware
)

# 导入原始功能
from converter import identify_format, extract_content
from doc_generator import generate_docx_from_text

# 导入新创建的工具
try:
    from tools import legal_analyzer, contract_checker, clause_suggester
    TOOLS_AVAILABLE = True
except ImportError:
    print("警告: 未找到高级工具模块，部分功能将不可用")
    TOOLS_AVAILABLE = False

# 创建FastAPI应用
app = FastAPI(
    title="法律秘书格式化服务 - 多租户平台",
    description="支持多租户的法律文档格式化平台",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# 添加CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境应限制具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 添加自定义中间件
app.add_middleware(ErrorHandlerMiddleware)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(TenantMiddleware)
app.add_middleware(RateLimitMiddleware)
app.add_middleware(LoggingMiddleware)

# Pydantic模型
class TenantCreate(BaseModel):
    name: str
    email: str
    billing_plan: str = "free"
    settings: Optional[Dict[str, Any]] = None

class TenantUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    billing_plan: Optional[str] = None
    settings: Optional[Dict[str, Any]] = None

class TemplateCreate(BaseModel):
    name: str
    content: str
    category: str = "custom"
    description: Optional[str] = None
    is_public: bool = False
    variables: Optional[List[str]] = None
    tags: Optional[List[str]] = None

class TemplateUpdate(BaseModel):
    name: Optional[str] = None
    content: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = None
    is_public: Optional[bool] = None
    variables: Optional[List[str]] = None
    tags: Optional[List[str]] = None

class FormatRequest(BaseModel):
    ai_output: str
    instruction: str
    output_format: str = "text"
    template_id: Optional[str] = None  # 可选的模板ID

# 启动时初始化数据库
@app.on_event("startup")
async def startup_event():
    init_db()
    # 挂载静态文件，确保包含js等所有静态资源
    static_dir = os.path.join(os.path.dirname(__file__), "static")
    if os.path.exists(static_dir):
        app.mount("/static", StaticFiles(directory=static_dir), name="static")
    
    # 初始化新工具（如果可用）
    if TOOLS_AVAILABLE:
        try:
            # 可以在这里添加工具的初始化代码
            print("高级工具已成功加载")
        except Exception as e:
            print(f"工具初始化失败: {e}")

# 管理界面主页
@app.get("/admin")
async def admin_page():
    """返回管理界面"""
    html_path = os.path.join(os.path.dirname(__file__), "static", "admin.html")
    if os.path.exists(html_path):
        return FileResponse(html_path)
    else:
        return JSONResponse(
            status_code=404,
            content={"detail": "管理界面文件不存在"}
        )

# 添加单独的静态文件路由以确保JS文件可访问
@app.get("/static/{path:path}")
async def get_static_file(path: str):
    """获取静态文件"""
    file_path = os.path.join(os.path.dirname(__file__), "static", path)
    if os.path.exists(file_path):
        return FileResponse(file_path)
    raise HTTPException(status_code=404, detail="静态文件未找到")

# 健康检查
@app.get("/health")
async def health_check():
    return {
        "status": "ok",
        "service": "法律秘书格式化服务 - 多租户平台",
        "version": "2.0.0"
    }

# 认证API
@app.post("/api/v1/auth/login", response_model=Dict[str, Any])
async def login(
    email: str = Form(...),
    api_key: str = Form(...),
    api_secret: str = Form(...),
    db: Session = Depends(get_db)
):
    """租户登录接口"""
    try:
        from mcp.auth.auth import TenantAuth
        tenant = TenantAuth.authenticate_tenant(db, api_key, api_secret)

        if not tenant:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="API密钥或密码错误"
            )

        # 生成JWT令牌
        token = AuthService.create_jwt_token({"sub": tenant.tenant_id})

        return {
            "tenant": tenant.to_dict(),
            "token": token,
            "message": "登录成功"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"登录失败: {str(e)}"
        )

# 租户管理API
@app.post("/api/v1/tenants", response_model=Dict[str, Any])
async def create_tenant(tenant_data: TenantCreate, db: Session = Depends(get_db)):
    """创建新租户"""
    try:
        tenant_service = TenantService(db)
        tenant = tenant_service.create(
            name=tenant_data.name,
            email=tenant_data.email,
            billing_plan=tenant_data.billing_plan,
            settings=tenant_data.settings
        )

        # 生成JWT令牌
        token = AuthService.create_jwt_token({"sub": tenant.tenant_id})

        return {
            "tenant": tenant.to_dict(),
            "token": token,
            "message": "租户创建成功"
        }
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

@app.get("/api/v1/tenants/me", response_model=Dict[str, Any])
async def get_current_tenant_info(current_tenant: Tenant = Depends(get_current_tenant), db: Session = Depends(get_db)):
    """获取当前租户信息"""
    usage_info = TenantService(get_db()).check_usage_limit(current_tenant.tenant_id)
    return {
        "tenant": current_tenant.to_dict(),
        "usage": usage_info
    }

@app.put("/api/v1/tenants/me", response_model=Dict[str, Any])
async def update_current_tenant(
    tenant_data: TenantUpdate,
    current_tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db)
):
    """更新当前租户信息"""
    tenant_service = TenantService(db)
    updated_tenant = tenant_service.update(
        current_tenant.tenant_id,
        **tenant_data.dict(exclude_unset=True)
    )

    if not updated_tenant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="租户不存在"
        )

    return {
        "tenant": updated_tenant.to_dict(),
        "message": "租户信息更新成功"
    }

@app.post("/api/v1/tenants/me/regenerate-api-key", response_model=Dict[str, Any])
async def regenerate_api_key(
    current_tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db)
):
    """重新生成API密钥"""
    tenant_service = TenantService(db)
    new_keys = tenant_service.regenerate_api_key(current_tenant.tenant_id)

    if not new_keys:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="API密钥生成失败"
        )

    return {
        "api_key": new_keys["api_key"],
        "api_secret": new_keys["api_secret"],
        "message": "API密钥已重新生成，请妥善保存"
    }

# 模板管理API
@app.get("/api/v1/templates", response_model=Dict[str, Any])
async def list_templates(
    current_tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db),
    category: Optional[str] = None,
    search: Optional[str] = None,
    is_public: Optional[bool] = None,
    skip: int = 0,
    limit: int = 100
):
    """获取模板列表"""
    template_service = TemplateService(db)
    templates = template_service.list(
        tenant_id=current_tenant.tenant_id,
        category=category,
        search=search,
        is_public=is_public,
        skip=skip,
        limit=limit
    )

    return {"templates": [template.to_dict() for template in templates]}

@app.post("/api/v1/templates", response_model=Dict[str, Any])
async def create_template(
    template_data: TemplateCreate,
    current_tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db)
):
    """创建新模板"""
    # 检查租户是否有权限创建模板
    if not current_tenant.settings.get("allow_custom_templates", False):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="当前计划不允许创建自定义模板"
        )

    # 验证模板内容
    template_service = TemplateService(db)
    validation = template_service.validate_template(template_data.content)
    if not validation["is_valid"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"模板验证失败: {', '.join(validation['errors'])}"
        )

    template = template_service.create(
        tenant_id=current_tenant.tenant_id,
        name=template_data.name,
        content=template_data.content,
        category=template_data.category,
        description=template_data.description,
        is_public=template_data.is_public,
        variables=template_data.variables,
        tags=template_data.tags
    )

    return {
        "template": template.to_dict(),
        "validation": validation,
        "message": "模板创建成功"
    }

@app.get("/api/v1/templates/{template_id}", response_model=Dict[str, Any])
async def get_template(
    template_id: str,
    current_tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db)
):
    """获取模板详情"""
    template_service = TemplateService(db)
    template = template_service.get_by_id(template_id, current_tenant.tenant_id)

    if not template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="模板不存在"
        )

    return {
        "template": template.to_dict()
    }

@app.put("/api/v1/templates/{template_id}", response_model=Dict[str, Any])
async def update_template(
    template_id: str,
    template_data: TemplateUpdate,
    current_tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db)
):
    """更新模板"""
    template_service = TemplateService(db)
    template = template_service.update(
        template_id,
        current_tenant.tenant_id,
        **template_data.dict(exclude_unset=True)
    )

    if not template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="模板不存在或无权限修改"
        )

    return {
        "template": template.to_dict(),
        "message": "模板更新成功"
    }

@app.delete("/api/v1/templates/{template_id}", response_model=Dict[str, Any])
async def delete_template(
    template_id: str,
    current_tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db)
):
    """删除模板"""
    template_service = TemplateService(db)
    success = template_service.delete(template_id, current_tenant.tenant_id)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="模板不存在或无权限删除"
        )

    return {"message": "模板删除成功"}

# 格式化API（多租户版本）
@app.post("/api/v1/format", response_model=Dict[str, Any])
async def format_content(
    request: FormatRequest,
    current_tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db)
):
    """格式化内容"""
    try:
        # 检查使用限制
        tenant_service = TenantService(db)
        usage_check = tenant_service.check_usage_limit(current_tenant.tenant_id)
        if usage_check["is_limit_exceeded"]:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="已达到使用限制"
            )

        # 1. 识别格式
        detected_format = identify_format(request.ai_output)

        # 2. 提取内容
        extracted_content = extract_content(request.ai_output, detected_format)

        # 3. 处理模板
        final_output = extracted_content
        template_used = None

        if request.template_id:
            # 使用指定的模板
            template_service = TemplateService(db)
            template = template_service.get_by_id(request.template_id, current_tenant.tenant_id)
            if template:
                final_output = template.content.replace("{{content}}", extracted_content)
                template_used = template.name
        elif request.output_format == "text":
            # 尝试匹配指令中的关键词
            template_service = TemplateService(db)
            templates = template_service.list(tenant_id=current_tenant.tenant_id)

            for template in templates:
                if any(keyword in request.instruction.lower() for keyword in
                      [template.name.lower(), template.category.lower()]):
                    final_output = template.content.replace("{{content}}", extracted_content)
                    template_used = template.name
                    break

        # 4. 生成输出
        if request.output_format == "docx":
            # 生成Word文档
            docx_stream = generate_docx_from_text(final_output, request.instruction)
            from fastapi.responses import StreamingResponse
            return StreamingResponse(
                docx_stream,
                media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                headers={"Content-Disposition": "attachment; filename=document.docx"}
            )
        else:
            # 返回JSON
            return {
                "formatted_content": final_output,
                "template_used": template_used,
                "detected_format": detected_format,
                "tenant_id": current_tenant.tenant_id
            }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"格式化失败: {str(e)}"
        )

@app.post("/api/v1/templates/import", response_model=Dict[str, Any])
async def import_templates(
    templates: List[TemplateCreate],
    current_tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db)
):
    """批量导入模板"""
    try:
        template_service = TemplateService(db)
        imported_templates = template_service.import_templates(
            tenant_id=current_tenant.tenant_id,
            templates=templates
        )

        return {
            "templates": [template.to_dict() for template in imported_templates],
            "message": "模板导入成功"
        }
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

# 使用统计API
@app.get("/api/v1/usage-stats", response_model=Dict[str, Any])
async def get_usage_stats(
    current_tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db),
    days: int = 30
):
    """获取使用统计"""
    from datetime import datetime, timedelta

    # 获取最近N天的日志
    start_date = datetime.utcnow() - timedelta(days=days)

    logs = db.query(UsageLog).filter(
        UsageLog.tenant_id == current_tenant.tenant_id,
        UsageLog.timestamp >= start_date
    ).all()

    # 统计数据
    total_requests = len(logs)
    successful_requests = len([log for log in logs if 200 <= log.status_code < 300])
    error_requests = total_requests - successful_requests
    avg_processing_time = sum(log.processing_time_ms for log in logs) / total_requests if total_requests > 0 else 0
    total_data_transferred = sum(log.request_size + log.response_size for log in logs)

    # 按日期统计
    daily_stats = {}
    for log in logs:
        date = log.timestamp.date().isoformat()
        if date not in daily_stats:
            daily_stats[date] = {"requests": 0, "errors": 0}
        daily_stats[date]["requests"] += 1
        if log.status_code >= 400:
            daily_stats[date]["errors"] += 1

    return {
        "tenant_id": current_tenant.tenant_id,
        "period_days": days,
        "summary": {
            "total_requests": total_requests,
            "successful_requests": successful_requests,
            "error_requests": error_requests,
            "success_rate": f"{(successful_requests / total_requests * 100):.2f}%" if total_requests > 0 else "0%",
            "avg_processing_time_ms": round(avg_processing_time, 2),
            "total_data_transferred_bytes": total_data_transferred
        },
        "daily_statistics": daily_stats,
        "usage_limit": TenantService(db).check_usage_limit(current_tenant.tenant_id)
    }

# 新增工具API端点
if TOOLS_AVAILABLE:
    class ToolRequest(BaseModel):
        text: str
        options: Optional[Dict[str, Any]] = None
    
    @app.post("/api/v1/tools/analyze-legal-text", response_model=Dict[str, Any])
    async def analyze_legal_text(
        request: ToolRequest,
        current_tenant: Tenant = Depends(get_current_tenant),
        db: Session = Depends(get_db)
    ):
        """分析法律文本"""
        try:
            # 检查使用限制
            tenant_service = TenantService(db)
            usage_check = tenant_service.check_usage_limit(current_tenant.tenant_id)
            if usage_check["is_limit_exceeded"]:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="已达到使用限制"
                )
            
            result = legal_analyzer.analyze(request.text, request.options or {})
            
            # 记录使用日志
            db.add(UsageLog(
                tenant_id=current_tenant.tenant_id,
                endpoint="/api/v1/tools/analyze-legal-text",
                status_code=200
            ))
            db.commit()
            
            return {
                "result": result,
                "tenant_id": current_tenant.tenant_id
            }
        except Exception as e:
            db.add(UsageLog(
                tenant_id=current_tenant.tenant_id,
                endpoint="/api/v1/tools/analyze-legal-text",
                status_code=500
            ))
            db.commit()
            raise HTTPException(status_code=500, detail=str(e))
    
    @app.post("/api/v1/tools/check-contract", response_model=Dict[str, Any])
    async def check_contract(
        request: ToolRequest,
        current_tenant: Tenant = Depends(get_current_tenant),
        db: Session = Depends(get_db)
    ):
        """检查合同风险"""
        try:
            # 检查使用限制
            tenant_service = TenantService(db)
            usage_check = tenant_service.check_usage_limit(current_tenant.tenant_id)
            if usage_check["is_limit_exceeded"]:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="已达到使用限制"
                )
            
            result = contract_checker.check(request.text, request.options or {})
            
            # 记录使用日志
            db.add(UsageLog(
                tenant_id=current_tenant.tenant_id,
                endpoint="/api/v1/tools/check-contract",
                status_code=200
            ))
            db.commit()
            
            return {
                "result": result,
                "tenant_id": current_tenant.tenant_id
            }
        except Exception as e:
            db.add(UsageLog(
                tenant_id=current_tenant.tenant_id,
                endpoint="/api/v1/tools/check-contract",
                status_code=500
            ))
            db.commit()
            raise HTTPException(status_code=500, detail=str(e))
    
    @app.post("/api/v1/tools/suggest-clauses", response_model=Dict[str, Any])
    async def suggest_clauses(
        request: ToolRequest,
        current_tenant: Tenant = Depends(get_current_tenant),
        db: Session = Depends(get_db)
    ):
        """建议合同条款"""
        try:
            # 检查使用限制
            tenant_service = TenantService(db)
            usage_check = tenant_service.check_usage_limit(current_tenant.tenant_id)
            if usage_check["is_limit_exceeded"]:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="已达到使用限制"
                )
            
            result = clause_suggester.suggest(request.text, request.options or {})
            
            # 记录使用日志
            db.add(UsageLog(
                tenant_id=current_tenant.tenant_id,
                endpoint="/api/v1/tools/suggest-clauses",
                status_code=200
            ))
            db.commit()
            
            return {
                "result": result,
                "tenant_id": current_tenant.tenant_id
            }
        except Exception as e:
            db.add(UsageLog(
                tenant_id=current_tenant.tenant_id,
                endpoint="/api/v1/tools/suggest-clauses",
                status_code=500
            ))
            db.commit()
            raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    uvicorn.run(
        "mcp_app:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )