#!/usr/bin/env python3
"""Add one virtio-serial port at each guest control-phase marker via QMP."""
import json
from pathlib import Path
import socket
import sys
import time

socket_path, log_path = sys.argv[1:]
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
            if "M3_CONTROL_GUEST_RC=" in line and len(seen) < 4:
                raise RuntimeError(f"guest stopped after phases {sorted(seen)}")
            if "M3_CONTROL_TRIGGER phase=" not in line:
                continue
            number = int(line.split("M3_CONTROL_TRIGGER phase=", 1)[1].split()[0])
            if number in seen:
                continue
            execute({"execute": "device_add", "arguments": {
                "driver": "virtserialport", "id": f"hot{number}",
                "chardev": f"hot{number}", "name": f"m3-hot{number}"}})
            print(f"M3_CONTROL_HOTPLUG phase={number}", flush=True)
            seen.add(number)
        time.sleep(0.05)
