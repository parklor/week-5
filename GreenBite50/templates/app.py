from flask import Flask, render_template, request, jsonify, session, redirect, url_for, Response
from werkzeug.security import generate_password_hash, check_password_hash
from pymongo import MongoClient
from pymongo.errors import PyMongoError
from bson import ObjectId
from datetime import datetime
from functools import wraps
from pathlib import Path
from dotenv import load_dotenv
import json, os, secrets, time, io, base64, csv
import qrcode
from collections import defaultdict, deque

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / '.env')
DATA_FILE = BASE_DIR / 'data' / 'demo_data.json'
app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'greenbite-dev-key-change-this')
app.config['JSON_AS_ASCII'] = False
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['SESSION_COOKIE_SECURE'] = os.getenv('COOKIE_SECURE', '0') == '1'
app.config['PERMANENT_SESSION_LIFETIME'] = 60 * 60 * 8
PIN_FAILURES = defaultdict(deque)

MONGO_URI = os.getenv('MONGO_URI', 'mongodb://localhost:27017/')
client = None
db = None
try:
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=1200)
    client.admin.command('ping')
    db = client[os.getenv('MONGO_DB', 'greenbite')]
    print('MongoDB connected.')
except Exception as exc:
    client = None
    db = None
    print(f'MongoDB unavailable; using local JSON demo storage. ({exc.__class__.__name__})')

SEED_RESTAURANTS = [
 {"id":"r1","name":"綠田健康餐盒","area":"台中西區","tags":["低卡","高蛋白","環保餐盒"],"diet":"健康餐盒","calories":450,"price":120,"protein":32,"description":"新鮮蔬菜搭配優質蛋白質，提供均衡的一餐。","image":"https://images.unsplash.com/photo-1546069901-ba9599a7e63c?w=900"},
 {"id":"r2","name":"蔬果食光","area":"台中北區","tags":["素食","低碳","環保餐盒"],"diet":"蔬食料理","calories":380,"price":100,"protein":18,"description":"以當季蔬果為主角，享受清爽無負擔的蔬食。","image":"https://images.unsplash.com/photo-1512621776951-a57141f2eefd?w=900"},
 {"id":"r3","name":"輕食主義","area":"台中南屯","tags":["高蛋白","低卡"],"diet":"輕食沙拉","calories":420,"price":130,"protein":29,"description":"沙拉、全麥與蛋白質的美味組合。","image":"https://images.unsplash.com/photo-1512621776951-a57141f2eefd?w=900"},
 {"id":"r4","name":"陽光蔬食廚房","area":"台中西屯","tags":["素食","低碳"],"diet":"蔬食料理","calories":390,"price":110,"protein":20,"description":"友善環境的日常蔬食選擇。","image":"https://images.unsplash.com/photo-1540420773420-3366772f4999?w=900"},
 {"id":"r5","name":"好日子餐坊","area":"台中東區","tags":["低卡","環保餐盒"],"diet":"健康餐盒","calories":430,"price":115,"protein":27,"description":"使用可重複使用餐盒優惠，讓健康與環保同行。","image":"https://images.unsplash.com/photo-1490645935967-10de6ba17061?w=900"},
 {"id":"r6","name":"豆日子","area":"台中北屯","tags":["素食","高蛋白"],"diet":"豆製品料理","calories":410,"price":105,"protein":25,"description":"以豆類食材提供植物性蛋白質。","image":"https://images.unsplash.com/photo-1512621776951-a57141f2eefd?w=900"},
 {"id":"r7","name":"田園餐桌","area":"台中太平","tags":["低碳","低卡"],"diet":"家常料理","calories":440,"price":100,"protein":23,"description":"選用在地食材，縮短食物里程。","image":"https://images.unsplash.com/photo-1546069901-ba9599a7e63c?w=900"},
 {"id":"r8","name":"日日沙拉吧","area":"台中南區","tags":["高蛋白","低卡","環保餐盒"],"diet":"沙拉輕食","calories":360,"price":125,"protein":31,"description":"清爽沙拉與自選配料，適合忙碌日常。","image":"https://images.unsplash.com/photo-1512621776951-a57141f2eefd?w=900"}
]
SEED_COUPONS = [
 {"id":"c1","name":"飲品折價券","description":"指定無糖飲品折抵","cost":50,"discount":"折抵 $30","emoji":"🥤"},
 {"id":"c2","name":"健康餐盒折價券","description":"合作健康餐盒折抵","cost":80,"discount":"折抵 $50","emoji":"🥗"},
 {"id":"c3","name":"甜點優惠券","description":"指定友善店家甜點折抵","cost":30,"discount":"折抵 $20","emoji":"🧁"}
]
SEED_BADGES = [
 {"id":"b1","name":"綠色新手","description":"完成第一次環保打卡","need":1,"emoji":"🌱"},
 {"id":"b2","name":"減塑達人","description":"累積完成 5 次環保打卡","need":5,"emoji":"♻️"},
 {"id":"b3","name":"地球守護者","description":"累積完成 10 次環保打卡","need":10,"emoji":"🌍"},
 {"id":"b4","name":"低碳達人","description":"累積完成 15 次環保打卡","need":15,"emoji":"🍃"},
 {"id":"b5","name":"永續先鋒","description":"累積完成 20 次環保打卡","need":20,"emoji":"🏆"},
 {"id":"b6","name":"環保大使","description":"累積完成 30 次環保打卡","need":30,"emoji":"🌳"}
]


def load_demo():
    defaults = {
        'users': [],
        'stores': [],
        'admins': [],
        'coupons': [],
        'store_pins': [],
        'restaurants': SEED_RESTAURANTS,
        'checkins': [],
        'redemptions': [],
        'diet_logs': [],
        'audit_logs': [],
    }
    if DATA_FILE.exists():
        try:
            data = json.loads(DATA_FILE.read_text(encoding='utf-8'))
            for key, default in defaults.items():
                data.setdefault(key, default)
            return data
        except Exception:
            pass
    data = {key: (list(val) if isinstance(val, list) else val) for key, val in defaults.items()}
    save_demo(data)
    return data

def save_demo(data):
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    DATA_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')

def all_docs(collection, fallback_key):
    if db is not None:
        return list(db[collection].find({}, {'_id':0}))
    return load_demo().get(fallback_key, [])

