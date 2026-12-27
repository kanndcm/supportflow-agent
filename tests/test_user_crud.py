
import uuid

from sqlalchemy import select

from app.models.user import User


def test_user_crud(db_session):
    # 生成唯一用户名，避免测试数据冲突
    username = f"zhangsan_{uuid.uuid4().hex[:8]}"

    # 1. Create：创建用户
    user = User(
        username=username,
        email=f"{username}@example.com",
        role="customer",
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    assert user.id is not None
    assert user.username == username

    # 2. Read：查询用户
    statement = select(User).where(
        User.username == username
    )

    result = db_session.execute(statement)
    found_user = result.scalar_one()

    assert found_user.username == username

    # 3. Update：修改用户角色
    found_user.role = "admin"

    db_session.commit()
    db_session.refresh(found_user)

    assert found_user.role == "admin"

    # 4. Delete：删除用户
    db_session.delete(found_user)
    db_session.commit()

    deleted_user = db_session.execute(
        select(User).where(User.username == username)
    ).scalar_one_or_none()

    assert deleted_user is None
