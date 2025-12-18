# database_config.py - 数据库配置
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool
from mcp.models.database import Base
import os

# 数据库配置
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./mcp_platform.db")

# 创建数据库引擎
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {},
    poolclass=StaticPool if "sqlite" in DATABASE_URL else None,
    echo=True if os.getenv("DEBUG") == "true" else False
)

# 创建会话工厂
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db() -> Session:
    """获取数据库会话"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    """初始化数据库"""
    # 创建所有表
    Base.metadata.create_all(bind=engine)

    # 创建默认系统租户
    from mcp.tenant.service import TenantService
    db = SessionLocal()
    try:
        tenant_service = TenantService(db)

        # 检查是否已有系统租户
        system_tenant = tenant_service.get_by_email("system@mcp.local")
        if not system_tenant:
            # 创建系统租户，用于存储默认模板
            system_tenant = tenant_service.create(
                name="System",
                email="system@mcp.local",
                billing_plan="enterprise",
                settings={
                    "max_requests_per_day": 999999,
                    "max_doc_size_mb": 100,
                    "allow_custom_templates": True,
                    "is_system": True
                }
            )

            # 导入默认模板到系统租户
            from mcp.utils.template_importer import import_default_templates
            import_default_templates(db, system_tenant.tenant_id)

            print(f"✓ 创建系统租户: {system_tenant.tenant_id}")
    finally:
        db.close()

# 依赖注入函数
def get_tenant_db():
    """获取租户数据库会话"""
    return get_db()