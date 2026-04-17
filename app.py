# ============================================================
#  CHARITY APP — Flask + MySQL
#  يعمل على شبكة محلية: كل جهاز في الشبكة يستطيع الوصول
# ============================================================
from flask import Flask, render_template, request, redirect, url_for, jsonify, flash
from datetime import datetime
from database import get_db, create_tables
from config import APP_SECRET_KEY, APP_HOST, APP_PORT, APP_DEBUG

app = Flask(__name__)
app.secret_key = APP_SECRET_KEY

# ─── مساعد: تنفيذ استعلام بشكل مريح ────────────────────────
def q(sql, params=None, one=False, lastid=False):
    """تنفّذ SQL ويُرجع النتيجة ويُغلق الاتصال"""
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params or ())
            if lastid:
                conn.commit()
                return cur.lastrowid
            if one:
                return cur.fetchone()
            return cur.fetchall()
    finally:
        conn.close()

def qw(sql, params=None):
    """استعلام كتابة (INSERT/UPDATE/DELETE)"""
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params or ())
        conn.commit()
        with conn.cursor() as cur2:
            return cur2.lastrowid
    finally:
        conn.close()

def qone(sql, params=None):
    return q(sql, params, one=True)

MONTHS = [("01","جانفي"),("02","فيفري"),("03","مارس"),("04","أفريل"),
          ("05","ماي"),("06","جوان"),("07","جويلية"),("08","أوت"),
          ("09","سبتمبر"),("10","أكتوبر"),("11","نوفمبر"),("12","ديسمبر")]


# ══════════════════════════════════════════════════════════════
#  الصفحة الرئيسية
# ══════════════════════════════════════════════════════════════
@app.route('/')
def home():
    categories        = q("SELECT category, COUNT(*) as total FROM beneficiaries GROUP BY category")
    total_males       = (qone("SELECT COUNT(*) as t FROM children WHERE gender='ذكر'") or {}).get('t', 0)
    total_females     = (qone("SELECT COUNT(*) as t FROM children WHERE gender='أنثى'") or {}).get('t', 0)
    children_by_level = q("""SELECT level,
        COUNT(*) as total,
        SUM(gender='ذكر') as males,
        SUM(gender='أنثى') as females
        FROM children WHERE level IS NOT NULL AND level!=''
        GROUP BY level ORDER BY level""")
    children_by_category = q("""SELECT b.category,
        COUNT(c.id) as total_children,
        SUM(c.gender='ذكر') as males,
        SUM(c.gender='أنثى') as females
        FROM children c JOIN beneficiaries b ON c.beneficiary_id=b.id
        GROUP BY b.category""")
    total_children    = total_males + total_females
    total_ben         = (qone("SELECT COUNT(*) as t FROM beneficiaries") or {}).get('t', 0)
    all_children      = q("""SELECT c.id, c.name, c.surname, c.gender, c.birth_date, c.level, c.notes,
        b.id as parent_id, b.name as parent_name, b.surname as parent_surname,
        b.phone as parent_phone, b.category
        FROM children c JOIN beneficiaries b ON c.beneficiary_id=b.id
        ORDER BY b.name, b.surname, c.name""")
    return render_template('home.html',
        categories=categories, total_males=total_males, total_females=total_females,
        total_children=total_children, children_by_level=children_by_level,
        children_by_category=children_by_category, total_beneficiaries=total_ben,
        all_children=all_children)


@app.route('/children_stats')
def children_stats():
    rows = q("""SELECT level,
        SUM(gender='ذكر') as males, SUM(gender='أنثى') as females, COUNT(*) as total
        FROM children WHERE level IS NOT NULL AND level!='' GROUP BY level""")
    return jsonify([dict(r) for r in rows])


@app.route('/add_child', methods=['POST'])
def add_child():
    qw("INSERT INTO children (beneficiary_id,name,surname,gender,birth_date,level,notes) VALUES (%s,%s,%s,%s,%s,%s,%s)",
       (request.form['beneficiary_id'], request.form['name'], request.form['surname'],
        request.form['gender'], request.form.get('birth_date') or None,
        request.form.get('level',''), request.form.get('notes','')))
    return redirect(request.referrer or url_for('home'))


@app.route('/delete_child/<int:child_id>')
def delete_child(child_id):
    qw("DELETE FROM children WHERE id=%s", (child_id,))
    return redirect(request.referrer or url_for('home'))


