# Нууц үгийг шифрлэх (hash) ба шалгах.
# scrypt арга: нууц үгийг буцааж тайлах боломжгүй, зөвхөн "таарч байна уу" гэдгийг шалгана.

import hashlib
import hmac
import os

N, R, P = 2 ** 14, 8, 1


def hash_password(password):
    salt = os.urandom(16)  # Нууц үг бүрт санамсаргүй "давс" нэмнэ
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=N, r=R, p=P, dklen=32)
    return f"scrypt${N}${R}${P}${salt.hex()}${digest.hex()}"


def verify_password(password, stored):
    try:
        _, n, r, p, salt, digest = stored.split("$")
        check = hashlib.scrypt(password.encode("utf-8"), salt=bytes.fromhex(salt),
                               n=int(n), r=int(r), p=int(p), dklen=32)
        return hmac.compare_digest(check.hex(), digest)
    except (ValueError, AttributeError):
        return False


# Нэвтрэх нэр олдоогүй үед ч ижил хугацаа зарцуулахад хэрэглэнэ
DUMMY_HASH = hash_password("dummy-password-for-timing")
