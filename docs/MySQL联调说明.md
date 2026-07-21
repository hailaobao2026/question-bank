# MySQL 联调与安全初始化说明

更新时间：2026-07-21

## 1. 安全原则

- 项目不再提供 MySQL root 密码、业务用户密码、JWT 密钥或 Token 加密密钥的默认值。
- `admin`、`manager`、`student` 初始化为不可登录状态，不再共享公开密码。
- 密码长度至少 12 位，并同时包含大写字母、小写字母、数字和特殊字符。
- Docker Compose 默认以 `APP_ENV=production` 启动，发现占位密钥、弱数据库密码或通配 CORS 时拒绝启动。

## 2. 生成部署配置

在项目根目录执行：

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
```

`.env` 不应提交到版本库，也不要通过聊天、邮件或日志传播。

## 3. 新环境启动

```bash
docker compose up -d --build
docker compose exec backend python -m app.cli.account_passwords initialize
```

第二条命令会为三个内置账号分别生成随机强密码，并且只显示一次。请立即保存到密码管理器。

## 4. 已有环境升级

先执行增量迁移：

```bash
docker compose exec -T mysql sh -c \
  'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysql -uroot --default-character-set=utf8mb4 question_bank' \
  < database/migrations/003_remove_default_account_passwords.sql

docker compose exec backend python -m app.cli.account_passwords initialize
```

初始化工具能够识别明文意义上的旧默认密码 `123456`，即使它已经在登录时升级为 PBKDF2，也会为该账号重新生成随机密码。

## 5. 轮换已有 MySQL 密码

对于已有数据卷，仅修改 `.env` 不会自动修改 MySQL 内部账号密码。应先使用旧 root 密码登录数据库，执行密码轮换，再更新 `.env`：

```sql
ALTER USER 'root'@'%' IDENTIFIED BY '新生成的ROOT十六进制随机密码';
ALTER USER 'qb'@'%' IDENTIFIED BY '新生成的业务库十六进制随机密码';
FLUSH PRIVILEGES;
```

可先确认实际 Host：

```sql
SELECT User, Host FROM mysql.user WHERE User IN ('root', 'qb');
```

如果查询结果中的 Host 不是 `%`，请按查询结果替换 `ALTER USER` 中的 Host。更新根目录 `.env` 后执行：

```bash
docker compose up -d --force-recreate mysql backend
```

## 6. 单独修改某个应用账号

```bash
docker compose exec backend python -m app.cli.account_passwords set admin
docker compose exec backend python -m app.cli.account_passwords set manager
docker compose exec backend python -m app.cli.account_passwords set student
```

命令采用隐藏输入，并在服务端执行统一强密码校验。