# ══════════════════════════════════════════════════════════════
#  المستفيدون
# ══════════════════════════════════════════════════════════════
@app.route('/beneficiaries')
def beneficiaries():
    cats = q("SELECT DISTINCT category FROM beneficiaries")
    return render_template('beneficiaries.html', categories=cats)


@app.route('/add_beneficiary', methods=['GET','POST'])
def add_beneficiary():
    if request.method == 'POST':
        f = request.form
        monthly_income = float(f.get('monthly_income') or 0)
        conn = get_db()
        try:
            with conn.cursor() as cur:
                cur.execute("""INSERT INTO beneficiaries
                    (name,surname,phone,birth_date,birth_place,id_number,id_issue_date,
                     registration_number,category,spouse_name,spouse_surname,address,
                     monthly_income,solame_tan9ite,damage_score,notes)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (f['name'],f['surname'],f.get('phone'),f.get('birth_date') or None,
                     f.get('birth_place'),f.get('id_number'),f.get('id_issue_date'),
                     f.get('registration_number'),f['category'],f.get('spouse_name'),
                     f.get('spouse_surname'),f.get('address'),monthly_income,
                     int(f.get('solame_tan9ite') or 0), int(f.get('damage_score') or 0),
                     f.get('notes')))
                ben_id = cur.lastrowid

                # حفظ الأطفال
                names    = f.getlist('child_name[]')
                surnames = f.getlist('child_surname[]')
                genders  = f.getlist('child_gender[]')
                births   = f.getlist('child_birth_date[]')
                levels   = f.getlist('child_level[]')
                notes_c  = f.getlist('child_notes[]')
                for i, cname in enumerate(names):
                    if cname.strip():
                        cur.execute("""INSERT INTO children
                            (beneficiary_id,name,surname,gender,birth_date,level,notes)
                            VALUES (%s,%s,%s,%s,%s,%s,%s)""",
                            (ben_id, cname,
                             surnames[i] if i < len(surnames) else '',
                             genders[i]  if i < len(genders)  else '',
                             births[i]   if i < len(births) and births[i] else None,
                             levels[i]   if i < len(levels)   else '',
                             notes_c[i]  if i < len(notes_c)  else ''))
            conn.commit()
        finally:
            conn.close()
        return redirect(url_for('add_beneficiary', success=1))
    return render_template('add_beneficiary.html')


@app.route('/search')
def search():
    query = request.args.get('query','').strip()
    results = []
    if query:
        results = q("""SELECT * FROM beneficiaries
            WHERE name LIKE %s OR surname LIKE %s OR CONCAT(name,' ',surname) LIKE %s""",
            (f'%{query}%', f'%{query}%', f'%{query}%'))
    return render_template('search.html', results=results, query=query)


@app.route('/search_beneficiaries')
def search_beneficiaries():
    qstr = request.args.get('query','').strip()
    if not qstr: return jsonify([])
    rows = q("""SELECT id,name,surname FROM beneficiaries
        WHERE LOWER(name) LIKE LOWER(%s) OR LOWER(surname) LIKE LOWER(%s)
        ORDER BY name,surname""",
        (f'%{qstr}%', f'%{qstr}%'))
    return jsonify([dict(r) for r in rows])


# ══════════════════════════════════════════════════════════════
#  مساعدات الغذاء
# ══════════════════════════════════════════════════════════════
@app.route("/aid/<category>/food", methods=["GET","POST"])
def food(category):
    if request.method == "POST":
        qw("INSERT INTO food_aid (beneficiary_id,month,day,year) VALUES (%s,%s,%s,%s)",
           (request.form['beneficiary_id'], request.form['month'],
            request.form['day'], datetime.now().year))
    bens  = q("SELECT id,name,surname,phone,address FROM beneficiaries WHERE category=%s", (category,))
    foods = q("""SELECT beneficiary_id,month,day FROM food_aid
        WHERE beneficiary_id IN (SELECT id FROM beneficiaries WHERE category=%s)""", (category,))
    food_dict = {}
    for f in foods:
        food_dict.setdefault(f['beneficiary_id'], {})[f['month']] = f['day']
    return render_template("food.html", category=category, beneficiaries=bens,
        months=MONTHS, food_dict=food_dict, current_month=datetime.now().strftime("%m"))


@app.route("/delete_food", methods=["POST"])
def delete_food():
    qw("DELETE FROM food_aid WHERE beneficiary_id=%s AND month=%s AND year=%s",
       (request.form['beneficiary_id'], request.form['month'], datetime.now().year))
    return redirect(request.referrer)


# ══════════════════════════════════════════════════════════════
#  مساعدات مالية
# ══════════════════════════════════════════════════════════════
@app.route("/aid/<category>/money", methods=["GET","POST"])
def money(category):
    if request.method == "POST":
        qw("INSERT INTO financial_aid (beneficiary_id,month,day,amount,year) VALUES (%s,%s,%s,%s,%s)",
           (request.form['beneficiary_id'], request.form['month'],
            request.form.get('day'), request.form['amount'], datetime.now().year))
    bens = q("SELECT id,name,surname,phone,address FROM beneficiaries WHERE category=%s", (category,))
    rows = q("""SELECT beneficiary_id,month,day,amount FROM financial_aid
        WHERE beneficiary_id IN (SELECT id FROM beneficiaries WHERE category=%s)""", (category,))
    money_dict = {}
    for r in rows:
        money_dict.setdefault(r['beneficiary_id'], {})[r['month']] = {'amount': r['amount'], 'day': r['day']}
    return render_template("money.html", category=category, beneficiaries=bens,
        months=MONTHS, money_dict=money_dict, current_month=datetime.now().strftime("%m"))


@app.route("/delete_money", methods=["POST"])
def delete_money():
    qw("DELETE FROM financial_aid WHERE beneficiary_id=%s AND month=%s AND year=%s",
       (request.form['beneficiary_id'], request.form['month'], datetime.now().year))
    return redirect(request.referrer)


# ══════════════════════════════════════════════════════════════
#  الملابس
# ══════════════════════════════════════════════════════════════
@app.route("/aid/<category>/clothes", methods=["GET","POST"])
def clothes(category):
    TYPES = ["ملابس جديدة","ملابس قديمة","أحذية جديدة","أحذية قديمة"]
    if request.method == "POST":
        qw("INSERT INTO clothes (beneficiary_id,clothes_type,amount,total_amount,month,day,year) VALUES (%s,%s,%s,%s,%s,%s,%s)",
           (request.form['beneficiary_id'], request.form['clothes_type'],
            int(request.form['amount']), int(request.form['total_amount']),
            request.form['month'], int(request.form['day']), datetime.now().year))
        return redirect(url_for('clothes', category=category))
    bens = q("SELECT id,name,surname FROM beneficiaries WHERE category=%s ORDER BY name,surname", (category,))
    rows = q("""SELECT * FROM clothes
        WHERE beneficiary_id IN (SELECT id FROM beneficiaries WHERE category=%s)""", (category,))
    cd = {}
    for r in rows:
        cd.setdefault(str(r['beneficiary_id']), {}).setdefault(r['month'], []).append(r)
    return render_template("clothes.html", category=category, beneficiaries=bens,
        months=MONTHS, clothes_types=TYPES, clothes_dict=cd)


@app.route("/delete_clothes", methods=["POST"])
def delete_clothes():
    qw("DELETE FROM clothes WHERE id=%s", (request.form['row_id'],))
    return redirect(request.referrer)


# ══════════════════════════════════════════════════════════════
#  الأثاث
# ══════════════════════════════════════════════════════════════
@app.route("/aid/<category>/furniture", methods=["GET","POST"])
def furniture(category):
    if request.method == "POST":
        qw("INSERT INTO furniture_aid (beneficiary_id,month,day,year,furniture_type,`condition`,amount) VALUES (%s,%s,%s,%s,%s,%s,%s)",
           (request.form['beneficiary_id'], request.form['month'],
            request.form.get('day',1), datetime.now().year,
            request.form['furniture_type'], request.form['condition'],
            request.form.get('amount',0)))
        return redirect(url_for('furniture', category=category))
    bens = q("SELECT id,name,surname FROM beneficiaries WHERE category=%s", (category,))
    rows = q("""SELECT * FROM furniture_aid
        WHERE beneficiary_id IN (SELECT id FROM beneficiaries WHERE category=%s)""", (category,))
    fd = {}
    for r in rows:
        fd.setdefault(r['beneficiary_id'], {}).setdefault(r['month'], []).append(r)
    return render_template("furniture.html", category=category, beneficiaries=bens,
        months=MONTHS, furniture_dict=fd)


@app.route("/delete_furniture", methods=["POST"])
def delete_furniture():
    qw("DELETE FROM furniture_aid WHERE id=%s", (request.form['row_id'],))
    return redirect(request.referrer)


# ══════════════════════════════════════════════════════════════
#  المتطوعون والمحسنون
# ══════════════════════════════════════════════════════════════
@app.route('/volunteers_main')
def volunteers_main():
    sponsors_list = q("SELECT * FROM sponsors")
    bens_list     = q("SELECT * FROM benefactors")
    vols          = q("SELECT * FROM volunteers")
    stats = {'s_count': len(sponsors_list), 'b_count': len(bens_list), 'v_count': len(vols)}
    return render_template('volunteers_main.html', sponsors=sponsors_list,
        benefactors=bens_list, volunteers=vols, stats=stats)


@app.route('/sponsors', methods=['GET','POST'])
def sponsors():
    if request.method == 'POST':
        f = request.form
        qw("INSERT INTO sponsors (full_name,phone,address,family_sponsored,amount,activity_level) VALUES (%s,%s,%s,%s,%s,%s)",
           (f['full_name'],f.get('phone'),f.get('address'),f.get('family_sponsored'),f.get('amount'),f.get('activity_level')))
        return redirect(url_for('sponsors'))
    return render_template('sponsors.html', sponsors=q("SELECT * FROM sponsors ORDER BY id DESC"))


@app.route('/edit_sponsor/<int:id>', methods=['POST'])
def edit_sponsor(id):
    f = request.form
    qw("UPDATE sponsors SET full_name=%s,phone=%s,address=%s,family_sponsored=%s,amount=%s,activity_level=%s WHERE id=%s",
       (f['full_name'],f['phone'],f['address'],f['family_sponsored'],f['amount'],f['activity_level'],id))
    return redirect(url_for('sponsors'))


@app.route('/volunteers', methods=['GET','POST'])
def volunteers_list():
    if request.method == 'POST':
        f = request.form
        qw("INSERT INTO volunteers (full_name,phone,address,activity_level,task) VALUES (%s,%s,%s,%s,%s)",
           (f['full_name'],f.get('phone'),f.get('address'),f.get('activity_level'),f.get('task')))
        return redirect(url_for('volunteers_list'))
    return render_template('volunteers_list.html', volunteers=q("SELECT * FROM volunteers ORDER BY id DESC"))


@app.route('/delete_volunteer/<int:v_id>')
def delete_volunteer(v_id):
    qw("DELETE FROM volunteers WHERE id=%s", (v_id,))
    return redirect(url_for('volunteers_list'))


@app.route('/benefactors', methods=['GET','POST'])
def benefactors():
    if request.method == 'POST':
        f = request.form
        qw("INSERT INTO benefactors (full_name,phone,address,activity_level) VALUES (%s,%s,%s,%s)",
           (f['full_name'],f.get('phone'),f.get('address'),f.get('activity_level')))
        return redirect(url_for('benefactors'))
    bens = q("""SELECT b.*,
        IFNULL(SUM(d.amount),0) as total_donated,
        MAX(d.date) as last_donation_date
        FROM benefactors b LEFT JOIN donations d ON d.benefactor_id=b.id
        GROUP BY b.id ORDER BY b.id DESC""")
    return render_template('benefactors.html', benefactors=bens)


@app.route('/add_donation/<int:b_id>', methods=['POST'])
def add_donation_action(b_id):
    amount = request.form.get('amount')
    if amount:
        qw("INSERT INTO donations (benefactor_id,amount,date) VALUES (%s,%s,%s)",
           (b_id, amount, datetime.now().strftime('%Y-%m-%d %H:%M')))
    return redirect(url_for('benefactors'))


@app.route('/delete_benefactor/<int:b_id>')
def delete_benefactor(b_id):
    qw("DELETE FROM benefactors WHERE id=%s", (b_id,))
    return redirect(url_for('benefactors'))


# ══════════════════════════════════════════════════════════════
#  البطاقة السنوية
# ══════════════════════════════════════════════════════════════
@app.route('/add_member_card', methods=['GET','POST'])
def add_member_card():
    if request.method == 'POST':
        f = request.form
        qw("INSERT INTO member_sponsors (full_name,leader_name,join_date,amount) VALUES (%s,%s,%s,%s)",
           (f['full_name'],f.get('leader_name'),f.get('join_date') or None,f.get('amount')))
        return redirect(url_for('add_member_card'))
    slist = q("SELECT * FROM member_sponsors")
    pays  = q("SELECT * FROM member_payments WHERE year=%s", (datetime.now().year,))
    pd = {}
    for p in pays:
        pd.setdefault(p['sponsor_id'], {})[p['month_index']] = p['payment_day']
    months_names = ["جانفي","فيفري","مارس","أفريل","ماي","جوان","جويلية","أوت","سبتمبر","أكتوبر","نوفمبر","ديسمبر"]
    return render_template('add_member_card.html', sponsors=slist, pay_dict=pd, months=months_names)


@app.route('/toggle_member_payment', methods=['POST'])
def toggle_member_payment():
    s_id  = request.form['sponsor_id']
    m_idx = int(request.form['month_index'])
    day   = request.form.get('day') or datetime.now().day
    yr    = datetime.now().year
    ex = qone("SELECT id FROM member_payments WHERE sponsor_id=%s AND month_index=%s AND year=%s",
              (s_id, m_idx, yr))
    if ex:
        qw("DELETE FROM member_payments WHERE id=%s", (ex['id'],))
    else:
        qw("INSERT INTO member_payments (sponsor_id,month_index,payment_day,year) VALUES (%s,%s,%s,%s)",
           (s_id, m_idx, day, yr))
    return redirect(url_for('add_member_card'))


@app.route('/delete_member_sponsor/<int:s_id>')
def delete_member_sponsor(s_id):
    qw("DELETE FROM member_payments WHERE sponsor_id=%s", (s_id,))
    qw("DELETE FROM member_sponsors WHERE id=%s", (s_id,))
    return redirect(url_for('add_member_card'))


# ══════════════════════════════════════════════════════════════
#  المساعدات الموسمية
# ══════════════════════════════════════════════════════════════
@app.route("/seasonal_aid", methods=["GET","POST"])
def seasonal_aid():
    AID_TYPES = ["قفة رمضان","عيد الفطر","عيد الأضحى","دخول مدرسي"]
    now = datetime.now()
    if request.method == "POST":
        qw("""INSERT INTO seasonal_aid (beneficiary_id,aid_type,sub_type,details,year,month,date_received)
            VALUES (%s,%s,%s,%s,%s,%s,%s)""",
           (request.form['beneficiary_id'], request.form['aid_type'],
            request.form.get('sub_type',''), request.form.get('details',''),
            now.year, str(now.month), now.strftime("%Y-%m-%d")))
        return redirect(url_for('seasonal_aid'))
    sel_cat = request.args.get('category','الكل')
    cats    = [r['category'] for r in q("SELECT DISTINCT category FROM beneficiaries")]
    if sel_cat == 'الكل':
        bens = q("SELECT * FROM beneficiaries ORDER BY name")
    else:
        bens = q("SELECT * FROM beneficiaries WHERE category=%s ORDER BY name", (sel_cat,))
    aid_rows = q("SELECT * FROM seasonal_aid WHERE year=%s", (now.year,))
    aid_dict = {f"{r['beneficiary_id']}-{r['aid_type']}": {'info':r['details'],'sub_type':r['sub_type'],'id':r['id']} for r in aid_rows}
    stats = {
        'ramadan': qone("SELECT COUNT(*) as t FROM seasonal_aid WHERE year=%s AND aid_type='قفة رمضان'",(now.year,))['t'],
        'eids':    qone("SELECT COUNT(*) as t FROM seasonal_aid WHERE year=%s AND (aid_type='عيد الفطر' OR aid_type='عيد الأضحى')",(now.year,))['t'],
        'school':  qone("SELECT COUNT(*) as t FROM seasonal_aid WHERE year=%s AND aid_type='دخول مدرسي'",(now.year,))['t'],
        'bride':   qone("SELECT COUNT(*) as t FROM bride_aid WHERE year=%s",(now.year,))['t'],
    }
    return render_template("seasonal_aid.html", beneficiaries=bens, aid_types=AID_TYPES,
        aid_dict=aid_dict, now_year=now.year, categories=cats,
        selected_category=sel_cat, stats=stats)


@app.route("/delete_seasonal_aid/<int:aid_id>")
def delete_seasonal_aid(aid_id):
    qw("DELETE FROM seasonal_aid WHERE id=%s", (aid_id,))
    return redirect(url_for('seasonal_aid'))


# ══════════════════════════════════════════════════════════════
#  تجهيز العرائس
# ══════════════════════════════════════════════════════════════
@app.route("/bride_aid", methods=["GET","POST"])
def bride_aid():
    if request.method == "POST":
        date = request.form.get('delivery_date')
        year = month = None
        if date:
            parts = date.split('-'); year = parts[0]; month = parts[1]
        else:
            year = datetime.now().year; month = '01'
        qw("INSERT INTO bride_aid (beneficiary_id,items_list,delivery_date,notes,year,month) VALUES (%s,%s,%s,%s,%s,%s)",
           (request.form['beneficiary_id'], request.form['items_list'],
            date or None, request.form.get('notes',''), year, month))
        return redirect(url_for('bride_aid'))
    bens   = q("SELECT id,name,surname FROM beneficiaries ORDER BY name")
    brides = q("""SELECT b.name,b.surname,ba.* FROM bride_aid ba
        JOIN beneficiaries b ON ba.beneficiary_id=b.id ORDER BY ba.id DESC""")
    return render_template("bride_aid.html", beneficiaries=bens, brides=brides)


# ══════════════════════════════════════════════════════════════
#  مساعدات أخرى
# ══════════════════════════════════════════════════════════════
@app.route("/other_aid", methods=["GET","POST"])
def other_aid():
    if request.method == "POST":
        adate = request.form['aid_date']
        dt    = datetime.strptime(adate, '%Y-%m-%d')
        qw("INSERT INTO other_aid (beneficiary_id,aid_type,amount,notes,aid_date,month,year) VALUES (%s,%s,%s,%s,%s,%s,%s)",
           (request.form['beneficiary_id'], request.form['aid_type'],
            request.form.get('amount',0), request.form.get('notes',''),
            adate, dt.month, dt.year))
        return redirect(url_for('other_aid'))
    bens    = q("SELECT id,name,surname FROM beneficiaries ORDER BY name")
    history = q("""SELECT b.name,b.surname,oa.* FROM other_aid oa
        JOIN beneficiaries b ON oa.beneficiary_id=b.id ORDER BY oa.aid_date DESC""")
    return render_template("other_aid.html", beneficiaries=bens, history=history)


@app.route("/delete_other_aid/<int:aid_id>")
def delete_other_aid(aid_id):
    qw("DELETE FROM other_aid WHERE id=%s", (aid_id,))
    return redirect(url_for('other_aid'))


# ══════════════════════════════════════════════════════════════
#  الرعاية الطبية
# ══════════════════════════════════════════════════════════════
@app.route('/medical_aid')
def medical_aid():
    inv   = q("SELECT * FROM medical_inventory")
    loans = q("SELECT * FROM medical_loans")
    return render_template('medical_aid.html', inventory=inv, loans=loans)


@app.route('/add_loan', methods=['POST'])
def add_loan():
    now = datetime.now()
    qw("""INSERT INTO medical_loans
        (beneficiary_name,national_id,phone_number,item_code,loan_date,expected_return_date,note,month,year)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
       (request.form['beneficiary_name'], request.form['national_id'],
        request.form['phone_number'], request.form['item_code'],
        now.strftime('%Y-%m-%d'), request.form['expected_return_date'],
        request.form.get('note',''), str(now.month), now.year))
    qw("UPDATE medical_inventory SET is_available=0 WHERE code=%s", (request.form['item_code'],))
    return redirect(url_for('medical'))


