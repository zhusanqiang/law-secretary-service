# auth.py - 认证和授权模块
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import os
import hashlib
import secrets
import jwt
from fastapi import HTTPException, Security, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from mcp.models.database import Tenant, APICredential
from mcp.database import get_db

# 配置
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", secrets.token_urlsafe(32))
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_HOURS = 24

security = HTTPBearer()

class AuthService:
    """认证服务"""

    @staticmethod
    def generate_api_key() -> str:
        """生成API密钥"""
        return f"mcp_{secrets.token_urlsafe(32)}"

    @staticmethod
    def generate_api_secret() -> str:
        """生成API密钥对应的密钥"""
        return secrets.token_urlsafe(48)

    @staticmethod
    def hash_password(password: str) -> str:
        """哈希密码"""
        return hashlib.sha256(password.encode()).hexdigest()

    @staticmethod
    def verify_password(password: str, hashed: str) -> bool:
        """验证密码"""
        return hashlib.sha256(password.encode()).hexdigest() == hashed

    @staticmethod
    def create_jwt_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
        """创建JWT令牌"""
        to_encode = data.copy()
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(hours=JWT_EXPIRE_HOURS)

        to_encode.update({"exp": expire})
        encoded_jwt = jwt.encode(to_encode, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
        return encoded_jwt

    @staticmethod
    def verify_jwt_token(token: str) -> Optional[Dict[str, Any]]:
        """验证JWT令牌"""
        try:
            payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
            return payload
        except jwt.PyJWTError:
            return None

class TenantAuth:
    """租户认证"""

    @staticmethod
    def authenticate_tenant(db: Session, api_key: str, api_secret: str) -> Optional[Tenant]:
        """验证租户API密钥"""
        # 首先尝试主API密钥
        tenant = db.query(Tenant).filter(
            Tenant.api_key == api_key,
            Tenant.api_secret == api_secret,
            Tenant.is_active == True
        ).first()

        # 如果主密钥无效，尝试辅助API密钥
        if not tenant:
            credential = db.query(APICredential).filter(
                APICredential.api_key == api_key,
                APICredential.api_secret == api_secret,
                APICredential.is_active == True
            ).first()
            if credential:
                # 检查是否过期
                if credential.expires_at and credential.expires_at < datetime.utcnow():
                    return None
                tenant = credential.tenant
                # 更新最后使用时间
                credential.last_used_at = datetime.utcnow()
                db.commit()

        return tenant

    @staticmethod
    def get_tenant_by_api_key(db: Session, api_key: str) -> Optional[Tenant]:
        """通过API密钥获取租户"""
        # 尝试主API密钥
        tenant = db.query(Tenant).filter(
            Tenant.api_key == api_key,
            Tenant.is_active == True
        ).first()

        # 尝试辅助API密钥
        if not tenant:
            credential = db.query(APICredential).filter(
                APICredential.api_key == api_key,
                APICredential.is_active == True
            ).first()
            if credential:
                tenant = credential.tenant

        return tenant

# 依赖注入
async def get_current_tenant(
    credentials: HTTPAuthorizationCredentials = Security(security),
    db: Session = Depends(get_db)
) -> Tenant:
    """获取当前认证的租户"""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="无效的认证凭据",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        # 验证JWT令牌
        payload = AuthService.verify_jwt_token(credentials.credentials)
        if payload is None:
            raise credentials_exception

        tenant_id: str = payload.get("sub")
        if tenant_id is None:
            raise credentials_exception
    except jwt.PyJWTError:
        raise credentials_exception

    # 获取租户信息
    tenant = db.query(Tenant).filter(Tenant.tenant_id == tenant_id).first()
    if tenant is None:
        raise credentials_exception

    if not tenant.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="租户已被禁用"
        )

    return tenant

# API密钥认证
async def authenticate_api_key(
    api_key: str,
    api_secret: str,
    db: Session = Depends(get_db)
) -> Tenant:
    """通过API密钥和密钥进行认证"""
    tenant = TenantAuth.authenticate_tenant(db, api_key, api_secret)
    if not tenant:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="无效的API密钥"
        )
    return tenant

# 权限检查
def require_permission(permission: str):
    """权限检查装饰器"""
    def permission_checker(current_tenant: Tenant = Depends(get_current_tenant)):
        # 这里可以根据租户的设置检查权限
        # 暂时返回，因为所有租户都有基本权限
        return current_tenant
    return permission_checker

# 速率限制
class RateLimiter:
    """简单的内存速率限制器"""

    def __init__(self):
        self.requests = {}  # {tenant_id: [(timestamp, count)]}

    def is_allowed(self, tenant_id: str, limit: int, window: int = 60) -> bool:
        """检查是否允许请求"""
        now = datetime.utcnow().timestamp()

        # 清理过期的请求记录
        if tenant_id in self.requests:
            self.requests[tenant_id] = [
                (ts, count) for ts, count in self.requests[tenant_id]
                if now - ts < window
            ]
        else:
            self.requests[tenant_id] = []

        # 计算当前窗口内的请求数
        current_count = sum(count for _, count in self.requests[tenant_id])

        if current_count >= limit:
            return False

        # 记录新请求
        self.requests[tenant_id].append((now, 1))
        return True

# 全局速率限制器实例
rate_limiter = RateLimiter()