def find_store(email):
    if db is not None: return db.stores.find_one({'email': email}, {'_id': 0})
    data = load_demo()
    found = next((x for x in data['stores'] if x['email'] == email), None)
    demo_email = os.getenv('DEMO_STORE_EMAIL', 'store@greenbite.demo').lower()
    if not found and email == demo_email:
        found = {'id': 'store-demo-001', 'name': 'GreenBite 示範合作店家', 'email': demo_email, 'password': generate_password_hash(os.getenv('DEMO_STORE_PASSWORD', 'GreenBiteStore123!')), 'created_at': datetime.now().isoformat(timespec='seconds')}
        data['stores'].append(found); save_demo(data)
    return found

def save_store(store):
    if db is not None:
        db.stores.update_one({'email': store['email']}, {'$set': store}, upsert=True)
    else:
        data = load_demo(); items = data['stores']
        for i, item in enumerate(items):
            if item['email'] == store['email']: items[i] = store; break
        else: items.append(store)
        save_demo(data)

def find_user(email):
    if db is not None: return db.users.find_one({'email':email}, {'_id':0})
    return next((u for u in load_demo()['users'] if u['email']==email), None)

def current_user():
    email=session.get('email')
    return find_user(email) if email else None

def save_user(user):
    if db is not None:
        db.users.update_one({'email':user['email']},{'$set':user},upsert=True)
    else:
        data=load_demo(); users=data['users']
        for i,u in enumerate(users):
            if u['email']==user['email']: users[i]=user; break
        else: users.append(user)
        save_demo(data)

def add_record(collection, record, fallback_key):
    if db is not None: db[collection].insert_one(record)
    else:
        data=load_demo(); data.setdefault(fallback_key, []).append(record); save_demo(data)

def records_for(collection, fallback_key, email):
    if db is not None: return list(db[collection].find({'email':email},{'_id':0}))
    return [x for x in load_demo().get(fallback_key, []) if x.get('email')==email]

def store_user():
    email = session.get('store_email')
    store = find_store(email) if email else None
    return store if store and store.get('active', True) else None

def find_admin(email):
    if db is not None: return db.admins.find_one({'email': email}, {'_id': 0})
    return next((x for x in load_demo().get('admins', []) if x.get('email') == email), None)

def admin_user():
    email = session.get('admin_email')
    admin = find_admin(email) if email else None
    return admin if admin and admin.get('active', True) else None

def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not admin_user():
            if request.path.startswith('/api/admin/'): return jsonify({'ok': False, 'message': '請先登入管理者帳號'}), 401
            return redirect(url_for('admin_login_page'))
        return fn(*args, **kwargs)
    return wrapper

def store_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not store_user():
            if request.path.startswith('/api/store/'): return jsonify({'ok': False, 'message': '請先登入店家管理帳號'}), 401
            return redirect(url_for('store_login_page'))
        return fn(*args, **kwargs)
    return wrapper

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not current_user():
            if request.path.startswith('/api/'): return jsonify({'ok':False,'message':'請先登入會員'}),401
            return redirect(url_for('login_page', next=request.full_path))
        return fn(*args, **kwargs)
    return wrapper

def csrf_token_value():
    token = session.get('_csrf_token')
    if not token:
        token = secrets.token_urlsafe(32)
        session['_csrf_token'] = token
    return token

@app.before_request
def enforce_csrf():
    if request.method in {'POST', 'PUT', 'PATCH', 'DELETE'}:
        expected = session.get('_csrf_token')
        supplied = request.headers.get('X-CSRF-Token') or request.form.get('_csrf_token')
        if not expected or not supplied or not secrets.compare_digest(str(expected), str(supplied)):
            return jsonify({'ok': False, 'message': '安全驗證逾時，請重新整理頁面後再試'}), 403

@app.after_request
def audit_successful_mutations(response):
    if request.method in {'POST', 'PUT', 'PATCH', 'DELETE'} and 200 <= response.status_code < 400 and request.endpoint not in {'static'}:
        try:
            actor = session.get('admin_email') or session.get('store_email') or session.get('email') or 'anonymous'
            role = 'admin' if session.get('admin_email') else ('store' if session.get('store_email') else ('member' if session.get('email') else 'anonymous'))
            record = {'id': 'au' + secrets.token_hex(8), 'actor': actor, 'role': role,
                      'method': request.method, 'path': request.path, 'endpoint': request.endpoint or '',
                      'status': response.status_code, 'created_at': datetime.now().isoformat(timespec='seconds')}
            if db is not None:
                db.audit_logs.insert_one(record)
            else:
                data = load_demo(); data.setdefault('audit_logs', []).append(record)
                data['audit_logs'] = data['audit_logs'][-5000:]
                save_demo(data)
        except Exception as exc:
            app.logger.warning('Audit log write failed: %s', exc.__class__.__name__)
    return response

@app.context_processor
def inject_user():
    return {'member':current_user(), 'store_member': store_user(), 'admin_member': admin_user(), 'csrf_token': csrf_token_value()}

@app.route('/')
def home(): return render_template('index.html')
@app.route('/restaurants')
def restaurants_page(): return render_template('restaurants.html')
@app.route('/map')
def map_page(): return render_template('map.html')

@app.route('/login')
def login_page(): return render_template('login.html')
@app.route('/checkin')
@login_required
def checkin_page(): return render_template('checkin.html')
@app.route('/dashboard')
@login_required
def dashboard_page(): return render_template('dashboard.html')
@app.route('/diet')
@login_required
def diet_page(): return render_template('diet.html')
@app.route('/coupons')
def coupons_page(): return render_template('coupons.html')
@app.route('/badges')
@login_required
def badges_page(): return render_template('badges.html')
@app.route('/logout')
def logout(): session.clear(); return redirect(url_for('home'))

@app.route('/store/login')
def store_login_page(): return render_template('store_login.html')

@app.route('/admin/login')
def admin_login_page(): return render_template('admin_login.html')

@app.route('/admin')
@admin_required
def admin_dashboard_page(): return render_template('admin_dashboard.html')

@app.route('/admin/logout')
def admin_logout(): session.clear(); return redirect(url_for('admin_login_page'))

@app.route('/store')
@store_required
def store_dashboard_page(): return render_template('store_dashboard.html')

