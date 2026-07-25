# 智能题库 Python 版（question-bank-py）

将原 question_bank 项目从 Java/Spring Boot 改造为 **Python FastAPI + MySQL + JWT**，工程风格对齐 genai-craft（env 配置、健康检查、Docker Compose、上传目录），前端保留 Vue2 以兼容既有业务页面。

更新时间：2026-07-25

## 目录结构

```text
question-bank-py/
├── doc/                     # 正式技术设计文档
│   ├── 系统架构设计.md
│   ├── 概要设计.md
│   ├── 详细设计.md
│   ├── 数据库设计.md
│   ├── 数据字典.md
│   └── README.md
├── docs/                    # 改造过程与联调说明
├── database/schema.sql
├── backend/                 # FastAPI 后端
├── frontend/                # Vue2 前端
└── docker-compose.yml
```

## 技术栈

| 层 | 技术 |
| --- | --- |
| 后端 | Python 3.11+、FastAPI、SQLAlchemy 2、PyJWT、pymysql、httpx |
| 前端 | Vue2、Vue Router、Vuex、Axios、Element UI（保留） |
| 数据库 | MySQL 8（utf8mb4） |
| 部署 | Docker Compose（mysql + backend + frontend） |
| AI | DeepSeek API（可选） |

## 技术文档

| 文档 | 路径 | 说明 |
| --- | --- | --- |
| 系统架构设计 | [doc/系统架构设计.md](doc/系统架构设计.md) | 总体架构、分层、部署、安全 |
| 概要设计 | [doc/概要设计.md](doc/概要设计.md) | 角色、功能边界、关键流程 |
| 详细设计 | [doc/详细设计.md](doc/详细设计.md) | 服务拆分、接口、状态机、算法 |
| 数据库设计 | [doc/数据库设计.md](doc/数据库设计.md) | 表清单、关系模型、初始化 |
| 数据字典 | [doc/数据字典.md](doc/数据字典.md) | 枚举与字段业务含义 |
| 文档索引 | [doc/README.md](doc/README.md) | 文档导航 |

### 改造与联调文档

| 文档 | 路径 |
| --- | --- |
| 系统设计改造方案 | [docs/系统设计改造方案.md](docs/系统设计改造方案.md) |
| MySQL 联调说明 | [docs/MySQL联调说明.md](docs/MySQL联调说明.md) |
| AI 与冒烟测试说明 | [docs/AI与冒烟测试说明.md](docs/AI与冒烟测试说明.md) |
| 功能覆盖差距检查 | [docs/功能覆盖差距检查报告.md](docs/功能覆盖差距检查报告.md) |
| 三阶段改造验收 | [docs/三阶段改造验收说明.md](docs/三阶段改造验收说明.md) |

## 系统能力概览

### 管理端

- 题库 / 知识点 / 题目 / 试卷管理
- 导入导出、随机组卷、AI 组卷
- 解析视频上传
- 考试任务创建发布关闭报表
- 角色菜单权限租户公告日志看板
- AI 对话 / AI 生成题目

### 考生端

- 章节练习、模拟考试
- 正式考试任务（草稿、交卷、回顾）
- 错题本、智能推荐、成绩统计
- AI 解题与对话（权限开启时）

### 关键增强

- 考试任务 60 秒定时强制交卷
- 解析视频上传与静态访问
- SQLite 冒烟 + MySQL E2E 验证
- 管理端列表接口与 Vue2 页面契约对齐（题库 / 知识点 / 题目 / 试卷 / 考试任务）

## 快速启动（本地）

### 1. 初始化数据库

```bash
mysql -u root -p < database/schema.sql
```

注意：schema.sql 含 DROP DATABASE，Docker init 场景建议容器就绪后手动导入。详见 docs/MySQL联调说明.md。

### 2. 启动后端

```bash
cd backend
python -m venv .venv
.venv\\Scripts\\activate
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload --host 0.0.0.0 --port 8080
```

- 接口文档：http://localhost:8080/docs
- 健康检查：http://localhost:8080/health

### 3. 启动前端

```bash
cd frontend
npm install
npm run serve
```

访问：http://localhost:8081

## Docker 启动

```bash
cp .env.example .env

MYSQL_ROOT_PASSWORD=$(openssl rand -hex 32)
MYSQL_PASSWORD=$(openssl rand -hex 32)
JWT_SECRET=$(openssl rand -hex 48)
TOKEN_ENCRYPTION_KEY=$(openssl rand -hex 48)

sed -i "s/^MYSQL_ROOT_PASSWORD=.*/MYSQL_ROOT_PASSWORD=${MYSQL_ROOT_PASSWORD}/" .env
sed -i "s/^MYSQL_PASSWORD=.*/MYSQL_PASSWORD=${MYSQL_PASSWORD}/" .env
sed -i "s/^JWT_SECRET=.*/JWT_SECRET=${JWT_SECRET}/" .env
sed -i "s/^TOKEN_ENCRYPTION_KEY=.*/TOKEN_ENCRYPTION_KEY=${TOKEN_ENCRYPTION_KEY}/" .env
chmod 600 .env

docker compose up -d --build
docker compose exec backend python -m app.cli.account_passwords initialize
```

最后一条命令会分别生成 `admin`、`manager`、`student` 的随机强密码，并且只显示一次，请立即保存到密码管理器。

