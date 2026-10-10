#!/usr/bin/env python3
"""Drive or observe one QMP action at each guest phase marker."""
import json
from pathlib import Path
import socket
import sys
import time

socket_path, log_path = sys.argv[1:3]
mode = sys.argv[3] if len(sys.argv) > 3 else "port"
if mode not in ("port", "block", "net", "scsi", "balloon", "stats"):
    raise ValueError(mode)
marker = {"port": "M3_CONTROL_TRIGGER phase=",
          "block": "M3_BLK_TRIGGER phase=",
          "net": "M3_NET_TRIGGER phase=",
          "scsi": "M3_SCSI_EVENT_TRIGGER phase=",
          "balloon": "M3_BALLOON_TRIGGER phase=",
          "stats": "M3_STATS_TRIGGER phase="}[mode]
done = {"port": "M3_CONTROL_GUEST_RC=",
        "block": "M3_BLK_GUEST_RC=",
        "net": "M3_NET_GUEST_RC=",
        "scsi": "M3_SCSI_EVENT_GUEST_RC=",
        "balloon": "M3_BALLOON_GUEST_RC=",
        "stats": "M3_STATS_GUEST_RC="}[mode]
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
    pending = b""
    seen = set()
    last_update = 0
    target_count = 7 if mode == "stats" else 4
    while len(seen) < target_count:
        if time.monotonic() > deadline:
            raise TimeoutError(f"guest reached only {sorted(seen)}")
        with open(log_path, "rb") as log:
            log.seek(position)
            pending += log.read()
            position = log.tell()
        lines = pending.split(b"\n")
        pending = lines.pop()
        for raw_line in lines:
            line = raw_line.decode(errors="replace")
            if done in line and len(seen) < target_count:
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
            elif mode == "net":
                execute({"execute": "set_link", "arguments": {
                    "name": "net0", "up": bool(number % 2)}})
            elif mode == "scsi":
                execute({"execute": "device_add", "arguments": {
                    "driver": "scsi-hd", "id": f"hot{number}",
                    "drive": f"hot{number}", "bus": "scsi0.0",
                    "scsi-id": number + 1}})
            elif mode == "balloon":
                target = (1920 if number % 2 == 0 else 2048) << 20
                execute({"execute": "balloon", "arguments": {"value": target}})
                limit = time.monotonic() + 20
                while True:
                    actual = execute({"execute": "query-balloon"})["return"]["actual"]
                    if actual == target:
                        break
                    if time.monotonic() > limit:
                        raise TimeoutError(f"balloon phase {number}: {actual} != {target}")
                    time.sleep(0.05)
            elif mode == "stats":
                limit = time.monotonic() + 15
                while True:
                    guest_stats = execute({"execute": "qom-get", "arguments": {
                        "path": "/machine/peripheral/balloon0",
                        "property": "guest-stats"}})["return"]
                    updated = guest_stats["last-update"]
                    if updated > last_update:
                        last_update = updated
                        break
                    if time.monotonic() > limit:
                        raise TimeoutError(f"stats phase {number}: {guest_stats}")
                    time.sleep(0.05)
            detail = (f" target={target} actual={actual}" if mode == "balloon" else
                      f" last_update={last_update}" if mode == "stats" else "")
            print(f"M3_QMP_EVENT mode={mode} phase={number}{detail}", flush=True)
            seen.add(number)
        time.sleep(0.05)