@app.route('/store/logout')
def store_logout(): session.clear(); return redirect(url_for('store_login_page'))

@app.get('/api/restaurants')
def api_restaurants():
    items=all_docs('restaurants','restaurants') or SEED_RESTAURANTS
    items=[x for x in items if not x.get('store_id') or (find_store_by_id(x.get('store_id')) or {}).get('active', True)]
    q=request.args.get('q','').strip().lower(); area=request.args.get('area','全部'); tag=request.args.get('tag','全部')
    filtered=[]
    for item in items:
        if q and q not in str(item.get('name','')).lower() and q not in str(item.get('description','')).lower(): continue
        if area!='全部' and item.get('area')!=area: continue
        if tag!='全部' and tag not in item.get('tags',[]): continue
        filtered.append(item)
    return jsonify({'ok':True,'items':filtered,'count':len(filtered)})

@app.get('/api/map/restaurants')
def api_map_restaurants():
    items = all_docs('restaurants', 'restaurants') or SEED_RESTAURANTS
    visible = []
    for item in items:
        if item.get('store_id') and not (find_store_by_id(item.get('store_id')) or {}).get('active', True): continue
        lat, lng = item.get('latitude'), item.get('longitude')
        if lat is None or lng is None: continue
        try: lat, lng = float(lat), float(lng)
        except (TypeError, ValueError): continue
        if -90 <= lat <= 90 and -180 <= lng <= 180:
            visible.append({'id': item.get('id'), 'name': item.get('name'), 'area': item.get('area'), 'address': item.get('address', ''), 'latitude': lat, 'longitude': lng, 'diet': item.get('diet', ''), 'price': item.get('price', 0), 'tags': item.get('tags', [])})
    return jsonify({'ok': True, 'items': visible, 'count': len(visible), 'message': 'OK'})

@app.get('/api/leaderboard')
def api_leaderboard():
    users = all_docs('users', 'users')
    rows = []
    for u in users:
        if not u.get('active', True): continue
        rows.append({'name': str(u.get('name', 'GreenBite 會員'))[:30], 'points': int(u.get('points', 0) or 0)})
    rows.sort(key=lambda x: x['points'], reverse=True)
    return jsonify({'ok': True, 'items': [{'rank': i + 1, **row} for i, row in enumerate(rows[:20])]})

@app.post('/api/register')
def api_register():
    body=request.get_json(silent=True) or {}; name=body.get('name','').strip(); email=body.get('email','').strip().lower(); password=body.get('password','')
    if not name or not email or len(password)<6: return jsonify({'ok':False,'message':'請填寫姓名、Email，密碼至少 6 個字元'}),400
    if find_user(email): return jsonify({'ok':False,'message':'此 Email 已經註冊'}),409
    user={'id':'u'+secrets.token_hex(8),'name':name,'email':email,'password':generate_password_hash(password),'points':0,'active':True,'created_at':datetime.now().isoformat(timespec='seconds')}
    save_user(user); csrf=session.get('_csrf_token'); session.clear(); session['_csrf_token']=csrf or secrets.token_urlsafe(32); session['email']=email
    return jsonify({'ok':True,'message':'註冊成功','user':{'name':name,'email':email,'points':0}})

@app.post('/api/login')
def api_login():
    body=request.get_json(silent=True) or {}; email=body.get('email','').strip().lower(); password=body.get('password','')
    user=find_user(email)
    if not user or not user.get('active', True) or not check_password_hash(user['password'],password): return jsonify({'ok':False,'message':'Email 或密碼錯誤，或帳號目前已停用'}),401
    csrf=session.get('_csrf_token'); session.clear(); session['_csrf_token']=csrf or secrets.token_urlsafe(32); session['email']=email
    return jsonify({'ok':True,'message':'登入成功','user':{'name':user['name'],'email':email,'points':user.get('points',0)}})

@app.get('/api/me')
@login_required
def api_me():
    u=current_user(); return jsonify({'ok':True,'user':{'name':u['name'],'email':u['email'],'points':u.get('points',0)}})

@app.post('/api/checkin')
@login_required
def api_checkin():
    body = request.get_json(silent=True) or {}
    pin = str(body.get('pin', '')).strip()
    if not pin.isdigit() or len(pin) != 6:
        return jsonify({'ok': False, 'message': '請輸入店家現場提供的 6 位數動態 PIN 碼'}), 400
    ip = request.headers.get('X-Forwarded-For', request.remote_addr or 'unknown').split(',')[0].strip()
    attempts = PIN_FAILURES[ip]; cutoff = time.time() - 300
    while attempts and attempts[0] < cutoff: attempts.popleft()
    if len(attempts) >= 8:
        return jsonify({'ok': False, 'message': '嘗試次數過多，請 5 分鐘後再試'}), 429
    now = datetime.now()
    pin_record = None
    if db is not None:
        candidates = db.store_pins.find({'status': 'active', 'expires_at': {'$gt': now.isoformat(timespec='seconds')}})
        for candidate in candidates:
            if check_password_hash(candidate.get('pin_hash', ''), pin):
                pin_record = candidate
                break
    else:
        data = load_demo()
        for candidate in data['store_pins']:
            if candidate.get('status') == 'active' and candidate.get('expires_at', '') > now.isoformat(timespec='seconds') and check_password_hash(candidate.get('pin_hash', ''), pin):
                pin_record = candidate
                break
    if not pin_record:
        attempts.append(time.time())
        return jsonify({'ok': False, 'message': 'PIN 碼無效或已過期，請向店家重新索取'}), 400
    PIN_FAILURES.pop(ip, None)
    email = session['email']; today = now.strftime('%Y-%m-%d')
    old = records_for('checkins', 'checkins', email)
    if any(x.get('date') == today for x in old):
        return jsonify({'ok': False, 'message': '今天已經打卡過囉，明天再來累積綠色行動！'}), 409
    store = find_store_by_id(pin_record.get('store_id'))
    if not store:
        return jsonify({'ok': False, 'message': '此 PIN 所屬店家已不存在，請聯絡店家'}), 400
    if not increment_pin_use(pin_record):
        return jsonify({'ok': False, 'message': '此 PIN 碼已達使用上限或已過期，請向店家重新索取'}), 400
    record = {'email': email, 'date': today, 'store_id': store['id'], 'store_name': store['name'], 'points': 10, 'created_at': now.isoformat(timespec='seconds')}
    add_record('checkins', record, 'checkins')
    user = current_user(); user['points'] = user.get('points', 0) + 10; save_user(user)
    return jsonify({'ok': True, 'message': f"成功於「{store['name']}」完成環保打卡！獲得 10 點綠積分", 'points': user['points'], 'checkins': len(old) + 1, 'store': store['name']})

