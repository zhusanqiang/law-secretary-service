# doc_generator.py - 生成 Word (.docx) 文档

from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from io import BytesIO
import re

def generate_docx_from_text(content: str, instruction: str = "按文本格式排版") -> BytesIO:
    """
    根据文本内容和指令生成 .docx 文件流

    Args:
        content (str): 要写入文档的原始文本内容。
        instruction (str): 用户指令，例如 "按合同格式排版并生成 Word 文档"。
                           该函数会解析此指令以确定文档类型和应用的样式。

    Returns:
        BytesIO: 包含生成的 .docx 文件的字节流对象，准备用于 FastAPI StreamingResponse。
    """
    # 创建一个新的 Word 文档
    doc = Document()

    # --- 1. 解析指令，确定文档类型 ---
    doc_type = "text" # 默认类型
    if "合同" in instruction or "协议" in instruction:
        doc_type = "contract"
    elif "函件" in instruction or "函" in instruction:
        doc_type = "letter"
    elif "法律意见书" in instruction or "意见书" in instruction:
        doc_type = "legal_opinion"
    # 可以根据需要添加更多类型，例如 "report", "memo" 等
    # elif "报告" in instruction:
    #     doc_type = "report"
    # ...

    # --- 2. 根据文档类型应用样式并添加内容 ---
    if doc_type == "contract":
        # --- 合同样式应用 ---
        # 1. 添加标题 (如果 content 中包含标题，可以尝试提取)
        #    这里是一个简单的示例，假设 content 第一行是标题 (可以根据需要调整)
        lines = content.split('\n', 1) # 最多分割成两部分
        if len(lines) > 0 and lines[0].strip(): # 如果第一行不为空
            title_text = lines[0].strip()
            # 去除可能的 Markdown 标题标记
            title_text = re.sub(r'^#+\s*', '', title_text)
            title_para = doc.add_paragraph()
            title_run = title_para.add_run(title_text)
            title_run.font.name = '黑体'
            title_run._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体') # 设置中文字体
            title_run.font.size = Pt(16) # 三号字体约为 16pt
            title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER # 居中对齐

        # 2. 添加正文内容 (如果有正文部分)
        body_content = lines[1] if len(lines) > 1 else content
        if body_content.strip():
            # 简单地按段落分割并添加
            paragraphs = body_content.split('\n\n') # 假设段落由两个换行符分隔
            for para_text in paragraphs:
                if para_text.strip(): # 忽略空段落
                    p = doc.add_paragraph(para_text.strip())
                    # 应用正文样式：三号仿宋，行间距 1 倍 (约 16pt)
                    for run in p.runs:
                        run.font.name = '仿宋'
                        run._element.rPr.rFonts.set(qn('w:eastAsia'), '仿宋')
                        run.font.size = Pt(16) # 三号字体
                    p.paragraph_format.line_spacing = Pt(16) # 1 倍行间距
                    # 注意：Word 中的 1 倍行间距通常不是精确的字体大小，这里使用字体大小作为近似
                    # 更精确的设置可能需要使用 docx 的 line_spacing_rule 和更复杂的计算


    elif doc_type == "letter":
        # --- 函件样式应用 ---
        # 1. 添加正文内容 (可以按需调整标题、日期、收件人等)
        #    这里暂时只处理正文
        p = doc.add_paragraph(content)
        for run in p.runs:
            run.font.name = '仿宋'
            run._element.rPr.rFonts.set(qn('w:eastAsia'), '仿宋')
            run.font.size = Pt(16) # 三号字体
        p.paragraph_format.line_spacing = Pt(16) # 1 倍行间距


    elif doc_type == "legal_opinion":
        # --- 法律意见书样式应用 ---
        # 1. 添加正文内容 (可以按需调整标题、收件人、引言、结论等)
        #    这里暂时只处理正文
        p = doc.add_paragraph(content)
        for run in p.runs:
            run.font.name = '仿宋'
            run._element.rPr.rFonts.set(qn('w:eastAsia'), '仿宋')
            run.font.size = Pt(16) # 三号字体
        p.paragraph_format.line_spacing = Pt(16) # 1 倍行间距


    else: # 默认文本样式 (text)
        # 添加正文内容
        p = doc.add_paragraph(content)
        # 可以为默认样式也设置一个基础格式，或者留空使用 Word 默认
        # 例如，使用仿宋，12pt 字体
        # for run in p.runs:
        #     run.font.name = '仿宋'
        #     run._element.rPr.rFonts.set(qn('w:eastAsia'), '仿宋')
        #     run.font.size = Pt(12)
        # p.paragraph_format.line_spacing = Pt(12)

    # --- 3. 将文档保存到内存中的 BytesIO 对象 ---
    bio = BytesIO()
    doc.save(bio)
    bio.seek(0) # 重要：将指针重置到文件开头，以便读取
    return bio

# --- 可选：为特定样式创建更详细的辅助函数 ---
# def apply_contract_title_style(paragraph, text):
#     """应用合同标题样式"""
#     run = paragraph.add_run(text)
#     run.font.name = '黑体'
#     run._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
#     run.font.size = Pt(16) # 三号
#     paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER

# def apply_contract_body_style(paragraph, text):
#     """应用合同正文样式"""
#     paragraph.text = text
#     for run in paragraph.runs:
#         run.font.name = '仿宋'
#         run._element.rPr.rFonts.set(qn('w:eastAsia'), '仿宋')
#         run.font.size = Pt(16) # 三号
#     paragraph.paragraph_format.line_spacing = Pt(16) # 1倍行距

# if __name__ == "__main__":
#     # 示例用法 (用于本地测试)
#     sample_content = "=== 合同 ===\n甲方：[待填写]\n乙方：[待填写]\n签订日期：[待填写]\n\n正文内容如下：\n\n第一条 ...\n\n---\n双方签字确认"
#     sample_instruction = "按合同格式排版并生成 Word 文档"
#     doc_stream = generate_docx_from_text(sample_content, sample_instruction)
#     with open("output_sample.docx", "wb") as f:
#         f.write(doc_stream.getvalue())
#     print("Sample .docx file generated: output_sample.docx")
