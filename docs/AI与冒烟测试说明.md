# AI 对话 / 生题 / 冒烟测试说明

更新时间：2026-07-21

## 1. 本轮新增

### AI 对话
- `GET /api/ai-chat/sessions`
- `POST /api/ai-chat/sessions`
- `DELETE /api/ai-chat/sessions/{id}`
- `GET /api/ai-chat/sessions/{id}/messages`
- `POST /api/ai-chat/messages`
- `POST /api/ai-chat/messages/stream`（SSE，事件兼容现有 Vue）

SSE 事件类型：
- `session` / `user` / `localContext` / `reasoning` / `content` / `done` / `error`

`sourceType` 支持：
- `LOCAL`：仅本地题库检索
- `AI`：大模型
- `MIXED`：本地资料 + 大模型

### AI 生成题目入库
- `POST /api/questions/generate-ai`
- 解析 AI JSON 后直接写入题库（含选项）
- 未配置 `DEEPSEEK_API_KEY` 时返回业务错误，不 500

### 兼容修复
- AI 解题返回字段增加 `answer`
- AI 成绩分析返回字段增加 `analysis`
- 路由顺序调整，避免 `/api/questions/{id}` 吃掉 `import-template`
- SQLite 冒烟兼容：主键 variant、去掉 MySQL `rand()`

## 2. 新增文件
- `backend/app/services/ai_chat_service.py`
- `backend/app/services/ai_generate_service.py`
- `backend/app/api/routes/ai_chat.py`
- `backend/scripts/smoke_test.py`
- `backend/scripts/mini_smoke.py`

## 3. 冒烟结果

环境：本机无 MySQL / Docker，使用内存 SQLite + FastAPI TestClient。

命令：

```bash
cd D:\tmp\question-bank-py\backend
set SMOKE_TEST=1
python scripts\smoke_test.py
```

历史结果：

```text
total=40 pass=40 fail=0
```

覆盖：
- 登录
- 题库/知识点/题目/试卷/公告/系统管理
- 练习/考试
- 组卷/导入模板
- 评论
- 考试任务
- AI 会话/本地消息/SSE
- AI 生题无 key 失败保护
- 错题/推荐/统计

## 4. 真机联调提醒

1. 导入 MySQL：`database/schema.sql`
2. 配置 `backend/.env` 中 MySQL 与可选 `DEEPSEEK_API_KEY`
3. 启动：

```bash
cd D:\tmp\question-bank-py\backend
uvicorn app.main:app --reload --port 8080
```

4. 前端：

```bash
cd D:\tmp\question-bank-py\frontend
npm install
npm run serve
```

说明：AI 真实流式输出与 AI 生题依赖可用 DeepSeek Key；本地模式可无 key 验证对话页。


## 解析视频上传 / 强制交卷 / 真实 MySQL 联调（新增）

### 解析视频上传
- 接口：POST /api/questions/analysis-video
- 权限：QUESTION
- 校验：MP4/WebM、<=20MB、时长<=10分钟、分辨率<=1920x1080、文件头签名校验
- 存储：uploads/question-analysis/
- 返回：url/size/contentType/durationSeconds/width/height
- 访问：GET /api/public/media/question-analysis/{file}

### 考试任务定时强制交卷
- 启动后后台线程每 60 秒扫描（pp.services.exam_task_scheduler）
- 规则：
  - 已发布任务到期：关闭任务并强制交卷未提交记录
  - 进行中记录超时：deadline = min(start + paper.durationMinutes, task.endTime)
- 强制交卷：按草稿答案判分，orced_submit=1

### 冒烟结果
- SQLite 冒烟：python backend/scripts/smoke_test.py -> **52/52 PASS**（2026-07-21）
- 真实 MySQL 端到端：python backend/scripts/mysql_e2e.py -> **PASS**
  - 覆盖：登录、题库、解析视频上传/静态访问、考试任务创建发布开始草稿、超时强制交卷

### MySQL 启动注意
1. 本机可用 WSL Docker 启动：
   - 数据库密码不再提供固定示例，请使用 `openssl rand -hex 32` 生成并写入根目录 `.env`。
2. database/schema.sql 含 DROP/CREATE DATABASE，容器 docker-entrypoint-initdb.d 直接挂载可能清空库；建议容器就绪后手动导入：
   - docker exec -i question-bank-mysql mysql -uroot -p... < database/schema.sql
3. 内置账号：admin/manager/student 默认不可登录，执行 `docker compose exec backend python -m app.cli.account_passwords initialize` 后获取一次性随机密码。

### 安全与运行补充

- AI SSE 使用后台生产线程和队列逐事件返回，不再等待完整响应后一次性输出。
- 新密码使用 PBKDF2-SHA256，历史 MD5 用户登录后自动升级。
- 生产环境不得开启 `SMOKE_TEST=1`；该开关仅用于跳过伪视频文件的 ffprobe 检查。

