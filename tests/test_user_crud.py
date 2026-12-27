from sqlalchemy import select

from app.db.database import SessionLocal
from app.models.user import User


def test_user_crud():
    db = SessionLocal()

    try:
        # 1. Create：创建用户
        user = User(
            username="zhangsan",
            email="zhangsan@example.com",
            role="customer"
        )

        db.add(user)
        db.commit()
        db.refresh(user)

        print("创建用户：", user.id, user.username)

        # 2. Read：查询用户
        statement = select(User).where(
            User.username == "zhangsan"
        )

        result = db.execute(statement)
        found_user = result.scalar_one()

        print("查询用户：", found_user.username)

        # 3. Update：修改用户
        found_user.role = "admin"

        db.commit()
        db.refresh(found_user)

        print("修改角色：", found_user.role)

        # 4. Delete：删除用户
        db.delete(found_user)
        db.commit()

        print("删除用户成功")

    finally:
        db.close()