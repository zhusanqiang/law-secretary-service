# template_service.py - 模板管理服务
from typing import Optional, List, Dict, Any
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from mcp.models.database import Template, Tenant
import json

class TemplateService:
    """模板管理服务"""

    def __init__(self, db: Session):
        self.db = db

    def create(self, tenant_id: str, name: str, content: str,
               category: str = "custom",
               description: str = None,
               is_public: bool = False,
               variables: List[str] = None,
               tags: List[str] = None) -> Template:
        """创建新模板"""
        template = Template(
            tenant_id=tenant_id,
            name=name,
            content=content,
            category=category,
            description=description,
            is_public=is_public,
            variables=variables or [],
            tags=tags or []
        )

        self.db.add(template)
        self.db.commit()
        self.db.refresh(template)

        return template

    def get_by_id(self, template_id: str, tenant_id: str = None) -> Optional[Template]:
        """根据ID获取模板"""
        query = self.db.query(Template).filter(Template.template_id == template_id)

        # 如果指定了租户ID，检查权限
        if tenant_id:
            query = query.filter(
                or_(
                    Template.tenant_id == tenant_id,  # 自己的模板
                    Template.is_public == True  # 公开模板
                )
            )

        return query.first()

    def get_by_name(self, tenant_id: str, name: str) -> Optional[Template]:
        """根据名称获取租户的模板"""
        return self.db.query(Template).filter(
            Template.tenant_id == tenant_id,
            Template.name == name
        ).first()

    def list(self, tenant_id: str = None,
             category: str = None,
             is_public: bool = None,
             search: str = None,
             tags: List[str] = None,
             skip: int = 0,
             limit: int = 100) -> List[Template]:
        """获取模板列表"""
        query = self.db.query(Template)

        # 租户过滤
        if tenant_id:
            query = query.filter(
                or_(
                    Template.tenant_id == tenant_id,
                    and_(Template.is_public == True, Template.tenant_id != tenant_id)
                )
            )
        elif is_public is not None:
            query = query.filter(Template.is_public == is_public)

        # 分类过滤
        if category:
            query = query.filter(Template.category == category)

        # 搜索过滤
        if search:
            query = query.filter(
                or_(
                    Template.name.contains(search),
                    Template.description.contains(search),
                    Template.content.contains(search)
                )
            )

        # 标签过滤
        if tags:
            # 这里使用JSON contains查询，具体语法可能因数据库而异
            for tag in tags:
                query = query.filter(Template.tags.contains([tag]))

        return query.offset(skip).limit(limit).all()

    def update(self, template_id: str, tenant_id: str, **kwargs) -> Optional[Template]:
        """更新模板"""
        template = self.get_by_id(template_id, tenant_id)
        if not template:
            return None

        # 只有模板所有者可以更新
        if template.tenant_id != tenant_id:
            return None

        # 更新允许的字段
        updatable_fields = ['name', 'content', 'category', 'description', 'is_public', 'variables', 'tags']
        for field, value in kwargs.items():
            if field in updatable_fields:
                setattr(template, field, value)

        template.updated_at = datetime.utcnow()

        self.db.commit()
        self.db.refresh(template)

        return template

    def delete(self, template_id: str, tenant_id: str) -> bool:
        """删除模板"""
        template = self.get_by_id(template_id, tenant_id)
        if not template:
            return False

        # 只有模板所有者可以删除
        if template.tenant_id != tenant_id:
            return False

        self.db.delete(template)
        self.db.commit()

        return True

    def get_categories(self, tenant_id: str = None) -> List[Dict[str, Any]]:
        """获取所有模板分类"""
        query = self.db.query(Template.category).distinct()

        if tenant_id:
            query = query.filter(
                or_(
                    Template.tenant_id == tenant_id,
                    Template.is_public == True
                )
            )

        categories = []
        for category, in query.all():
            count = self.db.query(Template).filter(Template.category == category).count()
            categories.append({
                "name": category,
                "count": count,
                "display_name": self._get_category_display_name(category)
            })

        return categories

    def get_public_templates(self, skip: int = 0, limit: int = 100) -> List[Template]:
        """获取公开模板"""
        return self.db.query(Template).filter(
            Template.is_public == True
        ).offset(skip).limit(limit).all()

    def duplicate(self, template_id: str, tenant_id: str, new_name: str = None) -> Optional[Template]:
        """复制模板到租户"""
        original = self.get_by_id(template_id)
        if not original:
            return None

        # 检查是否可以复制（公开模板或自己的模板）
        if not original.is_public and original.tenant_id != tenant_id:
            return None

        # 创建副本
        template = Template(
            tenant_id=tenant_id,
            name=new_name or f"{original.name} - 副本",
            content=original.content,
            category=original.category,
            description=original.description,
            is_public=False,  # 副本默认为私有
            variables=original.variables.copy(),
            tags=original.tags.copy()
        )

        self.db.add(template)
        self.db.commit()
        self.db.refresh(template)

        return template

    def validate_template(self, content: str) -> Dict[str, Any]:
        """验证模板内容"""
        errors = []
        warnings = []

        # 检查是否有占位符
        if "{{content}}" not in content:
            errors.append("模板必须包含 {{content}} 占位符")

        # 检查语法（简单的检查）
        if content.count("{{") != content.count("}}"):
            errors.append("模板中的占位符语法错误：括号不匹配")

        # 检查特殊占位符
        special_placeholders = ["{{title}}", "{{date}}", "{{name}}", "{{address}}"]
        found_placeholders = []
        for placeholder in special_placeholders:
            if placeholder in content:
                found_placeholders.append(placeholder)

        if found_placeholders:
            warnings.append(f"发现特殊占位符: {', '.join(found_placeholders)}")

        # 提取所有占位符
        import re
        placeholders = re.findall(r'\{\{(\w+)\}\}', content)
        unique_placeholders = list(set(placeholders))

        return {
            "is_valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings,
            "placeholders": unique_placeholders
        }

    def get_template_usage_count(self, template_id: str) -> int:
        """获取模板使用次数（从使用日志中统计）"""
        # 这里需要连接usage_logs表并统计
        # 暂时返回0
        return 0

    def _get_category_display_name(self, category: str) -> str:
        """获取分类显示名称"""
        category_names = {
            "contract": "合同",
            "letter": "函件",
            "legal_opinion": "法律意见书",
            "custom": "自定义",
            "report": "报告",
            "memo": "备忘录"
        }
        return category_names.get(category, category)