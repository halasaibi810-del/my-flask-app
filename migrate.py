#!/usr/bin/env python3
"""
سكريبت هجرة البيانات من SQLite إلى PlanetScale
شغّله مرة واحدة فقط:
    python3 migrate.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))

from database import create_tables, migrate_from_sqlite

SQLITE_PATH = 'charity.db'   # مسار ملف SQLite القديم

print("="*55)
print("  هجرة البيانات من SQLite ➜ PlanetScale ☁️")
print("="*55)

print("\n1️⃣  إنشاء الجداول في PlanetScale...")
create_tables()

print(f"\n2️⃣  استيراد البيانات من {SQLITE_PATH}...")
if os.path.exists(SQLITE_PATH):
    migrate_from_sqlite(SQLITE_PATH)
else:
    print(f"  ⚠️  ملف {SQLITE_PATH} غير موجود — تخطّي الاستيراد")

print("\n✅ تمت العملية! يمكنك الآن تشغيل التطبيق بـ: python3 app.py")
