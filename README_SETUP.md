# 🏥 Charity App — دليل الإعداد الكامل

## المتطلبات
- Python 3.8+
- MySQL 8.0+ أو MariaDB 10.5+
- نفس الشبكة المحلية للأجهزة التي ستتصل

---

## 📦 الخطوة 1 — تثبيت المكتبات

```bash
pip install -r requirements.txt
```

---

## 🗄️ الخطوة 2 — إعداد MySQL

### تثبيت MySQL (إذا لم يكن مثبّتاً)

**Windows:** حمّل MySQL Installer من https://dev.mysql.com/downloads/installer/

**Ubuntu/Debian:**
```bash
sudo apt install mysql-server -y
sudo mysql_secure_installation
```

### إنشاء قاعدة البيانات والمستخدم

سجّل دخول بـ root ثم نفّذ:
```bash
mysql -u root -p < setup_mysql.sql
```

أو يدوياً في MySQL:
```sql
CREATE DATABASE charity_db CHARACTER SET utf8mb4;
CREATE USER 'charity_user'@'%' IDENTIFIED BY 'CharityApp@2024';
GRANT ALL ON charity_db.* TO 'charity_user'@'%';
FLUSH PRIVILEGES;
```

---

## ⚙️ الخطوة 3 — إعداد config.py

افتح `config.py` وعدّل:
```python
DB_CONFIG = {
    'host':     'localhost',        # لو MySQL على نفس الجهاز
    # 'host':   '192.168.1.10',    # لو MySQL على جهاز آخر
    'user':     'charity_user',
    'password': 'CharityApp@2024',
    'database': 'charity_db',
}
```

---

## 🔄 الخطوة 4 — استيراد البيانات القديمة (اختياري)

إذا لديك بيانات في SQLite القديم:
```bash
python3 migrate.py
```

---

## 🚀 الخطوة 5 — تشغيل التطبيق

```bash
python3 app.py
```

التطبيق سيبدأ على:
- **نفس الجهاز:** http://localhost:5000
- **أجهزة أخرى في الشبكة:** http://<IP_الجهاز>:5000

### معرفة IP الجهاز:
- **Windows:** `ipconfig` في CMD
- **Linux/Mac:** `ip addr` أو `ifconfig`

---

## 🌐 السماح للأجهزة الأخرى بالوصول

### Windows Firewall
```
الإعدادات ← Windows Defender Firewall ← Allow an app ← أضف Python / Port 5000
```

أو عبر CMD كـ Administrator:
```cmd
netsh advfirewall firewall add rule name="Charity App" dir=in action=allow protocol=TCP localport=5000
```

### Linux (UFW)
```bash
sudo ufw allow 5000
```

---

## 📱 الوصول من أجهزة متعددة

بعد التشغيل، أي جهاز في نفس الشبكة يفتح:
```
http://192.168.1.X:5000
```
(استبدل X بـ IP جهازك)

---

## 🔒 للإنتاج (Production)

استخدم **Gunicorn** بدل Flask المدمج:
```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

أو استخدم **systemd** لتشغيل تلقائي عند بدء الجهاز.

---

## 🛠️ حل المشاكل

| المشكلة | الحل |
|---------|------|
| `Access denied for user` | تحقق من user/password في config.py |
| `Can't connect to MySQL` | تحقق أن MySQL يعمل: `sudo systemctl status mysql` |
| `Connection refused` من جهاز آخر | افتح البورت 5000 في الجدار الناري |
| `Unknown database` | شغّل setup_mysql.sql مجدداً |
