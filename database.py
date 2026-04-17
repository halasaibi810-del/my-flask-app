# ============================================================
#  CHARITY APP — طبقة قاعدة البيانات MySQL
# ============================================================
import pymysql
import pymysql.cursors
from config import DB_CONFIG


def get_db():
    """إنشاء اتصال بـ Railway MySQL"""
    conn = pymysql.connect(
        host=DB_CONFIG['host'],
        port=int(DB_CONFIG.get('port', 3306)),
        user=DB_CONFIG['user'],
        password=DB_CONFIG['password'],
        database=DB_CONFIG['database'],
        charset=DB_CONFIG['charset'],
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=False
    )
    return conn

def query(sql, params=None, fetchone=False, fetchall=False, commit=False):
    """
    دالة مساعدة تنفّذ استعلام وتُرجع النتيجة.
    تُغلق الاتصال تلقائياً.
    """
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params or ())
            if commit:
                conn.commit()
                return cur.lastrowid
            if fetchone:
                return cur.fetchone()
            if fetchall:
                return cur.fetchall()
    finally:
        conn.close()


def create_tables():
    """
    إنشاء كل جداول قاعدة البيانات إذا لم تكن موجودة.
    يُشغَّل مرة واحدة عند بدء التطبيق.
    """
    conn = get_db()
    cur = conn.cursor()

    statements = [
        # 1. المستفيدون
        """CREATE TABLE IF NOT EXISTS beneficiaries (
            id                  INT AUTO_INCREMENT PRIMARY KEY,
            name                VARCHAR(100) NOT NULL,
            surname             VARCHAR(100) NOT NULL,
            phone               VARCHAR(30),
            birth_date          DATE,
            birth_place         VARCHAR(100),
            id_number           VARCHAR(50),
            id_issue_date       VARCHAR(20),
            registration_number INT,
            category            VARCHAR(80) NOT NULL,
            spouse_name         VARCHAR(100),
            spouse_surname      VARCHAR(100),
            address             TEXT,
            monthly_income      DECIMAL(10,2),
            solame_tan9ite      INT,
            damage_score        INT,
            notes               TEXT
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",

        # 2. الأطفال
        """CREATE TABLE IF NOT EXISTS children (
            id              INT AUTO_INCREMENT PRIMARY KEY,
            beneficiary_id  INT,
            name            VARCHAR(100),
            surname         VARCHAR(100),
            gender          VARCHAR(10),
            birth_date      DATE,
            level           VARCHAR(50),
            notes           TEXT
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",

        # 3. مساعدات الغذاء
        """CREATE TABLE IF NOT EXISTS food_aid (
            id              INT AUTO_INCREMENT PRIMARY KEY,
            beneficiary_id  INT NOT NULL,
            month           VARCHAR(2) NOT NULL,
            day             INT NOT NULL,
            year            INT NOT NULL,
            notes           TEXT
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",

        # 4. المساعدات المالية
        """CREATE TABLE IF NOT EXISTS financial_aid (
            id              INT AUTO_INCREMENT PRIMARY KEY,
            beneficiary_id  INT NOT NULL,
            month           VARCHAR(2) NOT NULL,
            amount          DECIMAL(10,2) NOT NULL,
            day             INT,
            year            INT NOT NULL,
            notes           TEXT
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",

        # 5. الملابس
        """CREATE TABLE IF NOT EXISTS clothes (
            id              INT AUTO_INCREMENT PRIMARY KEY,
            beneficiary_id  INT,
            clothes_type    VARCHAR(80),
            amount          INT,
            year            INT,
            total_amount    INT,
            month           VARCHAR(2) NOT NULL,
            day             INT
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",

        # 6. الأثاث
        """CREATE TABLE IF NOT EXISTS furniture_aid (
            id              INT AUTO_INCREMENT PRIMARY KEY,
            beneficiary_id  INT NOT NULL,
            month           VARCHAR(2) NOT NULL,
            day             INT NOT NULL,
            year            INT NOT NULL,
            furniture_type  VARCHAR(100) NOT NULL,
            `condition`     ENUM('جديد','قديم'),
            amount          DECIMAL(10,2) DEFAULT 0
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",

        # 7. المحسنون المتكفلون
        """CREATE TABLE IF NOT EXISTS sponsors (
            id               INT AUTO_INCREMENT PRIMARY KEY,
            full_name        VARCHAR(150) NOT NULL,
            phone            VARCHAR(30),
            address          TEXT,
            family_sponsored VARCHAR(150),
            amount           DECIMAL(10,2),
            activity_level   VARCHAR(30) DEFAULT 'نشط'
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",

        # 8. المحسنون العامون
        """CREATE TABLE IF NOT EXISTS benefactors (
            id             INT AUTO_INCREMENT PRIMARY KEY,
            full_name      VARCHAR(150) NOT NULL,
            phone          VARCHAR(30),
            address        TEXT,
            activity_level VARCHAR(30)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",

        # 9. التبرعات
        """CREATE TABLE IF NOT EXISTS donations (
            id            INT AUTO_INCREMENT PRIMARY KEY,
            benefactor_id INT,
            amount        DECIMAL(10,2),
            date          DATETIME DEFAULT CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",

        # 10. المتطوعون
        """CREATE TABLE IF NOT EXISTS volunteers (
            id             INT AUTO_INCREMENT PRIMARY KEY,
            full_name      VARCHAR(150) NOT NULL,
            phone          VARCHAR(30),
            address        TEXT,
            activity_level VARCHAR(30),
            task           VARCHAR(200)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",

        # 11. المحسنون المشتركون (بطاقة)
        """CREATE TABLE IF NOT EXISTS member_sponsors (
            id          INT AUTO_INCREMENT PRIMARY KEY,
            full_name   VARCHAR(150) NOT NULL,
            leader_name VARCHAR(150),
            join_date   DATE,
            amount      DECIMAL(10,2)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",

        # 12. دفعات البطاقة
        """CREATE TABLE IF NOT EXISTS member_payments (
            id           INT AUTO_INCREMENT PRIMARY KEY,
            sponsor_id   INT,
            month_index  INT,
            payment_day  INT,
            year         INT
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",

        # 13. مخزن المعدات الطبية
        """CREATE TABLE IF NOT EXISTS medical_inventory (
            id            INT AUTO_INCREMENT PRIMARY KEY,
            code          VARCHAR(30) UNIQUE NOT NULL,
            item_name     VARCHAR(150) NOT NULL,
            purchase_date DATE,
            description   TEXT,
            month         VARCHAR(2),
            year          INT,
            is_available  TINYINT(1) DEFAULT 1,
            is_active     TINYINT(1) DEFAULT 1
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",

        # 14. الإعارات الطبية
        """CREATE TABLE IF NOT EXISTS medical_loans (
            id                   INT AUTO_INCREMENT PRIMARY KEY,
            beneficiary_name     VARCHAR(150) NOT NULL,
            national_id          VARCHAR(50)  NOT NULL,
            phone_number         VARCHAR(30)  NOT NULL,
            item_code            VARCHAR(30)  NOT NULL,
            loan_date            DATE,
            month                VARCHAR(2),
            expected_return_date DATE,
            year                 INT,
            note                 TEXT,
            return_date          DATE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",

        # 15. المشاريع المنتجة
        """CREATE TABLE IF NOT EXISTS productive_projects (
            id           INT AUTO_INCREMENT PRIMARY KEY,
            project_name VARCHAR(200) NOT NULL,
            project_type VARCHAR(100),
            budget       DECIMAL(12,2) DEFAULT 0,
            start_date   DATE,
            year         INT,
            month        VARCHAR(2),
            status       VARCHAR(50) DEFAULT 'قيد التنفيذ',
            notes        TEXT
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",

        # 16. عائلات المشاريع
        """CREATE TABLE IF NOT EXISTS project_families (
            id               INT AUTO_INCREMENT PRIMARY KEY,
            project_id       INT,
            full_name        VARCHAR(150) NOT NULL,
            phone            VARCHAR(30),
            address          TEXT,
            activity_type    VARCHAR(100),
            allocated_budget DECIMAL(10,2),
            month            VARCHAR(2)  NOT NULL,
            year             INT         NOT NULL,
            notes            TEXT
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",

        # 17. المساعدات الموسمية
        """CREATE TABLE IF NOT EXISTS seasonal_aid (
            id             INT AUTO_INCREMENT PRIMARY KEY,
            beneficiary_id INT,
            aid_type       VARCHAR(80),
            sub_type       VARCHAR(80),
            details        TEXT,
            month          VARCHAR(2) NOT NULL,
            year           INT,
            date_received  DATE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",

        # 18. تجهيز العرائس
        """CREATE TABLE IF NOT EXISTS bride_aid (
            id             INT AUTO_INCREMENT PRIMARY KEY,
            beneficiary_id INT NOT NULL,
            items_list     TEXT,
            delivery_date  DATE,
            notes          TEXT,
            month          VARCHAR(2) NOT NULL,
            year           INT        NOT NULL
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",

        # 19. مساعدات أخرى
        """CREATE TABLE IF NOT EXISTS other_aid (
            id             INT AUTO_INCREMENT PRIMARY KEY,
            beneficiary_id INT,
            aid_type       VARCHAR(80),
            amount         DECIMAL(10,2),
            notes          TEXT,
            aid_date       DATE,
            month          VARCHAR(2) NOT NULL,
            year           INT        NOT NULL
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",
    ]

    for stmt in statements:
        cur.execute(stmt)

    conn.commit()
    conn.close()
    print("✅ All tables created/verified")


def migrate_from_sqlite(sqlite_path):
    """
    استيراد البيانات من قاعدة SQLite القديمة إلى MySQL.
    يُشغَّل مرة واحدة فقط للهجرة.
    """
    import sqlite3 as sq

    ORDER = [
        'beneficiaries', 'children', 'food_aid', 'financial_aid',
        'clothes', 'furniture_aid', 'sponsors', 'benefactors', 'donations',
        'volunteers', 'member_sponsors', 'member_payments',
        'medical_inventory', 'medical_loans',
        'productive_projects', 'project_families',
        'seasonal_aid', 'bride_aid', 'other_aid',
    ]

    sq_conn = sq.connect(sqlite_path)
    sq_conn.row_factory = sq.Row
    my_conn = get_db()

    try:
        for table in ORDER:
            rows = sq_conn.execute(f"SELECT * FROM {table}").fetchall()
            if not rows:
                continue

            cols = list(rows[0].keys())
            # إزالة عمود id لإعادة توليده
            data_cols = [c for c in cols if c != 'id']

            placeholders = ', '.join(['%s'] * len(data_cols))
            col_names    = ', '.join([f'`{c}`' for c in data_cols])
            sql = f"INSERT IGNORE INTO `{table}` ({col_names}) VALUES ({placeholders})"

            with my_conn.cursor() as cur:
                for row in rows:
                    vals = []
                    for c in data_cols:
                        v = row[c]
                        if v == '' : v = None
                        vals.append(v)
                    try:
                        cur.execute(sql, vals)
                    except Exception as e:
                        print(f"  ⚠️  {table} row skip: {e}")

            my_conn.commit()
            print(f"  ✅ {table}: {len(rows)} rows migrated")

    finally:
        sq_conn.close()
        my_conn.close()

    print("✅ Migration complete!")
