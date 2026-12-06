# asset-sync

ดึงราคาคริปโต (บาท) จาก Bitkub (สำรอง: CoinGecko) มาใส่ตาราง Asset ใน Lark Base ทุก 15 นาที

ตั้งค่าที่ Settings → Secrets and variables → Actions → New repository secret:
- LARK_APP_ID
- LARK_APP_SECRET
- LARK_APP_TOKEN
- LARK_ASSET_TABLE

เพิ่มเหรียญใหม่: เพิ่มแถวในตาราง Asset แล้วใส่ช่อง "สัญลักษณ์" เช่น ETH
