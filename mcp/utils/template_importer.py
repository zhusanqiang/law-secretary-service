# template_importer.py - 默认模板导入工具
from sqlalchemy.orm import Session
from mcp.models.database import Template

def import_default_templates(db: Session, system_tenant_id: str):
    """导入默认模板到系统租户"""

    default_templates = [
        {
            "name": "合同格式",
            "category": "contract",
            "description": "标准合同格式模板",
            "content": """=== 合同 ===
甲方：[待填写]
乙方：[待填写]
签订日期：{{date}}

正文内容如下：

{{content}}

---
双方签字确认""",
            "is_public": True,
            "variables": ["date"],
            "tags": ["合同", "标准", "正式"]
        },
        {
            "name": "函件格式",
            "category": "letter",
            "description": "标准函件格式模板",
            "content": """--- 函件 ---

收件人：[待填写]
发件人：[待填写]
日期：{{date}}

尊敬的 [收件人]：

{{content}}

此致
敬礼！

[发件人/单位]""",
            "is_public": True,
            "variables": ["date"],
            "tags": ["函件", "公函", "正式"]
        },
        {
            "name": "法律意见书格式",
            "category": "legal_opinion",
            "description": "标准法律意见书格式模板",
            "content": """--- 法律意见书 ---

致：[收件人/单位]

引言：
本所接受 [委托人] 的委托，就 [具体事项] 涉及的法律问题，依据相关法律法规，出具本法律意见。

{{content}}

结论与建议：
[待填写]

[律师事务所名称]
{{date}}""",
            "is_public": True,
            "variables": ["date"],
            "tags": ["法律意见书", "意见", "专业"]
        },
        {
            "name": "借款合同",
            "category": "contract",
            "description": "借款合同专用模板",
            "content": """借款合同

甲方（出借人）：{{name}}
乙方（借款人）：[待填写]
签订日期：{{date}}

借款金额：[待填写]
借款利率：[待填写]
借款期限：[待填写]

{{content}}

还款方式：
[待填写]

违约责任：
[待填写]

甲方签字：___________
乙方签字：___________""",
            "is_public": True,
            "variables": ["name", "date"],
            "tags": ["借款", "合同", "金融"]
        },
        {
            "name": "保密协议",
            "category": "contract",
            "description": "保密协议模板",
            "content": """保密协议

甲方：[待填写]
乙方：[待填写]
签订日期：{{date}}

鉴于：
[背景说明]

{{content}}

保密义务：
1. 保密内容
2. 保密期限
3. 违约责任

甲方盖章：___________
乙方盖章：___________""",
            "is_public": True,
            "variables": ["date"],
            "tags": ["保密", "协议", "商业"]
        },
        {
            "name": "律师函",
            "category": "letter",
            "description": "律师函模板",
            "content": """律师函

致：[收件人]

发函单位：[律师事务所名称]
发函律师：{{name}}
发函日期：{{date}}

事由：[事由说明]

{{content}}

特此函告！

[律师事务所名称]
律师：{{name}}
[联系方式]""",
            "is_public": True,
            "variables": ["name", "date"],
            "tags": ["律师函", "法律", "正式"]
        },
        {
            "name": "起诉状",
            "category": "legal_opinion",
            "description": "民事起诉状模板",
            "content": """民事起诉状

原告：[待填写]
被告：[待填写]
案由：[待填写]
起诉日期：{{date}}

诉讼请求：

{{content}}

事实与理由：
[待填写]

此致
[人民法院名称]

具状人：[签字]
[日期]""",
            "is_public": True,
            "variables": ["date"],
            "tags": ["起诉状", "诉讼", "法院"]
        }
    ]

    # 导入模板
    imported_count = 0
    for template_data in default_templates:
        # 检查是否已存在
        existing = db.query(Template).filter(
            Template.tenant_id == system_tenant_id,
            Template.name == template_data["name"]
        ).first()

        if not existing:
            template = Template(
                tenant_id=system_tenant_id,
                **template_data
            )
            db.add(template)
            imported_count += 1

    # 提交到数据库
    db.commit()

    print(f"✓ 导入了 {imported_count} 个默认模板")
    return imported_count