def diet_date_value(value):
    if not value:
        return datetime.now().date().isoformat()
    try:
        return datetime.strptime(str(value), '%Y-%m-%d').date().isoformat()
    except ValueError:
        return None

def diet_summary_for(email, date_value):
    entries = [x for x in records_for('diet_logs', 'diet_logs', email) if x.get('date') == date_value]
    calories = round(sum(float(x.get('calories', 0) or 0) for x in entries))
    protein = round(sum(float(x.get('protein', 0) or 0) for x in entries), 1)
    return {
        'date': date_value,
        'calories': calories,
        'protein': protein,
        'count': len(entries),
        'entries': sorted(entries, key=lambda x: x.get('created_at', ''), reverse=True),
    }

@app.get('/api/diet')
@login_required
def api_diet_get():
    date_value = diet_date_value(request.args.get('date'))
    if not date_value:
        return jsonify({'ok': False, 'message': '日期格式請使用 YYYY-MM-DD'}), 400
    return jsonify({'ok': True, **diet_summary_for(session['email'], date_value)})

@app.post('/api/diet')
@login_required
def api_diet_add():
    body = request.get_json(silent=True) or {}
    restaurant_id = str(body.get('restaurant_id', '')).strip()
    date_value = diet_date_value(body.get('date'))
    meal = str(body.get('meal', '午餐')).strip()
    try:
        servings = float(body.get('servings', 1))
    except (TypeError, ValueError):
        return jsonify({'ok': False, 'message': '份數請輸入有效數字'}), 400
    if not date_value:
        return jsonify({'ok': False, 'message': '日期格式請使用 YYYY-MM-DD'}), 400
    if not 0.5 <= servings <= 10:
        return jsonify({'ok': False, 'message': '份數需介於 0.5 至 10 之間'}), 400
    if meal not in {'早餐', '午餐', '晚餐', '點心'}:
        return jsonify({'ok': False, 'message': '請選擇有效的餐別'}), 400

    restaurants = all_docs('restaurants', 'restaurants') or SEED_RESTAURANTS
    restaurants = [
        x for x in restaurants
        if not x.get('store_id') or (find_store_by_id(x.get('store_id')) or {}).get('active', True)
    ]
    item = next((x for x in restaurants if str(x.get('id')) == restaurant_id), None)
    if not item:
        return jsonify({'ok': False, 'message': '找不到指定的餐點，請重新選擇'}), 404

    try:
        per_calories = max(0, float(item.get('calories', 0) or 0))
        per_protein = max(0, float(item.get('protein', 0) or 0))
    except (TypeError, ValueError):
        return jsonify({'ok': False, 'message': '餐點營養資料格式錯誤'}), 400

    now = datetime.now()
    record = {
        'id': 'dl' + secrets.token_hex(8),
        'email': session['email'],
        'restaurant_id': item.get('id'),
        'restaurant_name': str(item.get('name', '餐點'))[:100],
        'meal': meal,
        'servings': servings,
        'calories': round(per_calories * servings),
        'protein': round(per_protein * servings, 1),
        'date': date_value,
        'created_at': now.isoformat(timespec='seconds'),
    }
    add_record('diet_logs', record, 'diet_logs')
    return jsonify({
        'ok': True,
        'message': '已新增飲食紀錄',
        'entry': record,
        **diet_summary_for(session['email'], date_value),
    }), 201

@app.delete('/api/diet/<entry_id>')
@login_required
def api_diet_delete(entry_id):
    email = session['email']
    if db is not None:
        result = db.diet_logs.delete_one({'id': entry_id, 'email': email})
        deleted = result.deleted_count
    else:
        data = load_demo()
        before = len(data.get('diet_logs', []))
        data['diet_logs'] = [
            x for x in data.get('diet_logs', [])
            if not (x.get('id') == entry_id and x.get('email') == email)
        ]
        deleted = before - len(data['diet_logs'])
        if deleted:
            save_demo(data)
    if not deleted:
        return jsonify({'ok': False, 'message': '找不到這筆飲食紀錄'}), 404
    return jsonify({'ok': True, 'message': '已刪除飲食紀錄'})

@app.get('/api/dashboard')
@login_required
def api_dashboard():
    email=session['email']; user=current_user(); checks=records_for('checkins','checkins',email); redemptions=records_for('redemptions','redemptions',email)
    count=len(checks); today=datetime.now().date().isoformat(); nutrition=diet_summary_for(email,today)
    return jsonify({'ok':True,'stats':{'points':user.get('points',0),'checkins':count,'co2':round(count*0.4,1),'plastic':count*3,'badges':sum(count>=b['need'] for b in SEED_BADGES),'today_calories':nutrition['calories'],'today_protein':nutrition['protein'],'today_meals':nutrition['count']},'weekly':[sum(1 for c in checks if datetime.fromisoformat(c['created_at']).weekday()==i) for i in range(7)],'redemptions':len(redemptions)})

def public_coupons():
    dynamic = all_docs('coupons', 'coupons')
    active = [c for c in dynamic if c.get('active', True) and int(c.get('stock', 0)) != 0]
    return SEED_COUPONS + active

@app.get('/api/coupons')
def api_coupons(): return jsonify({'ok':True,'items':public_coupons()})

@app.get('/api/my-redemptions')
@login_required
def api_my_redemptions():
    email = session['email']
    if db is not None: items = list(db.redemptions.find({'email': email}, {'_id': 0}))
    else: items = [x for x in load_demo()['redemptions'] if x.get('email') == email]
    return jsonify({'ok': True, 'items': sorted(items, key=lambda x: x.get('created_at',''), reverse=True)[:50]})