@app.route('/inventory')
def inventory():
    items = q("SELECT * FROM medical_inventory WHERE is_active=1 ORDER BY id DESC")
    return render_template('inventory.html', inventory=items)


@app.route('/add_inventory', methods=['POST'])
def add_inventory():
    pd = request.form.get('purchase_date')
    try:
        dt = datetime.strptime(pd, '%Y-%m-%d'); m_val = dt.month; y_val = dt.year
    except:
        m_val = datetime.now().month; y_val = datetime.now().year
    try:
        qw("INSERT INTO medical_inventory (code,item_name,purchase_date,description,month,year) VALUES (%s,%s,%s,%s,%s,%s)",
           (request.form['code'], request.form['item_name'],
            pd or None, request.form.get('description'), m_val, y_val))
    except Exception as e:
        flash(f'خطأ: الكود موجود مسبقاً أو بيانات غير صحيحة', 'error')
    return redirect(url_for('inventory'))


@app.route('/delete_item/<int:id>')
def delete_item(id):
    qw("UPDATE medical_inventory SET is_active=0 WHERE id=%s", (id,))
    return redirect(url_for('inventory'))


@app.route('/medical')
def medical():
    inv   = q("SELECT * FROM medical_inventory WHERE is_available=1 AND is_active=1 ORDER BY code")
    loans = q("SELECT * FROM medical_loans WHERE return_date IS NULL ORDER BY id DESC")
    return render_template('medical.html', inventory=inv, loans=loans,
        current_date=datetime.now().strftime('%Y-%m-%d'))


