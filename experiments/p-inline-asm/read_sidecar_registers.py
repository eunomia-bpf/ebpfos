#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Check the one payload/register family from two real KVM result directories."""
import argparse,csv,gzip,io,re,subprocess
from pathlib import Path

REGS=['%rbx','%r13','%r14','%r15']
def read(path):
 data=path.read_bytes();return gzip.decompress(data)if path.suffix=='.gz'else data

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--before',type=Path,required=True);p.add_argument('--after',type=Path,required=True)
 p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
 rows=[]
 for arm,root in [('before',a.before),('after',a.after)]:
  assert read(root/'family.rc.gz').strip()==b'0'
  assert read(root/'family.log.gz').strip()==b'SIDECAR_REGISTER_CHECKS 8192 mismatches=0'
  cases=list(csv.DictReader(io.StringIO(read(root/'family.csv.gz').decode())))
  assert len(cases)==256 and {(int(c['byte']),int(c['real_register_mask']))for c in cases}=={(i,j)for i in range(16)for j in range(16)}
  for case in cases:
   byte,mask,nibble=map(int,[case['byte'],case['real_register_mask'],case['payload_nibble']])
   assert int(case['checks'])==32 and int(case['mismatches'])==0
   path=a.out/'decode.bin';data=read(root/'jit'/f'b{byte:02}-m{mask:02}.bin.gz');path.write_bytes(data)
   assert len(data)==int(case['jit_bytes'])
   text=subprocess.check_output(['objdump','--insn-width=16','-D','-b','binary','-m','i386:x86-64',str(path)],text=True)
   (a.out/f'{arm}-b{byte:02}-m{mask:02}.asm.gz').write_bytes(gzip.compress(text.encode()))
   def registers(op):
    found=re.findall(r'\s'+op+r'\s+(%r(?:bx|13|14|15))\s*$',text,re.M)
    assert len(found)==len(set(found))
    return sum(1<<REGS.index(r)for r in found)
   saved,popped=registers('push'),registers('pop');assert saved==popped
   expected=mask
   if arm=='before' and 6<=nibble<=9:expected|=1<<(nibble-6)
   assert saved==expected,(arm,case,saved,expected)
   rows.append(dict(arm=arm,**case,saved_mask=saved,popped_mask=popped))
 (a.out/'decode.bin').unlink()
 with(a.out/'family.csv').open('w')as f:
  d=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');d.writeheader();d.writerows(rows)
 before={(r['byte'],r['real_register_mask']):r for r in rows if r['arm']=='before'}
 changed=removed_bytes=0
 for row in rows:
  if row['arm']!='after':continue
  old=before[row['byte'],row['real_register_mask']];delta=int(old['jit_bytes'])-int(row['jit_bytes'])
  missing=int(old['saved_mask'])^int(row['saved_mask'])
  expected=2 if missing==1 else 4 if missing else 0
  assert delta==expected,(old,row,delta,expected)
  changed+=bool(missing);removed_bytes+=delta
 assert changed==32 and removed_bytes==112
 print(f'256 paired programs; 16384 GS/proof comparisons; 0 mismatches; {changed} phantom saves removed, {removed_bytes} bytes; all real saves retained')
if __name__=='__main__':main()
