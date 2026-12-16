# GreenBite｜吃綠不吃虧

以 Flask + MongoDB + Bootstrap 5 + JavaScript + Chart.js 製作的永續飲食平台課堂 MVP。視覺採森活綠、淺綠漸層、白色圓角卡片與柔和陰影。包含會員端、店家管理端、動態 PIN 與 QR Code 打卡、餐廳管理、店家優惠券 CRUD、優惠券核銷、管理者後台、積分、即時儀表板與徽章。

> 本專案是課堂展示與開發用 MVP。JSON 備援適合單機展示；多人同時操作請使用 MongoDB。正式上線前仍須完成 HTTPS、CSRF、正式密碼政策、登入限速、稽核紀錄、個資告知與資安測試。

## 1. 技術與需求
- Python 3.10 以上（建議 3.11/3.12）
- Flask 3.1
- MongoDB Community Server（建議；未連線時可用本機 JSON 模式）
- Bootstrap 5、jQuery、JavaScript、Chart.js
- Chrome / Edge

## 2. Windows 安裝與啟動
1. 解壓縮 `GreenBite.zip`。
2. 安裝 Python，勾選 **Add Python to PATH**。
3. 在 `GreenBite` 專案資料夾開啟終端機。
4. 建立虛擬環境：
   ```powershell
   py -m venv .venv
   ```
5. 啟動：
   ```powershell
   .venv\Scripts\activate
   ```
6. 安裝套件：
   ```powershell
   pip install -r requirements.txt
   ```
7. 複製環境設定：
   ```powershell
   copy .env.example .env
   ```
8. 若使用 MongoDB，先啟動 MongoDB 服務，再初始化：
   ```powershell
   python init_db.py
   ```
   若未啟動 MongoDB，程式會切換本機 `data/demo_data.json` 展示模式；店家示範帳號會在首次登入時建立。
9. 啟動網站：
   ```powershell
   python app.py
   ```
10. 瀏覽器開啟 `http://127.0.0.1:5000`。

## 3. 會員端展示流程
1. 進入首頁，點「綠食餐廳」。
2. 搜尋餐廳名稱，測試地區、低卡、高蛋白、素食、環保餐盒等篩選。
3. 先註冊一般會員，再登入。
4. 進入「環保打卡」，輸入店家管理端剛產生的 6 位數 PIN。
5. 成功打卡獲得 10 點；同一會員每天最多成功打卡一次。
6. 到個人中心查看積分、打卡次數與估算統計；至優惠券商城兌換；至城市徽章查看任務。

## 4. 店家管理端展示流程
1. 首頁導覽列點「店家專區」，或直接開啟 `http://127.0.0.1:5000/store/login`。
2. 課堂展示帳號：
   - 帳號：`store@greenbite.demo`
   - 密碼：`GreenBiteStore123!`
3. 進入店家管理中心，可新增、編輯、刪除「該店家帳號所擁有」的餐廳資料。
4. 若要建立其他合作店家帳號，在終端機執行 `python create_store.py`，依提示輸入店家名稱、Email 及密碼；程式會依 MongoDB 連線狀態寫入 MongoDB 或本機 JSON。
5. 在「產生現場動態 PIN」設定有效分鐘數（1–60）及使用上限（1–500），按下產生。
6. 系統產生 6 位數 PIN，僅在產生當下顯示一次；後端只保存雜湊值，不保存明碼。
7. 將 PIN 提供給現場顧客。顧客登入會員後輸入 PIN，系統檢查有效期限、店家狀態及使用上限。
8. 店家後台可查看最近 20 組 PIN 的狀態與使用次數，必要時可手動停用；也可依日期查看該店家的打卡紀錄及每日統計。

**重要：** 示範帳號密碼只能用於課堂展示。正式部署前請更改 `.env` 的 `DEMO_STORE_PASSWORD`，並建立正式店家帳號管理流程。若 MongoDB 已經建立舊帳號，修改環境變數不會自動改寫既有密碼。

## 5. 動態 PIN 規則
- 每次由店家登入後台產生 6 位數隨機 PIN。
- PIN 有效期限可設定 1–60 分鐘。
- PIN 使用次數可設定 1–500 次。
- 後端只儲存 PIN 雜湊值；逾期或達使用上限即不能再打卡。
- PIN 輸入錯誤有簡易 IP 暫時限制（5 分鐘內最多 8 次錯誤）。此限制存在單一 Flask 程序記憶體中，正式多工部署應改用 Redis 或資料庫限流。
- 每位會員每天全平台最多打卡一次，成功增加 10 點。
- PIN 是短效現場驗證碼，正式營運可再搭配 QR Code、店家裝置登入、位置驗證與稽核紀錄。