@app.route('/return_item/<string:code>')
def return_item(code):
    qw("UPDATE medical_inventory SET is_available=1 WHERE code=%s", (code,))
    qw("UPDATE medical_loans SET return_date=%s WHERE item_code=%s AND return_date IS NULL",
       (datetime.now().strftime('%Y-%m-%d'), code))
    return redirect(url_for('medical'))


# ══════════════════════════════════════════════════════════════
#  الأسر المنتجة
# ══════════════════════════════════════════════════════════════
@app.route('/productive-families', methods=['GET','POST'])
def productive_families():
    now = datetime.now()
    if request.method == 'POST':
        f = request.form
        if 'project_name' in f:
            qw("INSERT INTO productive_projects (project_name,project_type,budget,notes,start_date,month,year) VALUES (%s,%s,%s,%s,CURDATE(),%s,%s)",
               (f['project_name'],f.get('project_type'),f.get('budget',0),f.get('notes'),str(now.month),now.year))
        elif 'beneficiary_full_name' in f:
            qw("INSERT INTO project_families (project_id,full_name,phone,address,activity_type,allocated_budget,notes,month,year) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
               (f.get('project_id',1),f['beneficiary_full_name'],f.get('phone'),f.get('address'),
                f.get('activity_type'),f.get('allocated_budget',0),f.get('f_notes'),str(now.month),now.year))
        return redirect(url_for('productive_families'))
    projects = q("""SELECT p.*,(SELECT COUNT(*) FROM project_families WHERE project_id=p.id) as family_count
        FROM productive_projects p""")
    pfd = q("""SELECT pf.*,p.project_name FROM project_families pf
        LEFT JOIN productive_projects p ON pf.project_id=p.id""")
    bens = q("SELECT name,surname,phone,address FROM beneficiaries ORDER BY name")
    return render_template('family.html', projects=projects, project_families_details=pfd, beneficiaries=bens)


