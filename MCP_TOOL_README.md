# 法律秘书格式化服务 MCP 工具

## 简介

本工具将法律秘书格式化服务的核心功能封装为符合 Model Context Protocol (MCP) 标准的工具，可供 AI Agent 调用。该工具可以接收 AI 生成的原始输出，对其进行格式化、校验，并生成 Word 文档。

## 功能特性

1. **智能格式识别**: 自动识别输入内容的格式（JSON、Markdown、HTML 或纯文本）
2. **内容提取**: 从各种格式中提取纯文本内容
3. **智能排版**: 根据用户指令对内容进行智能排版
4. **文档生成**: 支持生成 Word (.docx) 文档
5. **多格式输出**: 支持纯文本和 Word 文档两种输出格式

## 工具定义

### 工具名称
`format_legal_document`

### 工具描述
将AI生成的法律相关文本进行格式化、校验并生成Word文档

### 参数说明

| 参数名 | 类型 | 必填 | 描述 |
|--------|------|------|------|
| ai_output | string | 是 | AI生成的原始输出内容 |
| instruction | string | 是 | 用户关于如何格式化文档的指令 |
| output_format | string | 否 | 期望的输出格式，可选"text"或"docx"，默认为"text" |

### 返回值

工具执行后会返回一个包含以下字段的 JSON 对象：

- `success`: 布尔值，表示操作是否成功
- `format`: 字符串，表示输出格式（"text" 或 "docx"）
- `content`: 字符串，格式化后的内容或生成的文档（Base64编码）
- `detected_format`: 字符串，检测到的原始格式
- `message`: 字符串，操作结果消息

## 使用示例

### 1. 格式化为纯文本

```json
{
  "ai_output": "{ \"answer\": \"根据相关法律规定，合同应当遵循平等自愿原则。\" }",
  "instruction": "请整理这份法律意见书",
  "output_format": "text"
}
```

### 2. 生成Word文档

```json
{
  "ai_output": "# 合同\n\n甲方：某公司\n乙方：某个人\n\n## 条款\n\n1. 甲乙双方同意...",
  "instruction": "按合同格式排版并生成 Word 文档",
  "output_format": "docx"
}
```

## 集成方式

### 作为独立MCP服务器运行

```bash
python start_mcp.py --mode mcp
```

### 通过现有Web服务访问

工具也可以通过现有的Web API访问，使用 `/api/v1/format` 端点。

## 技术细节

### 格式识别逻辑

1. **JSON格式**: 内容以 `{` 或 `[` 开头并能被正确解析
2. **Markdown代码块**: 符合 ```code``` 格式的文本
3. **HTML格式**: 包含HTML标签的文本
4. **纯文本**: 不符合以上任何格式的文本

### 文档生成规则

根据[instruction](file://e:\law_secretary_formatting_service\mcp\server.py#L23-L23)参数中的关键词判断文档类型：

- 包含"合同"或"协议"：按合同样式排版
- 包含"函件"或"函"：按函件样式排版
- 包含"法律意见书"或"意见书"：按法律意见书样式排版
- 其他：按默认文本样式排版

每种样式都会应用相应的中文字体和格式设置。

## 依赖项

- Python 3.7+
- python-docx：用于生成Word文档
- FastAPI：用于Web服务（非MCP模式）
- MCP库：用于实现MCP协议

## 注意事项

1. 当输出格式为docx时，返回的内容是Base64编码的Word文档，需要解码后保存为.docx文件
2. 工具会自动处理中文字符和中文字体
3. 工具假定AI输出的内容是有意义的法律相关文本