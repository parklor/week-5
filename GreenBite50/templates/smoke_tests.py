"""GreenBite basic route/security smoke tests. Run: python smoke_tests.py"""
import os
os.environ.setdefault('FLASK_DEBUG', '0')
import app as gb
import re

def run():
    gb.app.config.update(TESTING=True, SECRET_KEY='test-only-secret')
    client = gb.app.test_client()
    checks = []
    r = client.get('/'); checks.append(('首頁', r.status_code == 200, r.status_code))
    r = client.get('/restaurants'); checks.append(('餐廳頁', r.status_code == 200, r.status_code))
    r = client.get('/health'); checks.append(('健康檢查', r.status_code == 200 and r.json.get('ok'), r.status_code))
    # Unsafe request without CSRF header must be rejected before reaching business logic.
    r = client.post('/api/login', json={'email':'nobody@example.com','password':'wrong'})
    checks.append(('CSRF 防護', r.status_code == 403, r.status_code))
    # Admin endpoints must reject unauthenticated requests.
    r = client.get('/api/admin/users'); checks.append(('管理者權限保護', r.status_code == 401, r.status_code))
    # Obtain the CSRF token rendered into the login page, then verify the request passes CSRF.
    page = client.get('/login')
    match = re.search(rb'name=\"csrf-token\" content=\"([^\"]+)', page.data)
    token = match.group(1).decode() if match else ''
    checks.append(('登入頁可正常載入並提供 CSRF Token', page.status_code == 200 and bool(token), page.status_code))
    r = client.post('/api/login', json={'email':'nobody@example.com','password':'wrong'}, headers={'X-CSRF-Token': token})
    checks.append(('合法 CSRF 請求可進入登入驗證', r.status_code == 401, r.status_code))
    for name, ok, detail in checks:
        print(('PASS' if ok else 'FAIL') + f' | {name} | {detail}')
    failed = [x for x in checks if not x[1]]
    print(f'\n測試結果：{len(checks)-len(failed)}/{len(checks)} 通過')
    return 1 if failed else 0

if __name__ == '__main__':
    raise SystemExit(run())
