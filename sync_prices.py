"""ดึงราคาสินทรัพย์ (บาท) มาใส่ตาราง Asset ใน Lark Base

อ่านค่าจาก env: LARK_APP_ID, LARK_APP_SECRET, LARK_APP_TOKEN, LARK_ASSET_TABLE
แถวที่มีช่อง "สัญลักษณ์" (เช่น BTC, ETH) จะถูกอัปเดตราคาต่อหน่วยและเวลาล่าสุด
"""
import json
import os
import sys
import time
import urllib.request

LARK = "https://open.larksuite.com/open-apis"
F_SYMBOL = "สัญลักษณ์"
F_PRICE = "ราคาต่อหน่วย (บาท)"
F_UPDATED = "อัปเดตล่าสุด"
COINGECKO_IDS = {"BTC": "bitcoin", "ETH": "ethereum", "USDT": "tether", "SOL": "solana",
                 "XRP": "ripple", "BNB": "binancecoin", "DOGE": "dogecoin", "ADA": "cardano"}


def http(url, data=None, method=None, token=None):
    headers = {"Content-Type": "application/json", "User-Agent": "asset-sync/1.0"}
    if token:
        headers["Authorization"] = "Bearer " + token
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(url, data=body, method=method, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def price_bitkub(sym):
    d = http(f"https://api.bitkub.com/api/v3/market/ticker?sym={sym}_THB")
    rows = d if isinstance(d, list) else d.get("result") or []
    for row in rows:
        if str(row.get("symbol", "")).upper() == f"{sym}_THB":
            return float(row["last"])
    raise ValueError(f"Bitkub ไม่มี {sym}_THB: {str(d)[:200]}")


def price_coingecko(sym):
    cid = COINGECKO_IDS.get(sym)
    if not cid:
        raise ValueError(f"ไม่รู้จัก {sym} ใน CoinGecko")
    d = http(f"https://api.coingecko.com/api/v3/simple/price?ids={cid}&vs_currencies=thb")
    return float(d[cid]["thb"])


def get_price(sym):
    errors = []
    for fn in (price_bitkub, price_coingecko):
        try:
            return fn(sym), fn.__name__.replace("price_", "")
        except Exception as e:  # ลองแหล่งถัดไป
            errors.append(f"{fn.__name__}: {e}")
    raise RuntimeError("; ".join(errors))


def main():
    app_token = os.environ["LARK_APP_TOKEN"]
    table = os.environ["LARK_ASSET_TABLE"]
    tok = http(f"{LARK}/auth/v3/tenant_access_token/internal",
               {"app_id": os.environ["LARK_APP_ID"], "app_secret": os.environ["LARK_APP_SECRET"]})
    token = tok["tenant_access_token"]
    base = f"{LARK}/bitable/v1/apps/{app_token}/tables/{table}/records"
    items = http(base + "?page_size=500", token=token)["data"].get("items") or []

    now_ms = int(time.time() * 1000)
    updates, failed = [], 0
    for rec in items:
        sym = (rec["fields"].get(F_SYMBOL) or "")
        if isinstance(sym, list):  # ข้อความแบบ rich text
            sym = "".join(x.get("text", "") for x in sym)
        sym = sym.strip().upper()
        if not sym:
            continue
        try:
            price, src = get_price(sym)
            print(f"{sym}: {price:,.2f} บาท ({src})")
            updates.append({"record_id": rec["record_id"], "fields": {F_PRICE: price, F_UPDATED: now_ms}})
        except Exception as e:
            failed += 1
            print(f"{sym}: ดึงราคาไม่ได้ -> {e}", file=sys.stderr)

    if updates:
        r = http(base + "/batch_update", {"records": updates}, "POST", token)
        print("อัปเดต Lark:", r.get("code"), r.get("msg"))
        if r.get("code") != 0:
            sys.exit(1)
    if failed and not updates:
        sys.exit(1)


if __name__ == "__main__":
    main()
