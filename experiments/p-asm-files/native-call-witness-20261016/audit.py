#!/usr/bin/env python3
"""Compare executable ELF sections, including every BPF instruction byte."""
import csv,hashlib,struct
from pathlib import Path
WORK=Path('/tmp/p-native-call-witness-20261016')
def code(data):
    assert data[:6]==b'\x7fELF\x02\x01'
    offset=struct.unpack_from('<Q',data,40)[0]
    size,count,names=struct.unpack_from('<HHH',data,58)
    headers=[struct.unpack_from('<IIQQQQIIQQ',data,offset+i*size) for i in range(count)]
    h=headers[names];strings=data[h[4]:h[4]+h[5]]
    return {strings[h[0]:].split(b'\0',1)[0].decode():data[h[4]:h[4]+h[5]] for h in headers if h[2]&4}
def main():
    rows=[]
    for index in ['4418','4557','4652','generic-family']:
        folder=WORK/('family' if index=='generic-family' else index)
        before=folder/'baseline.o';after=folder/('witness.o' if index=='generic-family' else 'program.o')
        a,b=code(before.read_bytes()),code(after.read_bytes())
        rows.append(dict(id=index,before_instructions=sum(map(len,a.values()))//8,
          after_instructions=sum(map(len,b.values()))//8,executable_bytes_equal=a==b,
          before_code_sha256=hashlib.sha256(b''.join(a.values())).hexdigest(),
          after_code_sha256=hashlib.sha256(b''.join(b.values())).hexdigest()))
    with Path(__file__).with_name('instructions.csv').open('w') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n");writer.writeheader();writer.writerows(rows)
    for row in rows:print(row)
    assert all(row['executable_bytes_equal'] for row in rows)
if __name__=='__main__':main()
