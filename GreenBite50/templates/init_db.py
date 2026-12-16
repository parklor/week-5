import os
from datetime import datetime
from dotenv import load_dotenv
from pymongo import MongoClient
from werkzeug.security import generate_password_hash
from app import SEED_RESTAURANTS

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, '.env'))
client = MongoClient(os.getenv('MONGO_URI', 'mongodb://localhost:27017/'))
db = client[os.getenv('MONGO_DB', 'greenbite')]

if db.restaurants.count_documents({}) == 0:
    db.restaurants.insert_many(SEED_RESTAURANTS)
    print(f'已新增 {len(SEED_RESTAURANTS)} 筆餐廳示範資料')
else:
    print('餐廳資料已存在，略過初始化')

store_email = os.getenv('DEMO_STORE_EMAIL', 'store@greenbite.demo').lower()
store_password = os.getenv('DEMO_STORE_PASSWORD', 'GreenBiteStore123!')
if not db.stores.find_one({'email': store_email}):
    db.stores.insert_one({
        'id': 'store-demo-001', 'name': 'GreenBite 示範合作店家',
        'email': store_email, 'password': generate_password_hash(store_password),
        'created_at': datetime.now().isoformat(timespec='seconds')
    })
    print(f'已建立示範店家帳號：{store_email}')
else:
    print('示範店家帳號已存在，略過建立')

for collection in ['checkins', 'redemptions', 'store_pins', 'coupons', 'admins']:
    db[collection].create_index('email') if collection != 'store_pins' else db[collection].create_index([('store_id', 1), ('status', 1), ('expires_at', 1)])
db.users.create_index('email', unique=True)
db.checkins.create_index([('email', 1), ('date', 1)], unique=True)
db.stores.create_index('email', unique=True)
db.admins.create_index('email', unique=True)
db.coupons.create_index('id', unique=True)
db.redemptions.create_index('code', unique=True, sparse=True)
db.restaurants.create_index('id', unique=True)
print('GreenBite MongoDB 初始化完成')
client.close()
