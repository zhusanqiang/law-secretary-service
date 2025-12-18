# tenant_service.py - 租户管理服务
from typing import Optional, List, Dict, Any
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import or_
from mcp.models.database import Tenant, APICredential, Template
from mcp.auth.auth import AuthService

class TenantService:
    """租户管理服务"""

    def __init__(self, db: Session):
        self.db = db

    def create(self, name: str, email: str, billing_plan: str = "free",
               settings: Optional[Dict[str, Any]] = None) -> Tenant:
        """创建新租户"""
        # 检查邮箱是否已存在
        existing = self.db.query(Tenant).filter(Tenant.email == email).first()
        if existing:
            raise ValueError(f"邮箱 {email} 已被使用")

        # 生成API密钥
        api_key = AuthService.generate_api_key()
        api_secret = AuthService.generate_api_secret()

        # 创建租户
        tenant = Tenant(
            name=name,
            email=email,
            api_key=api_key,
            api_secret=api_secret,
            billing_plan=billing_plan,
            settings=settings or {}
        )

        self.db.add(tenant)
        self.db.commit()
        self.db.refresh(tenant)

        return tenant

    def get_by_id(self, tenant_id: str) -> Optional[Tenant]:
        """根据ID获取租户"""
        return self.db.query(Tenant).filter(Tenant.tenant_id == tenant_id).first()

    def get_by_email(self, email: str) -> Optional[Tenant]:
        """根据邮箱获取租户"""
        return self.db.query(Tenant).filter(Tenant.email == email).first()

    def get_by_api_key(self, api_key: str) -> Optional[Tenant]:
        """根据API密钥获取租户"""
        return self.db.query(Tenant).filter(Tenant.api_key == api_key).first()

    def update(self, tenant_id: str, **kwargs) -> Optional[Tenant]:
        """更新租户信息"""
        tenant = self.get_by_id(tenant_id)
        if not tenant:
            return None

        # 更新允许的字段
        updatable_fields = ['name', 'email', 'billing_plan', 'settings', 'is_active']
        for field, value in kwargs.items():
            if field in updatable_fields:
                setattr(tenant, field, value)

        tenant.updated_at = datetime.utcnow()

        self.db.commit()
        self.db.refresh(tenant)

        return tenant

    def delete(self, tenant_id: str) -> bool:
        """删除租户（软删除）"""
        tenant = self.get_by_id(tenant_id)
        if not tenant:
            return False

        # 软删除：设置为非活动状态
        tenant.is_active = False
        tenant.updated_at = datetime.utcnow()

        self.db.commit()
        return True

    def list(self, skip: int = 0, limit: int = 100,
             search: Optional[str] = None,
             billing_plan: Optional[str] = None) -> List[Tenant]:
        """获取租户列表"""
        query = self.db.query(Tenant)

        # 搜索过滤
        if search:
            query = query.filter(
                or_(
                    Tenant.name.contains(search),
                    Tenant.email.contains(search)
                )
            )

        # 计划过滤
        if billing_plan:
            query = query.filter(Tenant.billing_plan == billing_plan)

        # 只返回活跃租户
        query = query.filter(Tenant.is_active == True)

        return query.offset(skip).limit(limit).all()

    def update_usage(self, tenant_id: str, increment: int = 1) -> bool:
        """更新使用计数"""
        tenant = self.get_by_id(tenant_id)
        if not tenant:
            return False

        tenant.usage_count += increment
        self.db.commit()
        return True

    def check_usage_limit(self, tenant_id: str) -> Dict[str, Any]:
        """检查使用限制"""
        tenant = self.get_by_id(tenant_id)
        if not tenant:
            raise ValueError("租户不存在")

        max_requests = tenant.settings.get("max_requests_per_day", 1000)
        current_usage = tenant.usage_count
        remaining = max(0, max_requests - current_usage)

        return {
            "tenant_id": tenant_id,
            "max_requests_per_day": max_requests,
            "current_usage": current_usage,
            "remaining_requests": remaining,
            "is_limit_exceeded": current_usage >= max_requests,
            "percentage_used": min(100, (current_usage / max_requests) * 100) if max_requests > 0 else 0
        }

    def regenerate_api_key(self, tenant_id: str) -> Optional[Dict[str, str]]:
        """重新生成API密钥"""
        tenant = self.get_by_id(tenant_id)
        if not tenant:
            return None

        # 生成新密钥
        new_api_key = AuthService.generate_api_key()
        new_api_secret = AuthService.generate_api_secret()

        # 更新数据库
        tenant.api_key = new_api_key
        tenant.api_secret = new_api_secret
        tenant.updated_at = datetime.utcnow()

        self.db.commit()

        return {
            "api_key": new_api_key,
            "api_secret": new_api_secret
        }

    def create_api_credential(self, tenant_id: str, name: str,
                             permissions: List[str] = None,
                             rate_limit: int = 100,
                             expires_at: Optional[datetime] = None) -> APICredential:
        """创建额外的API凭证"""
        tenant = self.get_by_id(tenant_id)
        if not tenant:
            raise ValueError("租户不存在")

        # 生成API密钥
        api_key = AuthService.generate_api_key()
        api_secret = AuthService.generate_api_secret()

        credential = APICredential(
            tenant_id=tenant_id,
            name=name,
            api_key=api_key,
            api_secret=api_secret,
            permissions=permissions or ["format", "template_read"],
            rate_limit=rate_limit,
            expires_at=expires_at
        )

        self.db.add(credential)
        self.db.commit()
        self.db.refresh(credential)

        return credential

    def get_api_credentials(self, tenant_id: str) -> List[APICredential]:
        """获取租户的所有API凭证"""
        return self.db.query(APICredential).filter(
            APICredential.tenant_id == tenant_id,
            APICredential.is_active == True
        ).all()

    def revoke_api_credential(self, credential_id: str) -> bool:
        """撤销API凭证"""
        credential = self.db.query(APICredential).filter(
            APICredential.credential_id == credential_id
        ).first()

        if not credential:
            return False

        credential.is_active = False
        credential.updated_at = datetime.utcnow()
        self.db.commit()

        return True