## 6. API 清單
| 方法 | 路徑 | 用途 |
|---|---|---|
| GET | `/api/restaurants` | 餐廳搜尋及篩選（q、area、tag） |
| POST | `/api/register` | 會員註冊 |
| POST | `/api/login` | 會員登入 |
| GET | `/api/me` | 取得會員資料 |
| POST | `/api/checkin` | 以有效動態 PIN 打卡、增加積分 |
| GET | `/api/dashboard` | 會員儀表板統計 |
| GET | `/api/coupons` | 優惠券列表 |
| POST | `/api/redeem/<coupon_id>` | 兌換優惠券 |
| GET | `/api/badges` | 徽章及進度 |
| POST | `/api/store/login` | 店家登入 |
| CLI | `python create_store.py` | 建立額外店家帳號 |
| GET | `/api/store/me` | 店家帳號資訊 |
| GET | `/api/store/restaurants` | 查詢該店家餐廳 |
| POST | `/api/store/restaurants` | 新增餐廳 |
| PUT | `/api/store/restaurants/<id>` | 編輯餐廳 |
| DELETE | `/api/store/restaurants/<id>` | 刪除餐廳 |
| POST | `/api/store/pins` | 產生動態 PIN |
| GET | `/api/store/pins` | 查看最近 20 組 PIN 狀態 |
| DELETE | `/api/store/pins/<pin_id>` | 停用指定 PIN |
| GET | `/api/store/checkins?date=YYYY-MM-DD` | 查詢該店家指定日期打卡紀錄 |
| GET | `/api/store/summary` | 店家統計 |
| GET | `/health` | 查看服務與資料庫模式 |
| GET | `/admin/login` | 管理者登入頁 |
| GET | `/admin` | 管理者後台 |

## 7. 資料庫集合
- `users`：會員帳號、密碼雜湊、積分。
- `stores`：店家帳號、密碼雜湊、店家識別碼及啟用狀態。
- `admins`：管理者帳號、密碼雜湊及啟用狀態。
- `coupons`：店家建立的優惠券、積分成本、庫存及啟用狀態。
- `restaurants`：餐廳資料及 `store_id` 擁有者。
- `store_pins`：動態 PIN 雜湊、期限、使用上限與使用次數。
- `checkins`：會員、店家、日期、積分及時間。
- `redemptions`：優惠券兌換紀錄、兌換碼及核銷狀態。

## 8. 減碳及減塑數據說明
目前會員儀表板的減碳量（每次 0.4 kg CO₂e）及減少塑膠量（每次 3 個）為課堂展示假設，不代表經第三方查證的實際碳盤查數據。報告中應標示「估算值／示範值」。

## 9. 常見問題
- `py` 無法辨識：重新安裝 Python 並勾選 Add Python to PATH，重開終端機。
- `ModuleNotFoundError`：確認 `.venv` 已啟動，再執行 `pip install -r requirements.txt`。
- MongoDB 連線失敗：確認 MongoDB Server 已啟動；課堂單機展示可先用 JSON 備援模式。
- 店家登入失敗：若使用 MongoDB，請先執行 `python init_db.py`；若使用 JSON 模式，確認帳號密碼為上述示範帳號。
- 會員無法打卡：先登入會員，再請店家產生尚未過期且未達使用上限的動態 PIN。
- 店家後台看不到舊的示範餐廳：店家只能管理自己新增且具有該 `store_id` 的餐廳，這是資料權限隔離設計。

## 10. 第三階段新增功能

### 管理者後台
1. 執行 `python create_admin.py`，依提示輸入管理者 Email、名稱與至少 12 字元密碼。
2. 管理者登入網址：`http://127.0.0.1:5000/admin/login`。
3. 可查看平台會員數、合作店家數、餐廳數、今日打卡及兌換數。
4. 可停用／重新啟用合作店家，並查看全平台打卡紀錄。
5. 管理者帳號不使用公開預設密碼；請勿將管理者密碼提交到 Git。

### 店家優惠券及核銷
1. 店家登入 `/store/login`。
2. 在「店家優惠券管理」建立名稱、所需積分、庫存及折扣內容。
3. 會員可在優惠券商城看到啟用中的店家優惠券並兌換。
4. 兌換後會員會取得兌換碼；請店家在「會員優惠券核銷」輸入兌換碼。
5. 後端只允許兌換碼所屬店家核銷，且同一兌換碼只能核銷一次。

### QR Code 動態打卡
1. 店家產生動態 PIN 後，後台會同時顯示 QR Code。
2. QR Code 連結至會員打卡頁並預先帶入 PIN；會員仍需登入並按下確認打卡。
3. 若要讓手機掃描電腦的 QR Code，請讓手機與電腦連接同一個 Wi-Fi，查詢電腦區網 IP（例如 `192.168.1.25`），在 `.env` 設定：
   ```env
   HOST=0.0.0.0
   PUBLIC_BASE_URL=http://192.168.1.25:5000
   ```
   Windows 防火牆需允許 Python 在私人網路通訊。不要將這種 HTTP 設定用於正式公開網站。

### 新增 API
| 方法 | 路徑 | 用途 |
|---|---|---|
| GET | `/api/my-redemptions` | 會員查詢自己的兌換紀錄 |
| GET/POST | `/api/store/coupons` | 店家查詢／新增優惠券 |
| PUT/DELETE | `/api/store/coupons/<id>` | 店家編輯／刪除自己的優惠券 |
| POST | `/api/store/redeem/verify` | 店家核銷兌換碼 |
| POST | `/api/admin/login` | 管理者登入 |
| GET | `/api/admin/overview` | 平台統計 |
| GET | `/api/admin/stores` | 管理者查詢店家 |
| PATCH | `/api/admin/stores/<id>` | 停用／啟用店家 |
| GET | `/api/admin/checkins` | 全平台打卡紀錄 |