@app.post('/api/redeem/<coupon_id>')
@login_required
def api_redeem(coupon_id):
    coupon = next((c for c in public_coupons() if c['id'] == coupon_id), None)
    if not coupon: return jsonify({'ok':False,'message':'找不到此優惠券'}),404
    user=current_user(); cost=int(coupon.get('cost',0))
    if user.get('points',0)<cost: return jsonify({'ok':False,'message':'綠積分不足，繼續完成環保行動吧！'}),400
    if coupon.get('store_id'):
        if db is not None:
            reserved=db.coupons.update_one({'id':coupon_id,'store_id':coupon['store_id'],'active':True,'stock':{'$gt':0}},{'$inc':{'stock':-1}})
            if reserved.modified_count != 1: return jsonify({'ok':False,'message':'此優惠券已兌換完畢，請重新整理頁面'}),409
        else:
            data=load_demo(); reserved=False
            for c in data.get('coupons',[]):
                if c.get('id')==coupon_id and c.get('store_id')==coupon['store_id'] and c.get('active',True) and int(c.get('stock',0))>0:
                    c['stock']-=1; reserved=True; break
            if not reserved: return jsonify({'ok':False,'message':'此優惠券已兌換完畢，請重新整理頁面'}),409
            save_demo(data)
    user['points']-=cost; save_user(user)
    code=secrets.token_hex(4).upper()
    redemption={'id':'rd'+secrets.token_hex(8),'email':session['email'],'coupon_id':coupon_id,'coupon_name':coupon['name'],'store_id':coupon.get('store_id'),'store_name':coupon.get('store_name'),'code':code,'status':'unused','created_at':datetime.now().isoformat(timespec='seconds')}
    add_record('redemptions',redemption,'redemptions')
    return jsonify({'ok':True,'message':f'兌換成功！您的兌換碼：{code}','points':user['points'],'code':code})

@app.get('/api/badges')
@login_required
def api_badges():
    checks=records_for('checkins','checkins',session['email']); count=len(checks)
    return jsonify({'ok':True,'items':[dict(b,unlocked=count>=b['need'],progress=min(count,b['need'])) for b in SEED_BADGES]})

# ---------------- 店家管理與動態 PIN ----------------
def find_store_by_id(store_id):
    if db is not None: return db.stores.find_one({'id': store_id}, {'_id': 0})
    return next((x for x in load_demo()['stores'] if x.get('id') == store_id), None)

def increment_pin_use(pin_record):
    now_text = datetime.now().isoformat(timespec='seconds')
    if db is not None:
        result = db.store_pins.update_one({'_id': pin_record['_id'], 'status': 'active', 'uses': {'$lt': int(pin_record.get('max_uses', 1))}, 'expires_at': {'$gt': now_text}}, {'$inc': {'uses': 1}, '$set': {'last_used_at': now_text}})
        return result.modified_count == 1
    data = load_demo(); updated = False
    for item in data['store_pins']:
        if item.get('id') == pin_record.get('id') and item.get('status') == 'active' and int(item.get('uses', 0)) < int(item.get('max_uses', 1)) and item.get('expires_at', '') > now_text:
            item['uses'] = int(item.get('uses', 0)) + 1; item['last_used_at'] = now_text; updated = True; break
    save_demo(data)
    return updated

def clean_restaurant(body, existing=None):
    body = body or {}
    name = str(body.get('name', '')).strip()
    area = str(body.get('area', '')).strip()
    if not name or not area: raise ValueError('餐廳名稱與地區為必填欄位')
    tags = body.get('tags', [])
    if isinstance(tags, str): tags = [x.strip() for x in tags.split(',') if x.strip()]
    tags = [str(x).strip()[:20] for x in tags if str(x).strip()][:10]
    return {
        'id': (existing or {}).get('id', 'r' + secrets.token_hex(6)),
        'store_id': (existing or {}).get('store_id', store_user()['id']),
        'name': name[:80], 'area': area[:50], 'diet': str(body.get('diet', '健康餐盒')).strip()[:40],
        'tags': tags, 'calories': max(0, min(int(body.get('calories', 0) or 0), 5000)),
        'price': max(0, min(int(body.get('price', 0) or 0), 100000)),
        'protein': max(0, min(int(body.get('protein', 0) or 0), 500)),
        'description': str(body.get('description', '')).strip()[:500],
        'image': str(body.get('image', '')).strip()[:500]
    }

@app.post('/api/store/login')
def api_store_login():
    body = request.get_json(silent=True) or {}; email = str(body.get('email', '')).strip().lower(); password = str(body.get('password', ''))
    store = find_store(email)
    if not store or not store.get('active', True) or not check_password_hash(store.get('password', ''), password):
        return jsonify({'ok': False, 'message': '店家帳號或密碼錯誤，或帳號目前已停用'}), 401
    csrf=session.get('_csrf_token'); session.clear(); session['_csrf_token']=csrf or secrets.token_urlsafe(32); session['store_email'] = email
    return jsonify({'ok': True, 'message': '店家登入成功', 'store': {'name': store['name'], 'email': email}})

@app.get('/api/store/me')
@store_required
def api_store_me():
    s = store_user(); return jsonify({'ok': True, 'store': {'id': s['id'], 'name': s['name'], 'email': s['email']}})

@app.get('/api/store/restaurants')
@store_required
def api_store_restaurants():
    s = store_user(); items = all_docs('restaurants', 'restaurants')
    return jsonify({'ok': True, 'items': [x for x in items if x.get('store_id') == s['id']]})

@app.post('/api/store/restaurants')
@store_required
def api_store_create_restaurant():
    try: item = clean_restaurant(request.get_json(silent=True))
    except (ValueError, TypeError): return jsonify({'ok': False, 'message': '請檢查餐廳欄位與數字格式'}), 400
    if db is not None: db.restaurants.insert_one(item)
    else: add_record('restaurants', item, 'restaurants')
    return jsonify({'ok': True, 'message': '餐廳資料已新增', 'item': item}), 201

