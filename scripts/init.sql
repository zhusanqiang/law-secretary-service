-- PostgreSQL初始化脚本
-- 创建数据库和用户（如果不存在）

-- 创建扩展
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- 创建索引优化查询
-- 这些索引将在应用启动时通过SQLAlchemy创建