## 11. 正式上線前待辦
1. 將示範店家登入改成管理者建立／邀請流程，強制更換初始密碼。
2. 啟用 HTTPS，將 `COOKIE_SECURE=1`，設定高強度 `SECRET_KEY`。
3. 加入 CSRF token、登入失敗限速（建議 Redis）、密碼重設與多因素驗證。
4. 為 PIN 產生、停用及使用建立完整稽核紀錄；必要時增加店家手動停用 PIN API。
5. 完成資料備份、隱私權政策、個資保存期限及刪除流程。
6. 使用真實合作店家資料前，取得店家授權並確認地址、營業時間、價格與優惠條件。
7. 完成多使用者併發、權限、輸入驗證及資安測試。
8. 將每日打卡限制與積分增加改成資料庫交易／原子更新，避免多人同時操作的競態條件。
9. 對會員兌換扣點與優惠券庫存扣減使用資料庫交易，避免極端併發下庫存或積分不一致。


## 12. 第四階段：安全強化、營運分析與資料匯出

### 新增功能
- 所有 POST／PUT／PATCH／DELETE 請求均檢查 Session CSRF Token；前端 `common.js` 自動附上 `X-CSRF-Token`。
- 成功的資料異動會寫入 `audit_logs`，管理者可查看最近 200 筆操作紀錄。
- 管理者可查看會員清單、停用／重新啟用會員。停用會員無法登入。
- 管理者可查看最近六個月打卡、發放積分及優惠券兌換統計。
- 管理者可匯出打卡與優惠券兌換 CSV，匯出時對可能造成試算表公式注入的文字欄位加上保護。
- `/health` 回傳資料庫模式及安全功能狀態。

### 新增管理者 API
| 方法 | 路徑 | 用途 |
|---|---|---|
| GET | `/api/admin/users` | 會員清單 |
| PATCH | `/api/admin/users/<email>` | 停用／啟用會員 |
| GET | `/api/admin/analytics/monthly` | 最近六個月營運統計 |
| GET | `/api/admin/audit-logs` | 最近 200 筆操作紀錄 |
| GET | `/api/admin/export/checkins.csv` | 匯出打卡 CSV |
| GET | `/api/admin/export/redemptions.csv` | 匯出兌換 CSV |

### 安全注意事項
- CSRF Token 是基本防護，正式部署仍需 HTTPS、強隨機 `SECRET_KEY`、安全 Cookie、登入限速及安全標頭。
- 本階段操作紀錄不儲存密碼或請求本文；JSON 備援模式僅供單機展示，不適合多人正式營運。
- 操作紀錄可能包含帳號 Email，請在個資告知中說明用途及保存期限。
- 目前積分與庫存跨多筆資料更新尚未全部採用 MongoDB transaction；正式上線前仍需在 Replica Set 環境補上交易及併發測試。
- 每月統計依資料紀錄的 `date`／`created_at` 欄位彙總；資料不足的月份會顯示 0。

### 測試方式
安裝套件後執行 `python smoke_tests.py`，可檢查主要頁面、CSRF 防護、健康檢查與管理者 API 權限。測試會使用 Flask test client，請勿將測試帳號密碼用於正式環境。

## 飲食紀錄 / 熱量與蛋白質統計（新增）

會員登入後可由導覽列「飲食紀錄」開啟紀錄頁：
- 選擇既有餐廳菜單、餐別、日期及份數（0.5 至 10 份）。
- 依店家菜單所存的每份 calories / protein 欄位自動換算熱量與蛋白質。
- 每位會員的紀錄儲存於 MongoDB `diet_logs` collection；MongoDB 未啟動時則存入本機 `data/demo_data.json` 的 `diet_logs`。
- 可依日期查詢及刪除自己的紀錄；個人中心同步顯示當日總熱量、蛋白質及已記錄餐點數。
- 數值依菜單資料估算，僅供飲食資訊紀錄參考，並非醫療或個人化營養建議。


## 2026-12 修正紀錄

- 清除 `templates/dashboard.html` 結尾的 AI 對話殘留，並修正「我的積分」文字。
- 徽章前端進度目標支援後端 `need` 欄位。
- 管理員啟用／停用按鈕以 HTML attribute 字串讀取狀態，避免 jQuery `.data()` 自動轉型造成比較錯誤。
- 地圖標記各自使用該餐廳的經緯度產生 Google Maps 導航連結。
- 店家餐廳表單新增地址、緯度、經度；後端驗證座標範圍並儲存，只有具備有效座標的店家會出現在地圖。
- 手機首頁地球插圖改為獨立完整區塊，避免窄螢幕擠壓；店家表格避免使用次數直排，卡片高度改為依內容伸縮。

座標請由店家自行確認後填入，不要使用示意座標作為真實店址。
