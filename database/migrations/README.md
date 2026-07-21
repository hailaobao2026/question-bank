# 数据库增量迁移

`schema.sql` 仅用于首次初始化或演示环境重建。已有数据库必须按编号依次执行本目录中的增量脚本，不要重新执行 `schema.sql`。

执行示例：

```bash
mysql -u root -p question_bank < database/migrations/001_hardening.sql
```

执行外键迁移前，应先清理历史孤儿数据和重复的 `paper_question`、`question_option` 数据。

如果旧版 Docker 初始化后页面出现 `é¦–é¡µ`、`ç®¡ç†å‘˜` 一类乱码，执行：

```bash
docker compose exec -T mysql sh -c \
  'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysql -uroot --default-character-set=utf8mb4 question_bank' \
  < database/migrations/002_fix_seed_mojibake.sql
docker compose restart backend frontend
```

`002_fix_seed_mojibake.sql` 按稳定 ID、编码和用户名重写系统种子中文，可重复执行，不会删除业务数据。

移除旧默认账号密码：

```bash
docker compose exec -T mysql sh -c \
  'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysql -uroot --default-character-set=utf8mb4 question_bank' \
  < database/migrations/003_remove_default_account_passwords.sql
docker compose exec backend python -m app.cli.account_passwords initialize
```

初始化命令会识别未初始化账号和仍可使用旧默认密码登录的账号，为每个账号生成不同的随机强密码。
