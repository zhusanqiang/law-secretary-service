# models.py - 多租户平台数据模型
from sqlalchemy import Column, String, Integer, DateTime, Boolean, Text, ForeignKey, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

Base = declarative_base()

class Tenant(Base):
    """租户模型"""
    __tablename__ = "tenants"

    tenant_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(100), nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    api_key = Column(String(64), unique=True, nullable=False, index=True)
    api_secret = Column(String(128), nullable=False)

    # 租户设置
    settings = Column(JSON, default={
        "max_requests_per_day": 1000,
        "max_doc_size_mb": 10,
        "allow_custom_templates": True,
        "default_format": "text"
    })

    # 计费信息
    billing_plan = Column(String(20), default="free")  # free, basic, premium, enterprise
    usage_count = Column(Integer, default=0)
    last_billing_date = Column(DateTime, default=datetime.utcnow)

    # 状态
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 关联关系
    templates = relationship("Template", back_populates="tenant", cascade="all, delete-orphan")
    usage_logs = relationship("UsageLog", back_populates="tenant", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "tenant_id": self.tenant_id,
            "name": self.name,
            "email": self.email,
            "api_key": self.api_key,
            "settings": self.settings,
            "billing_plan": self.billing_plan,
            "usage_count": self.usage_count,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }

class Template(Base):
    """模板模型"""
    __tablename__ = "templates"

    template_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String(36), ForeignKey("tenants.tenant_id"), nullable=False)
    name = Column(String(100), nullable=False)
    description = Column(Text)
    content = Column(Text, nullable=False)

    # 模板分类
    category = Column(String(50), default="custom")  # contract, letter, legal_opinion, custom
    is_public = Column(Boolean, default=False)  # 是否对其他租户可见

    # 元数据
    variables = Column(JSON, default=[])  # 模板变量列表
    tags = Column(JSON, default=[])

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 关联关系
    tenant = relationship("Tenant", back_populates="templates")

    def to_dict(self):
        return {
            "template_id": self.template_id,
            "tenant_id": self.tenant_id,
            "name": self.name,
            "description": self.description,
            "content": self.content,
            "category": self.category,
            "is_public": self.is_public,
            "variables": self.variables,
            "tags": self.tags,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }

class UsageLog(Base):
    """使用日志模型"""
    __tablename__ = "usage_logs"

    log_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String(36), ForeignKey("tenants.tenant_id"), nullable=False)

    # 请求信息
    endpoint = Column(String(100), nullable=False)
    method = Column(String(10), default="POST")
    request_size = Column(Integer, default=0)  # 字节
    response_size = Column(Integer, default=0)  # 字节

    # 处理信息
    status_code = Column(Integer, nullable=False)
    processing_time_ms = Column(Integer, default=0)
    error_message = Column(Text)

    # 元数据
    extra_metadata = Column(JSON, default={})  # 额外的使用数据

    timestamp = Column(DateTime, default=datetime.utcnow, index=True)

    # 关联关系
    tenant = relationship("Tenant", back_populates="usage_logs")

    def to_dict(self):
        return {
            "log_id": self.log_id,
            "tenant_id": self.tenant_id,
            "endpoint": self.endpoint,
            "method": self.method,
            "request_size": self.request_size,
            "response_size": self.response_size,
            "status_code": self.status_code,
            "processing_time_ms": self.processing_time_ms,
            "error_message": self.error_message,
            "metadata": self.extra_metadata,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None
        }

class APICredential(Base):
    """API凭证模型（用于多API密钥支持）"""
    __tablename__ = "api_credentials"

    credential_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String(36), ForeignKey("tenants.tenant_id"), nullable=False)

    # API密钥信息
    name = Column(String(100), nullable=False)  # 密钥名称（如"生产环境"、"测试环境"）
    api_key = Column(String(64), unique=True, nullable=False, index=True)
    api_secret = Column(String(128), nullable=False)

    # 权限和限制
    permissions = Column(JSON, default=["format", "template_read", "template_write"])
    rate_limit = Column(Integer, default=100)  # 每分钟请求限制

    # 状态
    is_active = Column(Boolean, default=True)
    last_used_at = Column(DateTime)
    expires_at = Column(DateTime)  # 可选的过期时间

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "credential_id": self.credential_id,
            "tenant_id": self.tenant_id,
            "name": self.name,
            "api_key": self.api_key,
            "permissions": self.permissions,
            "rate_limit": self.rate_limit,
            "is_active": self.is_active,
            "last_used_at": self.last_used_at.isoformat() if self.last_used_at else None,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }