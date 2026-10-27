"""Feed the guest's emulated keyboard when its userspace reader is ready."""
import json
from pathlib import Path

from tools.kvm_guest_memory import QMP


class KeyboardInput:
    def __init__(self, socket_path, receipt):
        self.path = Path(socket_path)
        self.receipt = Path(receipt)
        self.pending = b''
        self.qmp = None
        self.records = []

    @property
    def arguments(self):
        return ['-qmp', f'unix:{self.path},server=on,wait=off']

    def __enter__(self):
        self.path.unlink(missing_ok=True)
        return self

    def __exit__(self, *unused):
        if self.qmp is not None:
            self.qmp.close()
        self.path.unlink(missing_ok=True)

    def serial(self, process, data):
        self.pending += data
        while b'\n' in self.pending:
            line, self.pending = self.pending.split(b'\n', 1)
            line = line.strip()
            marker = b'native-keyboard-ready,'
            offset = line.find(marker)
            if offset < 0:
                continue
            mode = int(line[offset+len(marker):])
            if mode == 0:
                keys = [('a', True), ('a', False), ('shift', True),
                        ('b', True), ('b', False), ('shift', False),
                        ('ret', True), ('ret', False)]
            elif mode == 1:
                keys = [('shift', True), ('a', True), ('a', False),
                        ('shift', False), ('b', True), ('b', False),
                        ('ret', True), ('ret', False)]
            else:
                raise ValueError('unknown guest keyboard mode')
            if self.qmp is None:
                self.qmp = QMP(self.path)
            events = [{'type': 'key', 'data': {'down': down,
                       'key': {'type': 'qcode', 'data': key}}}
                      for key, down in keys]
            reply = self.qmp.command('input-send-event', {'events': events})
            self.records.append(dict(mode=mode, events=events, reply=reply))
            self.receipt.write_text(json.dumps(self.records, indent=2)+'\n')
