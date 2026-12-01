import json
import time
import urllib.error
import urllib.request

URL = "http://127.0.0.1:8000/api/readings/"
API_KEY = "test-key"        # نفس DEVICE_API_KEY في settings
DEVICE_ID = "WP04-SIM"      # نفس "رقم الجهاز" المسجل في المعدة
INTERVAL = 10               # ثواني بين كل إرسال


def send():
    req = urllib.request.Request(
        URL,
        data=json.dumps({"device_id": DEVICE_ID}).encode(),
        headers={"Content-Type": "application/json", "X-API-Key": API_KEY},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            print(time.strftime("%H:%M:%S"), r.status, r.read().decode())
    except urllib.error.HTTPError as e:
        print(time.strftime("%H:%M:%S"), "HTTP", e.code, e.read().decode())
    except Exception as e:
        print(time.strftime("%H:%M:%S"), "error:", e)


print("المحاكي شغال. اضغط Ctrl+C لإيقافه ومحاكاة انقطاع الحساس.")
while True:
    send()
    time.sleep(INTERVAL)