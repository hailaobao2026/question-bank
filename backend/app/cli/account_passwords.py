from __future__ import annotations

import argparse
import getpass

from sqlalchemy import select

from app.core.security import (
    LOCKED_PASSWORD_HASH,
    generate_strong_password,
    hash_password,
    validate_password_strength,
    verify_password,
)
from app.db.session import SessionLocal
from app.models import User


BUILTIN_ACCOUNTS = ("admin", "manager", "student")
LEGACY_DEFAULT_PASSWORD = "123456"


def initialize_accounts(force: bool) -> int:
    db = SessionLocal()
    generated: list[tuple[str, str]] = []
    try:
        users = db.scalars(select(User).where(User.username.in_(BUILTIN_ACCOUNTS))).all()
        by_username = {user.username: user for user in users}
        missing = [username for username in BUILTIN_ACCOUNTS if username not in by_username]
        if missing:
            raise RuntimeError("缺少内置账号: " + ", ".join(missing))

        for username in BUILTIN_ACCOUNTS:
            user = by_username[username]
            uses_weak_default = verify_password(LEGACY_DEFAULT_PASSWORD, user.password_hash)
            if not force and user.password_hash != LOCKED_PASSWORD_HASH and not uses_weak_default:
                continue
            password = generate_strong_password()
            user.password_hash = hash_password(password)
            generated.append((username, password))

        if not generated:
            print("内置账号已使用非默认密码，未做修改。如需全部重置，请增加 --force。")
            return 0

        db.commit()
        print("以下密码仅显示一次，请立即保存到密码管理器：")
        for username, password in generated:
            print(f"{username}\t{password}")
        return 0
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def set_account_password(username: str) -> int:
    first = getpass.getpass("请输入新密码: ")
    second = getpass.getpass("请再次输入新密码: ")
    if first != second:
        raise ValueError("两次输入的密码不一致")
    validate_password_strength(first, username)

    db = SessionLocal()
    try:
        user = db.scalar(select(User).where(User.username == username))
        if user is None:
            raise RuntimeError("用户不存在")
        user.password_hash = hash_password(first)
        db.commit()
        print(f"账号 {username} 的密码已更新。")
        return 0
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="安全初始化或修改题库账号密码")
    subparsers = parser.add_subparsers(dest="command", required=True)

    initialize_parser = subparsers.add_parser("initialize", help="为弱默认密码或未初始化账号生成随机密码")
    initialize_parser.add_argument("--force", action="store_true", help="强制重置全部内置账号")

    set_parser = subparsers.add_parser("set", help="交互式修改指定账号密码")
    set_parser.add_argument("username")

    args = parser.parse_args()
    if args.command == "initialize":
        return initialize_accounts(args.force)
    return set_account_password(args.username)


if __name__ == "__main__":
    raise SystemExit(main())
