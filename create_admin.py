# =====================================================
# Админ нэмэх (эсвэл нууц үгийг нь солих)
# Ажиллуулах: терминалд  python3 create_admin.py
# Нууц үг дэлгэцэнд харагдахгүй, кодонд хадгалагдахгүй.
# =====================================================

import getpass
import re
import urllib.error

from config import supabase
from passwords import hash_password


def main():
    username = input("Нэвтрэх нэр: ").strip()
    if not re.fullmatch(r"[A-Za-z0-9_.-]{3,32}", username):
        raise SystemExit("Нэвтрэх нэр 3-32 тэмдэгт, зөвхөн латин үсэг, тоо, _ . - байна.")

    password = getpass.getpass("Нууц үг (дор хаяж 10 тэмдэгт): ")
    if len(password) < 10:
        raise SystemExit("Нууц үг хэт богино байна.")
    if getpass.getpass("Нууц үгээ давтана уу: ") != password:
        raise SystemExit("Нууц үг таарсангүй.")

    try:
        # Ийм нэртэй админ байвал нууц үгийг нь шинэчилнэ
        supabase("POST", "admins?on_conflict=username",
                 body={"username": username, "password_hash": hash_password(password)},
                 secret=True, prefer="resolution=merge-duplicates,return=minimal")
    except urllib.error.HTTPError as error:
        raise SystemExit(f"Supabase алдаа ({error.code}): {error.read().decode()[:300]}\n"
                         "supabase_admins.sql файлыг SQL Editor дээр ажиллуулсан эсэхээ шалгана уу.")
    print(f"✅ '{username}' админ хадгалагдлаа.")


if __name__ == "__main__":
    main()
