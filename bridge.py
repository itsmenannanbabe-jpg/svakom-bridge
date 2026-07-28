"""
bridge.py — 本地BLE桥接客户端
轮询Railway中继服务器，将指令通过蓝牙发送给 SVAKOM SL278K

用法：
  1. 设置环境变量（或修改下方默认值）
     BRIDGE_URL=https://你的railway地址
     BRIDGE_TOKEN=你设置的token
  2. 打开设备
  3. python bridge.py
"""

import asyncio
import os
import time
import requests
from bleak import BleakClient, BleakScanner

# ── 配置 ──
RELAY_URL = os.getenv("BRIDGE_URL", "http://localhost:3000")
TOKEN = os.getenv("BRIDGE_TOKEN", "changeme")
DEVICE_NAME = "SL278K"
POLL_INTERVAL = 0.5       # 轮询间隔（秒）
KEEPALIVE_INTERVAL = 1.2  # BLE续命间隔（秒），设备要求<1.5s

# BLE UUIDs
SERVICE_UUID = "0000ffe0-0000-1000-8000-00805f9b34fb"
WRITE_UUID   = "0000ffe1-0000-1000-8000-00805f9b34fb"

# ── BLE 指令构建 ──
def cmd_vibrate(intensity: int) -> bytes:
    """震动/转珠  intensity: 0-255"""
    intensity = max(0, min(255, int(intensity)))
    return bytes([0x55, 0x04, 0x00, 0x00, 0x01, intensity, 0xAA])

def cmd_suck(mode: int, intensity: int) -> bytes:
    """吮吸  mode: 1-7, intensity: 1-5"""
    mode = max(1, min(7, int(mode)))
    intensity = max(1, min(5, int(intensity)))
    return bytes([0x55, 0x09, 0x00, 0x00, mode, intensity, 0x00])

def cmd_stop() -> bytes:
    """停止所有"""
    return bytes([0x55, 0x04, 0x00, 0x00, 0x00, 0x00, 0xAA])

def build_ble_command(cmd: dict) -> bytes:
    """将服务器命令转为BLE字节"""
    action = cmd.get("action", "stop")
    if action == "vibrate":
        return cmd_vibrate(cmd.get("intensity", 128))
    elif action == "suck":
        return cmd_suck(cmd.get("mode", 1), cmd.get("intensity", 3))
    elif action == "stop":
        return cmd_stop()
    else:
        print(f"[!] 未知指令: {action}")
        return cmd_stop()

# ── 轮询服务器 ──
def poll_server() -> dict | None:
    """从中继拉取待执行指令"""
    try:
        r = requests.get(
            f"{RELAY_URL}/command",
            headers={"Authorization": f"Bearer {TOKEN}"},
            timeout=5
        )
        if r.status_code == 200:
            data = r.json()
            return data.get("cmd")
    except Exception as e:
        print(f"[!] 轮询失败: {e}")
    return None

# ── 主循环 ──
async def main():
    # 扫描设备
    print(f"[*] 扫描 {DEVICE_NAME} ...")
    device = await BleakScanner.find_device_by_name(DEVICE_NAME, timeout=15)
    if not device:
        print("[!] 找不到设备，确认已开机？")
        return

    print(f"[+] 找到 {device.name} ({device.address})")

    async with BleakClient(device, timeout=15) as client:
        print(f"[+] 已连接！")
        print(f"[*] 开始轮询 {RELAY_URL}")
        print(f"    Ctrl+C 退出\n")

        current_cmd_bytes = None  # 当前正在执行的指令
        last_send_time = 0

        while True:
            # 1) 轮询新指令
            new_cmd = poll_server()
            if new_cmd:
                print(f"[>] 收到: {new_cmd}")
                current_cmd_bytes = build_ble_command(new_cmd)
                if new_cmd.get("action") == "stop":
                    # 停止指令发一次就够了
                    await client.write_gatt_char(WRITE_UUID, cmd_stop(), response=False)
                    print("[■] 已停止")
                    current_cmd_bytes = None
                    last_send_time = time.time()

            # 2) 续命：持续发送当前指令
            now = time.time()
            if current_cmd_bytes and (now - last_send_time) >= KEEPALIVE_INTERVAL:
                try:
                    await client.write_gatt_char(WRITE_UUID, current_cmd_bytes, response=False)
                    last_send_time = now
                except Exception as e:
                    print(f"[!] BLE写入失败: {e}")
                    current_cmd_bytes = None

            await asyncio.sleep(POLL_INTERVAL)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n[*] 已退出")
