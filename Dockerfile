# 使用Python 3.11官方镜像作为基础镜像
FROM python:3.9-slim

WORKDIR /app

# 复制requirements.txt并安装依赖
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 安装中文字体支持
RUN apt-get update && \
    apt-get install -y fonts-wqy-zenhei fonts-wqy-microhei && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*

# 复制应用代码
COPY . .

# 创建必要目录
RUN mkdir -p data logs static

# 暴露端口
EXPOSE 8000

# 启动命令
CMD ["python", "start_mcp.py"]