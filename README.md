# svakom-bridge

Remote BLE relay for SVAKOM SL278K via Railway + Python.

## Architecture

```
Claude (MCP) → Railway Server (HTTP) → bridge.py (local) → BLE → Device
```

## Setup

### 1. Deploy Server to Railway

- Connect this repo to Railway
- Set environment variable: `BRIDGE_TOKEN=你的密码`
- Railway auto-detects Node.js and runs `npm start`

### 2. Run Local Bridge

```bash
pip install -r requirements.txt
export BRIDGE_URL=https://your-app.up.railway.app
export BRIDGE_TOKEN=你的密码
python bridge.py
```

### 3. API

```bash
# 震动 (intensity: 0-255)
curl -X POST $BRIDGE_URL/command \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"action":"vibrate","intensity":128}'

# 吮吸 (mode: 1-7, intensity: 1-5)
curl -X POST $BRIDGE_URL/command \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"action":"suck","mode":3,"intensity":3}'

# 停止
curl -X POST $BRIDGE_URL/command \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"action":"stop"}'
```

## BLE Protocol (SL278K)

| Function | Command |
|---|---|
| Vibrate | `55 04 00 00 01 <0-255> AA` |
| Suck | `55 09 00 00 <mode 1-7> <intensity 1-5> 00` |
| Stop | `55 04 00 00 00 00 AA` |

⚠️ Device requires keepalive every <1.5s or it auto-stops.
⚠️ Do NOT write to AE00/AE01 (OTA/firmware).
