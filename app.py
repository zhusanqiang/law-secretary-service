# app.py - FastAPI 主应用
from fastapi import FastAPI, HTTPException, Form
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from converter import identify_format, extract_content
from templates import TEMPLATES
from doc_generator import generate_docx_from_text # 导入新模块
import json

app = FastAPI(title="Formatting & Generation Service", version="1.0.0")

class FormatRequest(BaseModel):
    ai_output: str
    instruction: str
    # 新增一个可选字段，用于指定输出格式
    output_format: str = "text" # "text" 或 "docx"

@app.post("/format")
async def format_content(request: FormatRequest):
    ai_output = request.ai_output
    instruction = request.instruction
    output_format = request.output_format.lower()

    try:
        # 1. 识别格式
        detected_format = identify_format(ai_output)
        print(f"[DEBUG] 识别到的AI输出格式: {detected_format}")

        # 2. 提取内容
        extracted_content = extract_content(ai_output, detected_format)
        print(f"[DEBUG] 提取后的内容:\n{extracted_content}\n")

        # 3. 解析用户指令，找到匹配的模板 (仅在输出格式为 text 时应用)
        final_output = extracted_content
        template_name = None
        if output_format == "text":
            for key in TEMPLATES:
                if key in instruction:
                    template_name = key
                    break
            
            if template_name:
                print(f"[INFO] 找到模板: {template_name}")
                # 4. 获取模板并填充内容
                template = TEMPLATES[template_name]
                final_output = template.replace("{{content}}", extracted_content)
            else:
                print(f"[INFO] 未找到与指令 '{instruction}' 匹配的文本模板。")
                # 如果没找到模板，直接使用提取后的内容
                template_name = None
        else:
            # 如果输出格式不是 text，我们仍然可以尝试从 extracted_content 中获取信息
            # 例如，doc_generator 可能会解析 extracted_content 来确定标题等
            # 但这里我们暂时直接使用 extracted_content 传给 doc_generator
            # 也可以考虑让 instruction 携带更多结构化信息
            pass

        # 5. 根据 output_format 返回不同结果
        if output_format == "docx":
            # 调用 doc_generator 生成 .docx 文件流
            print(f"[INFO] 开始生成 .docx 文件，指令: {instruction}")
            docx_stream = generate_docx_from_text(final_output, instruction)
            print(f"[INFO] .docx 文件生成完成")
            # 返回文件流，设置正确的媒体类型和下载头
            return StreamingResponse(
                docx_stream,
                media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                headers={"Content-Disposition": "attachment; filename=generated_document.docx"}
            )
        else: # 默认或 "text"
            # 返回原始的 JSON 格式化结果
            return {"formatted_content": final_output, "template_used": template_name}

    except Exception as e:
        # 如果发生任何错误，根据 output_format 返回不同结果
        print(f"[ERROR] 处理过程中发生错误: {e}")
        if output_format == "docx":
            # 对于 docx 请求，如果生成失败，可以返回错误信息或原始内容
            # 这里我们返回一个包含错误信息的简单文本响应，或降级为 text 格式
            # 为了清晰起见，我们返回一个错误 JSON，但这可能不符合 docx 的预期
            # 更好的方式是返回一个错误页面或提示，或者尝试生成一个包含错误信息的 .docx
            # 这里简化处理，返回错误 JSON (这在实际调用时可能需要调整)
            return {"error": str(e), "original_content": ai_output}
        else:
            return {"formatted_content": ai_output, "template_used": None, "error": str(e)}

# Health check endpoint
@app.get("/health")
async def health_check():
    return {"status": "ok"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)