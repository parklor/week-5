"""Create a GreenBite partner store account. Run: python create_store.py"""
import os
from datetime import datetime
from pathlib import Path
from getpass import getpass
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash
from pymongo import MongoClient
from pymongo.errors import ServerSelectionTimeoutError
import json, secrets

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / '.env')
name = input('店家名稱：').strip()
email = input('店家登入 Email：').strip().lower()
password = getpass('設定密碼（至少 8 碼）：')
if not name or '@' not in email or len(password) < 8:
    raise SystemExit('資料格式不正確：店家名稱必填、Email 格式需正確、密碼至少 8 碼。')
store = {'id': 'store-' + secrets.token_hex(6), 'name': name, 'email': email, 'password': generate_password_hash(password), 'created_at': datetime.now().isoformat(timespec='seconds')}
uri = os.getenv('MONGO_URI', 'mongodb://localhost:27017/')
try:
    client = MongoClient(uri, serverSelectionTimeoutMS=1200); client.admin.command('ping')
    db = client[os.getenv('MONGO_DB', 'greenbite')]
    if db.stores.find_one({'email': email}): raise SystemExit('此 Email 已有店家帳號。')
    db.stores.insert_one(store); client.close()
    print('店家帳號已建立於 MongoDB。')
except ServerSelectionTimeoutError:
    path = BASE_DIR / 'data' / 'demo_data.json'; path.parent.mkdir(parents=True, exist_ok=True)
    data = json.loads(path.read_text(encoding='utf-8')) if path.exists() else {'users': [], 'stores': [], 'store_pins': [], 'restaurants': [], 'checkins': [], 'redemptions': []}
    data.setdefault('stores', [])
    if any(x.get('email') == email for x in data['stores']): raise SystemExit('此 Email 已有店家帳號。')
    data['stores'].append(store); path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    print('店家帳號已建立於 JSON 展示資料。')
print('完成。請將帳號 Email 與密碼安全提供給該店家。')