@app.put('/api/store/restaurants/<restaurant_id>')
@store_required
def api_store_update_restaurant(restaurant_id):
    s = store_user(); existing = next((x for x in all_docs('restaurants', 'restaurants') if x.get('id') == restaurant_id and x.get('store_id') == s['id']), None)
    if not existing: return jsonify({'ok': False, 'message': '找不到此店家的餐廳資料'}), 404
    try: item = clean_restaurant(request.get_json(silent=True), existing)
    except (ValueError, TypeError): return jsonify({'ok': False, 'message': '請檢查餐廳欄位與數字格式'}), 400
    if db is not None: db.restaurants.replace_one({'id': restaurant_id, 'store_id': s['id']}, item)
    else:
        data = load_demo(); data['restaurants'] = [item if x.get('id') == restaurant_id and x.get('store_id') == s['id'] else x for x in data['restaurants']]; save_demo(data)
    return jsonify({'ok': True, 'message': '餐廳資料已更新', 'item': item})

@app.delete('/api/store/restaurants/<restaurant_id>')
@store_required
def api_store_delete_restaurant(restaurant_id):
    s = store_user()
    if db is not None: result = db.restaurants.delete_one({'id': restaurant_id, 'store_id': s['id']}); deleted = result.deleted_count
    else:
        data = load_demo(); before = len(data['restaurants']); data['restaurants'] = [x for x in data['restaurants'] if not (x.get('id') == restaurant_id and x.get('store_id') == s['id'])]; save_demo(data); deleted = before - len(data['restaurants'])
    if not deleted: return jsonify({'ok': False, 'message': '找不到此店家的餐廳資料'}), 404
    return jsonify({'ok': True, 'message': '餐廳資料已刪除'})

@app.post('/api/store/pins')
@store_required
def api_store_generate_pin():
    s = store_user(); body = request.get_json(silent=True) or {}
    try: minutes = int(body.get('minutes', 10)); max_uses = int(body.get('max_uses', 30))
    except (TypeError, ValueError): return jsonify({'ok': False, 'message': '有效時間及使用上限必須為數字'}), 400
    if not 1 <= minutes <= 60 or not 1 <= max_uses <= 500: return jsonify({'ok': False, 'message': '有效時間限 1–60 分鐘，使用上限限 1–500 次'}), 400
    pin = f"{secrets.randbelow(1000000):06d}"; now = datetime.now(); expires = now + __import__('datetime').timedelta(minutes=minutes)
    record = {'id': 'p' + secrets.token_hex(8), 'store_id': s['id'], 'store_name': s['name'], 'pin_hash': generate_password_hash(pin), 'created_at': now.isoformat(timespec='seconds'), 'expires_at': expires.isoformat(timespec='seconds'), 'status': 'active', 'uses': 0, 'max_uses': max_uses}
    if db is not None: db.store_pins.insert_one(record)
    else: add_record('store_pins', record, 'store_pins')
    checkin_url = (os.getenv('PUBLIC_BASE_URL','').rstrip('/') + url_for('checkin_page', pin=pin)) if os.getenv('PUBLIC_BASE_URL','').strip() else url_for('checkin_page', pin=pin, _external=True)
    qr = qrcode.QRCode(box_size=7, border=3); qr.add_data(checkin_url); qr.make(fit=True)
    image = qr.make_image(fill_color='#245f38', back_color='white')
    buffer = io.BytesIO(); image.save(buffer, format='PNG')
    qr_data = 'data:image/png;base64,' + base64.b64encode(buffer.getvalue()).decode('ascii')
    return jsonify({'ok': True, 'message': '動態 PIN 已產生，請提供給現場顧客', 'pin': pin, 'expires_at': record['expires_at'], 'max_uses': max_uses, 'checkin_url': checkin_url, 'qr_data': qr_data})

@app.get('/api/store/pins')
@store_required
def api_store_list_pins():
    s = store_user()
    if db is not None: records = list(db.store_pins.find({'store_id': s['id']}, {'_id': 0, 'pin_hash': 0}))
    else: records = [x for x in load_demo()['store_pins'] if x.get('store_id') == s['id']]
    now_text = datetime.now().isoformat(timespec='seconds')
    items = []
    for item in sorted(records, key=lambda x: x.get('created_at', ''), reverse=True)[:20]:
        status = item.get('status', 'active')
        if status == 'active' and item.get('expires_at', '') <= now_text: status = 'expired'
        items.append({'id': item.get('id'), 'created_at': item.get('created_at'), 'expires_at': item.get('expires_at'), 'uses': item.get('uses', 0), 'max_uses': item.get('max_uses', 1), 'status': status})
    return jsonify({'ok': True, 'items': items})

@app.delete('/api/store/pins/<pin_id>')
@store_required
def api_store_revoke_pin(pin_id):
    s = store_user()
    if db is not None:
        result = db.store_pins.update_one({'id': pin_id, 'store_id': s['id'], 'status': 'active'}, {'$set': {'status': 'revoked', 'revoked_at': datetime.now().isoformat(timespec='seconds')}})
        changed = result.modified_count
    else:
        data = load_demo(); changed = 0
        for item in data['store_pins']:
            if item.get('id') == pin_id and item.get('store_id') == s['id'] and item.get('status') == 'active':
                item['status'] = 'revoked'; item['revoked_at'] = datetime.now().isoformat(timespec='seconds'); changed = 1; break
        save_demo(data)
    if not changed: return jsonify({'ok': False, 'message': 'PIN 不存在或已失效'}), 404
    return jsonify({'ok': True, 'message': 'PIN 已停用，無法再用於打卡'})

@app.get('/api/store/checkins')
@store_required
def api_store_checkins():
    s = store_user(); date = request.args.get('date', datetime.now().strftime('%Y-%m-%d'))
    if db is not None: items = list(db.checkins.find({'store_id': s['id'], 'date': date}, {'_id': 0, 'email': 0}))
    else: items = [x for x in load_demo()['checkins'] if x.get('store_id') == s['id'] and x.get('date') == date]
    return jsonify({'ok': True, 'count': len(items), 'items': items})

@app.get('/api/store/summary')
@store_required
def api_store_summary():
    s = store_user(); items = all_docs('restaurants', 'restaurants'); checks = records_for_store_checkins(s['id'])
    today = datetime.now().strftime('%Y-%m-%d')
    return jsonify({'ok': True, 'summary': {'restaurants': sum(x.get('store_id') == s['id'] for x in items), 'today_checkins': sum(x.get('date') == today for x in checks), 'total_checkins': len(checks)}})

def records_for_store_checkins(store_id):
    if db is not None: return list(db.checkins.find({'store_id': store_id}, {'_id': 0}))
    return [x for x in load_demo()['checkins'] if x.get('store_id') == store_id]