Compose 默认使用 `mysql:8.0.45`、`node:18-alpine` 和 `python:3.11-slim` 官方镜像；如果当前网络访问 Docker Hub 不稳定，可通过环境变量切换到公司或本地可访问的镜像仓库：

```bash
export MYSQL_IMAGE=your-registry/mysql:8.0.45
export NODE_IMAGE=your-registry/node:18-alpine
export PYTHON_IMAGE=your-registry/python:3.11-slim
docker compose pull
docker compose up -d --build
```

## 内置账号

| 用户名 | 初始状态 | 角色 |
| --- | --- | --- |
| admin | 未初始化，不可登录 | 超级管理员 |
| manager | 未初始化，不可登录 | 授权管理员 |
| student | 未初始化，不可登录 | 考生 |

系统不再提供公开默认密码。密码策略为 12-128 位，并同时包含大写字母、小写字母、数字和特殊字符。

## 验证

```bash
cd backend
APP_ENV=development SMOKE_TEST=1 python3 -u scripts/smoke_test.py
python3 scripts/mysql_e2e.py
```

近期验证结果：

- SQLite 冒烟：`53/53 PASS`（2026-07-25）
- 前端生产构建：通过（存在包体积推荐警告）
- MySQL E2E：PASS（登录、解析视频、强制交卷）

## 配置说明（backend/.env）

| 变量 | 说明 | 默认示例 |
| --- | --- | --- |
| MYSQL_HOST | 数据库主机 | 127.0.0.1 |
| MYSQL_PORT | 端口 | 3306 |
| MYSQL_USER | 用户 | root |
| MYSQL_ROOT_PASSWORD | MySQL root 密码 | 必填，建议 32 字节随机值 |
| MYSQL_PASSWORD | 业务数据库密码 | 必填，建议 32 字节随机值 |
| MYSQL_DATABASE | 库名 | question_bank |
| JWT_SECRET | JWT 密钥 | 必填，建议至少 48 字节随机值 |
| TOKEN_ENCRYPTION_KEY | Token 加密密钥 | 必填，建议至少 48 字节随机值 |
| DEEPSEEK_API_KEY | AI Key（可选） | 空 |
| UPLOAD_DIR | 上传目录 | ./uploads |
| CORS_ORIGINS | 跨域 | http://localhost:8081 |

## 架构摘要

```text
Vue2 Frontend (:8081)
        |
        v
FastAPI Backend (:8080)
   |            |
   v            v
MySQL 8      uploads/ + DeepSeek(optional)
```

更多细节见 doc/ 下设计文档。

## 密码存储与迁移

新密码使用 PBKDF2-SHA256；历史 Java 账号仍兼容：

```text
md5(question-bank:password)
```

历史 MD5 用户在首次成功登录后自动升级为 PBKDF2。公开默认密码已从初始化数据中删除；已有数据库应执行编号迁移，并运行 `python -m app.cli.account_passwords initialize` 轮换弱默认密码，详见 `database/migrations/README.md`。

## 近期修复（2026-07-25）

修复管理端点击以下菜单报错的问题：

- 题库管理
- 知识点管理
- 题目管理
- 试卷管理
- 考试任务

### 问题原因

1. 前端筛选会传空字符串（如 `bankId=`、`status=`），后端按整型解析时返回 422。
2. 题库列表缺少 `tenantName`、`ownerName`、`manageable` 等前端字段。
3. 题目列表无分页时仍返回分页对象，试卷组卷页期望数组，导致前端处理异常。
4. 试卷列表缺少 `questionIds`，且管理端无法查看停用试卷。
5. 考试任务列表缺少 `assignedCount` / `completedCount`，完成情况列无法正确展示。

### 修复说明

| 范围 | 变更 |
| --- | --- |
| 后端参数解析 | 新增 `empty_to_none` / `parse_optional_int` / `parse_optional_str`，空字符串视为未传 |
| 题库接口 | 补齐租户名、创建人、可管理/授权标记；创建者自动获得 `MANAGE` 权限 |
| 知识点 / 题目 / 试卷 | 支持筛选与正确分页；题目无分页返回数组；试卷返回 `questionIds` |
| 考试任务 | 管理列表返回 `assignedCount`、`completedCount` |
| 前端兼容 | 新增 `frontend/src/utils/list.js`（`asList` / `asPage`），管理页统一兜底列表形态 |
| 错误提示 | Axios 拦截器优先展示后端 `message` / `detail` |

### 关键代码位置

- `backend/app/utils/paging.py`
- `backend/app/api/routes/content.py`
- `backend/app/api/routes/p0.py`
- `backend/app/services/business_services.py`
- `backend/app/services/exam_task_service.py`
- `backend/app/services/bank_access_service.py`
- `frontend/src/utils/list.js`
- `frontend/src/views/admin/QuestionBankManage.vue`
- `frontend/src/views/admin/KnowledgePoints.vue`
- `frontend/src/views/admin/QuestionManage.vue`
- `frontend/src/views/admin/PaperManage.vue`
- `frontend/src/views/admin/ExamTaskManage.vue`
- `frontend/src/api/http.js`

### 上线后建议操作

1. 重启后端服务使接口修复生效。
2. 刷新前端页面，或重新构建/启动前端容器。
3. 用管理员账号逐一点开上述 5 个管理菜单确认列表可正常加载。

## 输出位置

本仓库为 question_bank 的 Python 改造输出；当前工作目录为项目根目录，可直接按上文本地或 Docker 方式启动。
