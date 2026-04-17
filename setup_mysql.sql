-- ============================================================
--  CHARITY APP — إعداد MySQL (شغّل هذا مرة واحدة كـ root)
-- ============================================================

-- 1. إنشاء قاعدة البيانات
CREATE DATABASE IF NOT EXISTS charity_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

-- 2. إنشاء مستخدم مخصص للتطبيق
CREATE USER IF NOT EXISTS 'charity_user'@'localhost' IDENTIFIED BY 'CharityApp@2024';
CREATE USER IF NOT EXISTS 'charity_user'@'%'         IDENTIFIED BY 'CharityApp@2024';

-- 3. منح الصلاحيات
GRANT ALL PRIVILEGES ON charity_db.* TO 'charity_user'@'localhost';
GRANT ALL PRIVILEGES ON charity_db.* TO 'charity_user'@'%';

FLUSH PRIVILEGES;

SELECT 'تم إعداد MySQL بنجاح ✅' AS message;