# ---------------- 店家優惠券與兌換核銷 ----------------
def clean_coupon(body, existing=None):
    body = body or {}
    name = str(body.get('name','')).strip()
    try:
        cost = int(body.get('cost', 0)); stock = int(body.get('stock', 0))
    except (TypeError, ValueError): raise ValueError('積分及庫存必須為整數')
    if not name or cost < 1 or not 0 <= stock <= 100000:
        raise ValueError('請填寫優惠券名稱，積分需大於 0，庫存不可小於 0')
    s = store_user()
    return {'id': (existing or {}).get('id', 'cp'+secrets.token_hex(6)), 'store_id': s['id'], 'store_name': s['name'],
            'name': name[:80], 'description': str(body.get('description','')).strip()[:300],
            'cost': cost, 'discount': str(body.get('discount','')).strip()[:80], 'stock': stock,
            'active': bool(body.get('active', True)), 'created_at': (existing or {}).get('created_at', datetime.now().isoformat(timespec='seconds'))}

@app.get('/api/store/coupons')
@store_required
def api_store_coupons():
    s=store_user(); items=[c for c in all_docs('coupons','coupons') if c.get('store_id')==s['id']]
    return jsonify({'ok':True,'items':items})

@app.post('/api/store/coupons')
@store_required
def api_store_create_coupon():
    try: item=clean_coupon(request.get_json(silent=True))
    except (ValueError,TypeError): return jsonify({'ok':False,'message':'優惠券資料格式錯誤'}),400
    if db is not None: db.coupons.insert_one(item)
    else: add_record('coupons',item,'coupons')
    return jsonify({'ok':True,'message':'優惠券已新增','item':item}),201

@app.put('/api/store/coupons/<coupon_id>')
@store_required
def api_store_update_coupon(coupon_id):
    s=store_user(); old=next((c for c in all_docs('coupons','coupons') if c.get('id')==coupon_id and c.get('store_id')==s['id']),None)
    if not old: return jsonify({'ok':False,'message':'找不到此優惠券'}),404
    try: item=clean_coupon(request.get_json(silent=True),old)
    except (ValueError,TypeError): return jsonify({'ok':False,'message':'優惠券資料格式錯誤'}),400
    if db is not None: db.coupons.replace_one({'id':coupon_id,'store_id':s['id']},item)
    else:
        data=load_demo(); data['coupons']=[item if c.get('id')==coupon_id and c.get('store_id')==s['id'] else c for c in data.get('coupons',[])]; save_demo(data)
    return jsonify({'ok':True,'message':'優惠券已更新','item':item})

@app.delete('/api/store/coupons/<coupon_id>')
@store_required
def api_store_delete_coupon(coupon_id):
    s=store_user()
    if db is not None: deleted=db.coupons.delete_one({'id':coupon_id,'store_id':s['id']}).deleted_count
    else:
        data=load_demo(); before=len(data.get('coupons',[])); data['coupons']=[c for c in data.get('coupons',[]) if not(c.get('id')==coupon_id and c.get('store_id')==s['id'])]; save_demo(data); deleted=before-len(data.get('coupons',[]))
    if not deleted: return jsonify({'ok':False,'message':'找不到此優惠券'}),404
    return jsonify({'ok':True,'message':'優惠券已刪除'})

@app.post('/api/store/redeem/verify')
@store_required
def api_store_verify_redemption():
    s=store_user(); body=request.get_json(silent=True) or {}; code=str(body.get('code','')).strip().upper()
    if not code: return jsonify({'ok':False,'message':'請輸入會員提供的兌換碼'}),400
    now=datetime.now().isoformat(timespec='seconds')
    if db is not None:
        record=db.redemptions.find_one({'code':code,'store_id':s['id']})
        if not record: return jsonify({'ok':False,'message':'找不到此店家的兌換紀錄'}),404
        result=db.redemptions.update_one({'_id':record['_id'],'status':'unused'},{'$set':{'status':'redeemed','redeemed_at':now,'verified_by':s['email']}})
        if result.modified_count != 1: return jsonify({'ok':False,'message':'此兌換碼已使用或失效'}),409
        return jsonify({'ok':True,'message':'核銷成功','coupon_name':record.get('coupon_name'),'redeemed_at':now})
    data=load_demo(); record=next((r for r in data['redemptions'] if r.get('code')==code and r.get('store_id')==s['id']),None)
    if not record: return jsonify({'ok':False,'message':'找不到此店家的兌換紀錄'}),404
    if record.get('status')!='unused': return jsonify({'ok':False,'message':'此兌換碼已使用或失效'}),409
    record['status']='redeemed'; record['redeemed_at']=now; record['verified_by']=s['email']; save_demo(data)
    return jsonify({'ok':True,'message':'核銷成功','coupon_name':record.get('coupon_name'),'redeemed_at':now})

# ---------------- 管理者後台 ----------------
@app.post('/api/admin/login')
def api_admin_login():
    body=request.get_json(silent=True) or {}; email=str(body.get('email','')).strip().lower(); password=str(body.get('password',''))
    admin=find_admin(email)
    if not admin or not admin.get('active',True) or not check_password_hash(admin.get('password',''),password):
        return jsonify({'ok':False,'message':'管理者帳號或密碼錯誤'}),401
    csrf=session.get('_csrf_token'); session.clear(); session['_csrf_token']=csrf or secrets.token_urlsafe(32); session['admin_email']=email
    return jsonify({'ok':True,'message':'管理者登入成功','admin':{'name':admin.get('name','系統管理員'),'email':email}})

@app.get('/api/admin/overview')
@admin_required
def api_admin_overview():
    users=all_docs('users','users'); stores=all_docs('stores','stores'); restaurants=all_docs('restaurants','restaurants'); checks=all_docs('checkins','checkins'); coupons=all_docs('coupons','coupons'); redemptions=all_docs('redemptions','redemptions')
    today=datetime.now().strftime('%Y-%m-%d')
    return jsonify({'ok':True,'summary':{'users':len(users),'stores':len(stores),'active_stores':sum(x.get('active',True) for x in stores),'restaurants':len(restaurants),'today_checkins':sum(x.get('date')==today for x in checks),'total_checkins':len(checks),'store_coupons':len(coupons),'redemptions':len(redemptions)}})

