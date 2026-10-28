"""The readback auditor must decode instructions and reject incomplete images."""

import argparse,struct,subprocess

from pathlib import Path

code=b'\x48\xb8'+struct.pack('<Q',0xe8)+b'\xe8'+struct.pack('<i',0x2000-0x1000-15)+b'\xff\xd0\xc3'

def run(name,body,layout,symbols,expected):
    prefix=a.out/name
    prefix.with_suffix('.jit').write_bytes(body)
    prefix.with_suffix('.csv').write_text('program,offset,address,length\n'+layout)
    prefix.with_suffix('.symbols').write_text(symbols)
    result=subprocess.run([str(a.tool.resolve()),str(prefix.with_suffix('.jit')),str(prefix.with_suffix('.csv')),str(prefix.with_suffix('.symbols'))],capture_output=True)
    prefix.with_suffix('.stdout').write_bytes(result.stdout);prefix.with_suffix('.stderr').write_bytes(result.stderr)
    assert result.returncode==expected,(name,result.returncode,result.stderr)
    return result.stdout.decode().splitlines()


def main():
    global a, p, rows
    p=argparse.ArgumentParser(__doc__)
    p.add_argument('--tool',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    rows=run('decoded',code,f'7,0,4096,{len(code)}\n','2000 T original_native\n',0)
    assert len(rows)==3 and rows[1]=='7,4096,10,5,direct,8192,original_native' and rows[2]=='7,4096,15,2,indirect,0,',rows
    run('truncated',b'\xe8','7,0,4096,1\n','2000 T original_native\n',5)
    run('missing-function',code,f'7,0,4096,{len(code)-1}\n','2000 T original_native\n',4)
    run('hidden-symbols',code,f'7,0,4096,{len(code)}\n','0 T original_native\n',3)
    run('noncontiguous',code,f'7,1,4096,{len(code)}\n','2000 T original_native\n',4)
    print('5 decoder controls passed; embedded E8 is data, indirect CALL stays indirect')
