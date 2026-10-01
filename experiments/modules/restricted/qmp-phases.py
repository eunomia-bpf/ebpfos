#!/usr/bin/env python3
"""Drive one QMP device event at each guest phase marker."""
import json
from pathlib import Path
import socket
import sys
import time

socket_path, log_path = sys.argv[1:3]
mode = sys.argv[3] if len(sys.argv) > 3 else "port"
if mode not in ("port", "block", "net"):
    raise ValueError(mode)
marker = {"port": "M3_CONTROL_TRIGGER phase=",
          "block": "M3_BLK_TRIGGER phase=",
          "net": "M3_NET_TRIGGER phase="}[mode]
done = {"port": "M3_CONTROL_GUEST_RC=",
        "block": "M3_BLK_GUEST_RC=",
        "net": "M3_NET_GUEST_RC="}[mode]
deadline = time.monotonic() + 100
while not Path(socket_path).exists():
    if time.monotonic() > deadline:
        raise TimeoutError("QMP socket unavailable")
    time.sleep(0.05)
with socket.socket(socket.AF_UNIX) as connection:
    connection.connect(socket_path)
    stream = connection.makefile("rwb", buffering=0)
    stream.readline()

    def execute(command):
        stream.write((json.dumps(command) + "\n").encode())
        while True:
            reply = json.loads(stream.readline())
            if "event" not in reply:
                if "error" in reply:
                    raise RuntimeError(reply)
                return reply

    execute({"execute": "qmp_capabilities"})
    position = 0
    seen = set()
    while len(seen) < 4:
        if time.monotonic() > deadline:
            raise TimeoutError(f"guest reached only {sorted(seen)}")
        with open(log_path, "r", errors="replace") as log:
            log.seek(position)
            lines = log.readlines()
            position = log.tell()
        for line in lines:
            if done in line and len(seen) < 4:
                raise RuntimeError(f"guest stopped after phases {sorted(seen)}")
            if marker not in line:
                continue
            number = int(line.split(marker, 1)[1].split()[0])
            if number in seen:
                continue
            if mode == "port":
                execute({"execute": "device_add", "arguments": {
                    "driver": "virtserialport", "id": f"hot{number}",
                    "chardev": f"hot{number}", "name": f"m3-hot{number}"}})
            elif mode == "block":
                execute({"execute": "block_resize", "arguments": {
                    "device": "drive0", "size": (20 + number * 4) << 20}})
            else:
                execute({"execute": "set_link", "arguments": {
                    "name": "net0", "up": bool(number % 2)}})
            print(f"M3_QMP_EVENT mode={mode} phase={number}", flush=True)
            seen.add(number)
        time.sleep(0.05)