@app.get('/api/admin/stores')
@admin_required
def api_admin_stores():
    items=all_docs('stores','stores')
    return jsonify({'ok':True,'items':[{'id':x.get('id'),'name':x.get('name'),'email':x.get('email'),'active':x.get('active',True),'created_at':x.get('created_at')} for x in items]})

@app.patch('/api/admin/stores/<store_id>')
@admin_required
def api_admin_update_store(store_id):
    body=request.get_json(silent=True) or {}; active=body.get('active')
    if not isinstance(active,bool): return jsonify({'ok':False,'message':'active 必須是 true 或 false'}),400
    if db is not None: changed=db.stores.update_one({'id':store_id},{'$set':{'active':active}}).matched_count
    else:
        data=load_demo(); changed=0
        for st in data['stores']:
            if st.get('id')==store_id: st['active']=active; changed=1; break
        save_demo(data)
    if not changed: return jsonify({'ok':False,'message':'找不到此店家'}),404
    return jsonify({'ok':True,'message':'店家狀態已更新'})

@app.get('/api/admin/checkins')
@admin_required
def api_admin_checkins():
    date=request.args.get('date','')
    items=all_docs('checkins','checkins')
    if date: items=[x for x in items if x.get('date')==date]
    return jsonify({'ok':True,'count':len(items),'items':sorted(items,key=lambda x:x.get('created_at',''),reverse=True)[:200]})

@app.get('/api/admin/users')
@admin_required
def api_admin_users():
    items = all_docs('users', 'users')
    safe_items = [{'id': x.get('id', ''), 'name': x.get('name', ''), 'email': x.get('email', ''),
                   'points': int(x.get('points', 0)), 'active': x.get('active', True),
                   'created_at': x.get('created_at', '')} for x in items]
    return jsonify({'ok': True, 'items': safe_items})

@app.patch('/api/admin/users/<user_email>')
@admin_required
def api_admin_update_user(user_email):
    body = request.get_json(silent=True) or {}; active = body.get('active')
    if not isinstance(active, bool):
        return jsonify({'ok': False, 'message': 'active 必須是 true 或 false'}), 400
    email = user_email.strip().lower()
    if db is not None:
        changed = db.users.update_one({'email': email}, {'$set': {'active': active}}).matched_count
    else:
        data = load_demo(); changed = 0
        for user in data['users']:
            if user.get('email', '').lower() == email:
                user['active'] = active; changed = 1; break
        save_demo(data)
    if not changed:
        return jsonify({'ok': False, 'message': '找不到此會員'}), 404
    return jsonify({'ok': True, 'message': '會員狀態已更新'})

@app.get('/api/admin/analytics/monthly')
@admin_required
def api_admin_monthly_analytics():
    checks = all_docs('checkins', 'checkins')
    redemptions = all_docs('redemptions', 'redemptions')
    months = []
    for offset in range(5, -1, -1):
        now = datetime.now()
        year = now.year; month = now.month - offset
        while month <= 0:
            month += 12; year -= 1
        key = f'{year:04d}-{month:02d}'
        month_checks = [x for x in checks if str(x.get('date', x.get('created_at', '')))[:7] == key]
        month_redemptions = [x for x in redemptions if str(x.get('created_at', ''))[:7] == key]
        months.append({'month': key, 'checkins': len(month_checks),
                       'points': sum(int(x.get('points', 0)) for x in month_checks),
                       'redemptions': len(month_redemptions)})
    return jsonify({'ok': True, 'items': months,
                    'note': '減碳與減塑數據為課堂展示估算，非第三方查證結果'})

@app.get('/api/admin/audit-logs')
@admin_required
def api_admin_audit_logs():
    if db is not None:
        items = list(db.audit_logs.find({}, {'_id': 0}).sort('created_at', -1).limit(200))
    else:
        items = sorted(load_demo().get('audit_logs', []), key=lambda x: x.get('created_at', ''), reverse=True)[:200]
    return jsonify({'ok': True, 'items': items})

def csv_safe(value):
    value = '' if value is None else str(value)
    return "'" + value if value.startswith(('=', '+', '-', '@', '\t', '\r')) else value

@app.get('/api/admin/export/checkins.csv')
@admin_required
def api_admin_export_checkins():
    rows = all_docs('checkins', 'checkins')
    output = io.StringIO(); writer = csv.writer(output)
    writer.writerow(['日期', '建立時間', '會員Email', '店家名稱', '積分'])
    for x in sorted(rows, key=lambda z: z.get('created_at', ''), reverse=True):
        writer.writerow([csv_safe(x.get('date')), csv_safe(x.get('created_at')), csv_safe(x.get('email')),
                         csv_safe(x.get('store_name')), int(x.get('points', 0))])
    return Response('\ufeff' + output.getvalue(), mimetype='text/csv; charset=utf-8',
                    headers={'Content-Disposition': 'attachment; filename=greenbite_checkins.csv'})

@app.get('/api/admin/export/redemptions.csv')
@admin_required
def api_admin_export_redemptions():
    rows = all_docs('redemptions', 'redemptions')
    output = io.StringIO(); writer = csv.writer(output)
    writer.writerow(['建立時間', '會員Email', '優惠券', '店家', '狀態', '核銷時間'])
    for x in sorted(rows, key=lambda z: z.get('created_at', ''), reverse=True):
        writer.writerow([csv_safe(x.get('created_at')), csv_safe(x.get('email')), csv_safe(x.get('coupon_name')),
                         csv_safe(x.get('store_name')), csv_safe(x.get('status')), csv_safe(x.get('redeemed_at'))])
    return Response('\ufeff' + output.getvalue(), mimetype='text/csv; charset=utf-8',
                    headers={'Content-Disposition': 'attachment; filename=greenbite_redemptions.csv'})

@app.get('/health')
def health(): return jsonify({'ok':True,'service':'GreenBite','database':'MongoDB' if db is not None else 'JSON demo mode','checks':{'database_connected':db is not None,'csrf_enabled':True,'audit_logging':True}})

if __name__=='__main__':
    app.run(debug=os.getenv('FLASK_DEBUG', '0') == '1', host=os.getenv('HOST', '127.0.0.1'), port=int(os.getenv('PORT', '5000')))