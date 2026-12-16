import os, secrets
from datetime import datetime
from getpass import getpass
from pathlib import Path
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash
from pymongo import MongoClient

BASE=Path(__file__).resolve().parent
load_dotenv(BASE/'.env')
email=input('管理者 Email：').strip().lower()
name=input('管理者名稱：').strip() or '系統管理員'
password=getpass('管理者密碼（至少 12 字元）：')
if '@' not in email or len(password)<12: raise SystemExit('Email 格式或密碼長度不符合要求。')
record={'id':'a'+secrets.token_hex(8),'name':name,'email':email,'password':generate_password_hash(password),'active':True,'created_at':datetime.now().isoformat(timespec='seconds')}
uri=os.getenv('MONGO_URI','mongodb://localhost:27017/')
try:
    client=MongoClient(uri,serverSelectionTimeoutMS=1500); client.admin.command('ping'); db=client[os.getenv('MONGO_DB','greenbite')]
    if db.admins.find_one({'email':email}): raise SystemExit('此管理者 Email 已存在。')
    db.admins.insert_one(record); client.close(); print('管理者帳號已建立於 MongoDB。')
except Exception as exc:
    if exc.__class__.__name__=='SystemExit': raise
    import json
    path=BASE/'data'/'demo_data.json'; path.parent.mkdir(exist_ok=True)
    data=json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
    data.setdefault('admins',[])
    if any(x.get('email')==email for x in data['admins']): raise SystemExit('此管理者 Email 已存在。')
    data['admins'].append(record); path.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    print('MongoDB 無法連線，管理者帳號已建立於本機 JSON 展示資料。')
