import os
from urllib.parse import urlparse

# =========================
# MYSQL CONNECTION (Railway)
# =========================
url = os.getenv("MYSQL_URL")

if url:
    db = urlparse(url)

    DB_CONFIG = {
        "host": db.hostname,
        "user": db.username,
        "password": db.password,
        "database": db.path[1:],
        "port": db.port,
        "charset": "utf8mb4"
    }
else:
    DB_CONFIG = {
        "host": os.getenv("MYSQLHOST", "127.0.0.1"),
        "user": os.getenv("MYSQLUSER", "root"),
        "password": os.getenv("MYSQLPASSWORD", ""),
        "database": os.getenv("MYSQLDATABASE", "charity"),
        "port": int(os.getenv("MYSQLPORT", 3306)),
        "charset": "utf8mb4"
    }

# =========================
# FLASK CONFIG
# =========================
APP_SECRET_KEY = os.getenv('SECRET_KEY', 'charity_secret_2024_mysql')
APP_HOST = '0.0.0.0'
APP_PORT = int(os.getenv('PORT', 5000))
APP_DEBUG = False