# ══════════════════════════════════════════════════════════════
#  الإحصائيات المتقدمة
# ══════════════════════════════════════════════════════════════
@app.route('/advanced_statistics')
def advanced_statistics():
    yr = datetime.now().year
    ms = {m: {'furniture':[],'financial':0,'clothes':[],'seasonal':[],'medical':[],'food':0,
              'brides':0,'projects_budget':0,'projects_count':0,'project_details':[],'other_aid':[]} for m in range(1,13)}

    for r in q("SELECT month,furniture_type,`condition`,COUNT(*) as cnt FROM furniture_aid WHERE year=%s GROUP BY month,furniture_type,`condition`",(yr,)):
        try: ms[int(r['month'])]['furniture'].append(f"{r['furniture_type']} ({r['condition']}): {r['cnt']}")
        except: pass
    for r in q("SELECT month,clothes_type,SUM(amount) as total FROM clothes WHERE year=%s GROUP BY month,clothes_type",(yr,)):
        try: ms[int(r['month'])]['clothes'].append(f"{r['clothes_type']}: {r['total']}")
        except: pass
    for r in q("SELECT month,SUM(amount) as total FROM financial_aid WHERE year=%s GROUP BY month",(yr,)):
        try: ms[int(r['month'])]['financial'] = r['total']
        except: pass
    for r in q("SELECT CAST(month AS UNSIGNED) as m,aid_type,COUNT(*) as cnt FROM other_aid WHERE year=%s GROUP BY m,aid_type",(yr,)):
        try: ms[r['m']]['other_aid'].append(f"{r['aid_type']}: {r['cnt']}")
        except: pass
    for r in q("SELECT month,aid_type,COUNT(*) as cnt FROM seasonal_aid WHERE year=%s GROUP BY month,aid_type",(yr,)):
        try: ms[int(r['month'])]['seasonal'].append(f"{r['aid_type']}: {r['cnt']}")
        except: pass
    for r in q("SELECT month,COUNT(*) as cnt FROM bride_aid WHERE year=%s GROUP BY month",(yr,)):
        try: ms[int(r['month'])]['brides'] = r['cnt']
        except: pass
    for r in q("SELECT month,COUNT(*) as cnt FROM food_aid WHERE year=%s GROUP BY month",(yr,)):
        try: ms[int(r['month'])]['food'] = r['cnt']
        except: pass
    for r in q("""SELECT CAST(ml.month AS UNSIGNED) as m, mi.item_name, ml.item_code, COUNT(*) as cnt
        FROM medical_loans ml LEFT JOIN medical_inventory mi ON ml.item_code=mi.code
        WHERE ml.year=%s GROUP BY ml.month,mi.item_name,ml.item_code""",(yr,)):
        try: ms[r['m']]['medical'].append(f"{r['item_name'] or 'معدة: '+r['item_code']}: {r['cnt']}")
        except: pass
    for r in q("SELECT CAST(month AS UNSIGNED) as m,project_name,budget FROM productive_projects WHERE year=%s",(yr,)):
        try:
            ms[r['m']]['project_details'].append(f"مشروع: {r['project_name']} ({r['budget']} دج)")
            ms[r['m']]['projects_budget'] += (r['budget'] or 0)
        except: pass
    for r in q("SELECT CAST(month AS UNSIGNED) as m,activity_type,allocated_budget FROM project_families WHERE year=%s",(yr,)):
        try:
            ms[r['m']]['project_details'].append(f"عائلة: {r['activity_type']} ({r['allocated_budget']} دج)")
            ms[r['m']]['projects_budget'] += (r['allocated_budget'] or 0)
            ms[r['m']]['projects_count'] += 1
        except: pass

    children_total    = qone("SELECT SUM(gender='ذكر') as total_males,SUM(gender='أنثى') as total_females,COUNT(*) as total_children FROM children")
    children_by_level = q("SELECT level,SUM(gender='ذكر') as males,SUM(gender='أنثى') as females,COUNT(*) as total FROM children WHERE level IS NOT NULL AND level!='' GROUP BY level ORDER BY level")
    total_ben         = (qone("SELECT COUNT(*) as t FROM beneficiaries") or {}).get('t',0)
    total_ch          = (qone("SELECT COUNT(*) as t FROM children") or {}).get('t',0)
    total_food        = (qone("SELECT COUNT(*) as t FROM food_aid WHERE year=%s",(yr,)) or {}).get('t',0)
    total_fin         = (qone("SELECT IFNULL(SUM(amount),0) as t FROM financial_aid WHERE year=%s",(yr,)) or {}).get('t',0)
    total_clothes_s   = (qone("SELECT IFNULL(SUM(total_amount),0) as t FROM clothes WHERE year=%s",(yr,)) or {}).get('t',0)
    total_seas        = (qone("SELECT COUNT(*) as t FROM seasonal_aid WHERE year=%s",(yr,)) or {}).get('t',0)
    total_brides      = (qone("SELECT COUNT(*) as t FROM bride_aid WHERE year=%s",(yr,)) or {}).get('t',0)
    total_other       = (qone("SELECT COUNT(*) as t FROM other_aid WHERE year=%s",(yr,)) or {}).get('t',0)
    total_don         = (qone("SELECT IFNULL(SUM(amount),0) as t FROM donations") or {}).get('t',0)
    total_vol         = (qone("SELECT COUNT(*) as t FROM volunteers") or {}).get('t',0)
    total_spon        = (qone("SELECT COUNT(*) as t FROM sponsors") or {}).get('t',0)
    total_loans       = (qone("SELECT COUNT(*) as t FROM medical_loans") or {}).get('t',0)
    cats_stats        = q("SELECT category,COUNT(*) as total FROM beneficiaries GROUP BY category ORDER BY total DESC")

    return render_template("advanced_statistics.html",
        stats=ms, year=yr,
        children_total=children_total, children_by_level=children_by_level,
        total_beneficiaries=total_ben, total_children_all=total_ch,
        total_food=total_food, total_financial=total_fin,
        total_clothes=total_clothes_s, total_seasonal=total_seas,
        total_brides=total_brides, total_other=total_other,
        total_donations=total_don, total_volunteers=total_vol,
        total_sponsors=total_spon, total_loans_all=total_loans,
        categories_stats=cats_stats)


# ══════════════════════════════════════════════════════════════
#  تشغيل التطبيق
# ══════════════════════════════════════════════════════════════
if __name__ == '__main__':
    create_tables()
    print(f"\n{'='*55}")
    print(f"  🌐 التطبيق يعمل على: http://0.0.0.0:{APP_PORT}")
    print(f"  📱 افتح من أي جهاز في الشبكة: http://<IP الجهاز>:{APP_PORT}")
    print(f"{'='*55}\n")
    app.run(host=APP_HOST, port=APP_PORT, debug=APP_DEBUG)
