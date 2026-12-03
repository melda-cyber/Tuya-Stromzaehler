import os, time, hmac, hashlib, json, urllib.request

CLIENT_ID = os.environ["TUYA_CLIENT_ID"].strip()
SECRET = os.environ["TUYA_SECRET"].strip()
DEVICE_ID = os.environ["TUYA_DEVICE_ID"].strip()
BASE_URL = "https://openapi.tuyaeu.com"

def tuya_get(path, access_token=""):
    t = str(int(time.time() * 1000))
    empty_hash = hashlib.sha256(b"").hexdigest()
    sign_str = f"{CLIENT_ID}{access_token}{t}GET\n{empty_hash}\n\n{path}"
    sign = hmac.new(SECRET.encode(), sign_str.encode(), hashlib.sha256).hexdigest().upper()
    headers = {
        "client_id": CLIENT_ID,
        "sign": sign,
        "t": t,
        "sign_method": "HMAC-SHA256"
    }
    if access_token:
        headers["access_token"] = access_token
    req = urllib.request.Request(BASE_URL + path, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode())

# 1. Token & Gerätestatus holen
tok = tuya_get("/v1.0/token?grant_type=1")["result"]["access_token"]
status = tuya_get(f"/v1.0/iot-03/devices/{DEVICE_ID}/status", tok)

# 2. Bestehende Daten laden & neue Stunde anhängen
try:
    with open("tuya_daten.json", "r") as f:
        state = json.load(f)
except FileNotFoundError:
    state = {"lastRaw": None, "hours": [], "rawStatus": []}

state["rawStatus"] = status.get("result", [])

# Gesamt-kWh-Feld suchen
kwh_item = next((x for x in state["rawStatus"] if x.get("code") in [
    "add_ele", "total_forward_energy", "forward_energy_total", "cur_ele", "energy_total"
]), None)

if kwh_item is not None:
    raw_val = float(kwh_item["value"])
    if state["lastRaw"] is None:
        state["lastRaw"] = raw_val
    delta = max(0.0, raw_val - state["lastRaw"])
    state["lastRaw"] = raw_val
    state["hours"].append({"ts": int(time.time() * 1000), "deltaRaw": delta, "rawVal": raw_val})
    state["hours"] = state["hours"][-9600:]

with open("tuya_daten.json", "w") as f:
    json.dump(state, f)
