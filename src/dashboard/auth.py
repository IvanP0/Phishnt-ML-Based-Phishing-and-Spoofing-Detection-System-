import bcrypt

def hash_password(password: str) -> str:

    pass_as_bytes = password.encode()
    hashed = bcrypt.hashpw(pass_as_bytes, bcrypt.gensalt(14))

    return hashed.decode()

def verify_password(password: str, hashed: str) -> bool:
    pass_as_b, hash_as_b = password.encode(), hashed.encode()

    return bcrypt.checkpw(pass_as_b, hash_as_b)

if __name__ == "__main__":
    pw = "mySecurePassword123"
    hashed = hash_password(pw)
    print(f"Hashed: {hashed}")

    print("Correct password:", verify_password(pw, hashed))
    print("Wrong password:", verify_password("wrongPassword", hashed))