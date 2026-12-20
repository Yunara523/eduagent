-- 查看有哪些数据库
SELECT datname FROM pg_database WHERE datistemplate = false ORDER BY datname;


-- 查看有哪些数据表
SELECT table_name FROM information_schema.tables
WHERE table_schema = 'public' ORDER BY table_name;

-- 建表
CREATE TABLE demo_basic (
    id    SERIAL PRIMARY KEY,     -- SERIAL = 自增整数（相当于 MySQL 的 AUTO_INCREMENT）
    name  VARCHAR(50),
    score INT
);

-- 表数据的增删改查
-- 增
INSERT INTO demo_basic (name, score) VALUES ('student01', 96);
-- 查
SELECT * FROM demo_basic WHERE name = 'student01' LIMIT 5;
-- 改（务必带 WHERE）
UPDATE demo_basic SET score = 66 WHERE name = 'student01';
-- 删（务必带 WHERE）
DELETE FROM demo_basic WHERE name = 'student01';

--------------------------------------------
-- ============ PostgreSQL 特性实操练习（pg_practice.sql）============
-- 连接：psql -h localhost -p 5433 -U eduagent_user -d eduagent

-- 0) 启用 UUID 扩展（若报权限不足，改用 postgres 超级用户执行这一句）
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- 1) 建练习表：集合 UUID / BOOLEAN / JSONB / CHECK / TIMESTAMPTZ
DROP TABLE IF EXISTS demo_members;
CREATE TABLE demo_members (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    username    VARCHAR(64) NOT NULL UNIQUE,
    role        VARCHAR(16) NOT NULL CHECK (role IN ('student','teacher','admin')),
    is_active   BOOLEAN NOT NULL DEFAULT TRUE,
    profile     JSONB,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2) updated_at 自动更新触发器
-- 定义触发器函数
CREATE OR REPLACE FUNCTION demo_touch_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- 将触发器应用到某个表
CREATE TRIGGER trg_demo_updated_at
BEFORE UPDATE ON demo_members
FOR EACH ROW EXECUTE FUNCTION demo_touch_updated_at();

-- 3) 插入 + RETURNING（拿回自动生成的 UUID）
INSERT INTO demo_members (username, role, profile)
VALUES ('alice', 'student', '{"city":"上海","tags":["java","spring"]}')
RETURNING id, username;

-- 4) JSONB 查询（按 JSON 内部字段过滤）
SELECT username, profile ->> 'city' AS city, profile -> 'tags' AS tags,profile ->> 'tags' AS tags2
FROM demo_members WHERE profile ->> 'city' = '上海';

-- 5) upsert：存在就更新（不会重复插入 alice）
-- upsert：如果数据已经存在，就是update；如果数据不存在，就是insert
INSERT INTO demo_members (username, role)
VALUES ('alice', 'teacher')
ON CONFLICT (username) DO UPDATE SET role = EXCLUDED.role
RETURNING username, role;

INSERT INTO demo_members (username, role)
VALUES ('alice222', 'teacher')
ON CONFLICT (username) DO UPDATE SET role = EXCLUDED.role
RETURNING username, role;

-- 6) CHECK 约束：下面这句会报错（role 非法），可注释掉观察
-- INSERT INTO demo_members (username, role) VALUES ('bob', 'wizard');

-- 7) 触发器验证：更新后 updated_at 自动变化
UPDATE demo_members SET is_active = false WHERE username = 'alice';
SELECT username, is_active, (updated_at > created_at) AS updated_changed
FROM demo_members WHERE username = 'alice';

-- 8) 清理练习表（练完即可删除，不影响项目的 11 张表）
DROP TABLE demo_members;
DROP FUNCTION demo_touch_updated_at();
