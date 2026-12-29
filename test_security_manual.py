from app.core.security import (
    hash_password,
    verify_password
)


password = "MyPassword123!"

# 生成哈希
hashed = hash_password(password)

print("原始密码：", password)
print("密码哈希：", hashed)

# 验证正确密码
print(
    "正确密码验证：",
    verify_password(password, hashed)
)

# 验证错误密码
print(
    "错误密码验证：",
    verify_password("WrongPassword123!", hashed)
)