# MCP服务 Docker部署指南

## 概述

本指南介绍如何使用Docker容器化部署法律秘书格式化服务多租户平台（MCP）。

## 快速开始

### 1. 使用Docker Compose（推荐）

#### 开发环境
```bash
# 克隆代码
git clone <repository-url>
cd law_secretary_formatting_service

# 启动开发环境（使用SQLite）
docker-compose -f docker-compose.dev.yml up

# 或者启动开发环境（使用PostgreSQL）
docker-compose -f docker-compose.dev.yml --profile postgres up
```

#### 生产环境
```bash
# 配置环境变量
cp .env.example .env
# 编辑 .env 文件，设置必要的配置

# 启动生产环境
docker-compose up -d

# 初始化数据库
docker-compose exec mcp-app python start_mcp.py --init-db

# 查看日志
docker-compose logs -f
```

### 2. 仅使用Docker

#### 构建镜像
```bash
# 构建Docker镜像
docker build -t law-secretary-mcp:latest .

# 或指定标签
docker build -t law-secretary-mcp:v2.0.0 .
```

#### 运行容器
```bash
# 简单运行（使用SQLite）
docker run -d \
  --name law-secretary-mcp \
  -p 8000:8000 \
  -e JWT_SECRET_KEY=your-secret-key \
  law-secretary-mcp:latest

# 运行并挂载卷
docker run -d \
  --name law-secretary-mcp \
  -p 8000:8000 \
  -v $(pwd)/data:/app/data \
  -v $(pwd)/logs:/app/logs \
  -e DATABASE_URL=sqlite:///./data/mcp_platform.db \
  -e JWT_SECRET_KEY=your-secret-key \
  law-secretary-mcp:latest

# 运行并连接到PostgreSQL
docker run -d \
  --name law-secretary-mcp \
  -p 8000:8000 \
  --network my-network \
  -e DATABASE_URL=postgresql://user:pass@postgres:5432/mcp_db \
  -e JWT_SECRET_KEY=your-secret-key \
  law-secretary-mcp:latest
```

## 配置说明

### 环境变量

创建 `.env` 文件并配置以下变量：

```bash
# 必需配置
JWT_SECRET_KEY=your-super-secret-jwt-key-change-this-in-production

# 数据库配置（二选一）
# SQLite
DATABASE_URL=sqlite:///./data/mcp_platform.db

# PostgreSQL
DATABASE_URL=postgresql://user:password@host:5432/database_name

# 可选配置
DEBUG=false
LOG_LEVEL=info
CORS_ORIGINS=*
```

### 数据卷

建议挂载以下目录：

- `/app/data` - 存储数据库文件
- `/app/logs` - 存储日志文件

## 生产环境部署

### 1. 准备SSL证书

```bash
# 创建SSL目录
mkdir -p nginx/ssl

# 生成自签名证书（仅用于测试）
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout nginx/ssl/key.pem \
  -out nginx/ssl/cert.pem

# 或使用Let's Encrypt获取免费证书
certbot certonly --standalone -d your-domain.com
```

### 2. 配置Nginx

编辑 `nginx/nginx.conf` 文件，更新服务器名称和SSL证书路径：

```nginx
server {
    listen 443 ssl http2;
    server_name your-domain.com;

    ssl_certificate /etc/nginx/ssl/cert.pem;
    ssl_certificate_key /etc/nginx/ssl/key.pem;
    # ...
}
```

### 3. 启动完整服务栈

```bash
# 启动所有服务（包括Nginx）
docker-compose --profile production up -d

# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f mcp-app
```

## 监控和维护

### 健康检查

```bash
# 检查容器健康状态
docker-compose ps

# 查看健康检查日志
docker inspect law-secretary-mcp | grep Health -A 10
```

### 日志管理

```bash
# 查看应用日志
docker-compose logs -f mcp-app

# 查看Nginx日志
docker-compose logs -f nginx

# 查看数据库日志
docker-compose logs -f postgres
```

### 数据备份

#### SQLite备份
```bash
# 备份数据库
docker exec law-secretary-mcp cp /app/data/mcp_platform.db /app/data/backup_$(date +%Y%m%d).db

# 恢复数据库
docker exec law-secretary-mcp cp /app/data/backup_20231201.db /app/data/mcp_platform.db
```

#### PostgreSQL备份
```bash
# 备份数据库
docker exec postgres pg_dump -U mcp_user mcp_db > backup_$(date +%Y%m%d).sql

# 恢复数据库
docker exec -i postgres psql -U mcp_user mcp_db < backup_20231201.sql
```

### 更新部署

```bash
# 拉取最新代码
git pull

# 重新构建镜像
docker-compose build --no-cache

# 停止旧服务
docker-compose down

# 启动新服务
docker-compose up -d

# 运行数据库迁移（如果需要）
docker-compose exec mcp-app python start_mcp.py --init-db
```

## 性能优化

### 1. 资源限制

在 `docker-compose.yml` 中添加资源限制：

```yaml
services:
  mcp-app:
    deploy:
      resources:
        limits:
          cpus: '2'
          memory: 2G
        reservations:
          cpus: '1'
          memory: 1G
```

### 2. 水平扩展

使用Docker Swarm或Kubernetes进行多实例部署：

```bash
# Docker Swarm
docker swarm init
docker stack deploy -c docker-compose.yml mcp

# 使用多个实例
docker-compose up -d --scale mcp-app=3
```

### 3. 缓存优化

配置Redis缓存：

```yaml
environment:
  - REDIS_URL=redis://redis:6379/0
  - CACHE_TYPE=redis
```

## 故障排除

### 常见问题

1. **容器启动失败**
   ```bash
   # 查看详细错误
   docker-compose logs mcp-app

   # 检查配置
   docker-compose config
   ```

2. **数据库连接失败**
   ```bash
   # 检查数据库状态
   docker-compose exec postgres pg_isready

   # 测试连接
   docker-compose exec mcp-app python -c "from mcp.database import engine; print(engine.url)"
   ```

3. **权限问题**
   ```bash
   # 修复文件权限
   sudo chown -R 1000:1000 data logs
   ```

### 性能调试

```bash
# 查看资源使用
docker stats

# 查看容器详细信息
docker inspect law-secretary-mcp

# 进入容器调试
docker exec -it law-secretary-mcp bash
```

## 安全建议

1. **使用强密码**
   - 更改默认的数据库密码
   - 使用强JWT密钥

2. **网络隔离**
   - 使用Docker网络隔离服务
   - 只暴露必要的端口

3. **定期更新**
   - 定期更新基础镜像
   - 更新依赖包

4. **日志监控**
   - 配置日志聚合
   - 设置告警规则

## 更多资源

- [Docker官方文档](https://docs.docker.com/)
- [Docker Compose文档](https://docs.docker.com/compose/)
- [FastAPI Docker部署](https://fastapi.tiangolo.com/deployment/docker/)
- [Nginx配置指南](https://nginx.org/en/docs/)