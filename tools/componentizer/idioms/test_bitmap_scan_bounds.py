#!/usr/bin/env python3
"""Sparse bitmap progress and counterexamples to its source proof."""
import argparse,json,subprocess
from pathlib import Path

def main():
 p=argparse.ArgumentParser();p.add_argument('--plugin',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 source='''declare i64 @llvm.cttz.i64(i64, i1 immarg)
@effects = global i64 0
define i64 @scan(i64 %word) {
entry:
 br label %header
header:
 %cursor = phi i64 [0, %entry], [%next, %body]
 %shift = shl i64 -1, %cursor
 %masked = and i64 %shift, 255
 %remaining = and i64 %masked, %word
 %zero = icmp eq i64 %remaining, 0
 br i1 %zero, label %exit, label %body
body:
 %bit = call i64 @llvm.cttz.i64(i64 %remaining, i1 false)
 store volatile i64 %bit, ptr @effects
 %advanced = add i64 %bit, 1
 %next = and i64 %advanced, 4294967295
 %done = icmp ugt i64 %next, 7
 br i1 %done, label %exit, label %header
exit:
 ret i64 0
}
'''
 cases=[('source',source,1),('no-progress',source.replace('add i64 %bit, 1','add i64 %bit, 0'),0),
 ('wrapping-cursor',source.replace('4294967295','3'),0),('signed-exit',source.replace('icmp ugt','icmp sgt'),0),
 ('missing-nonzero-proof',source.replace('icmp eq i64 %remaining, 0','icmp eq i64 %word, 0'),0),
 ('OR-reintroduces-low-bits',source.replace('and i64 %masked, %word','or i64 %masked, %word'),0),
 ('initial-cursor-not-proved',source.replace('[0, %entry]','[%word, %entry]'),0),
 ('wrong-scan-direction',source.replace('cttz','ctlz'),0),('cursor-outside-width',source.replace('%next, 7','%next, 64'),0)]
 joined=source.replace('[%next, %body]','[%progress, %latch]').replace('label %exit, label %body','label %empty, label %body').replace(
  ' %done = icmp ugt i64 %next, 7\n',
  ' br label %merge\nempty:\n br label %merge\nmerge:\n %progress = phi i64 [%next, %body], [%cursor, %empty]\n br i1 %zero, label %exit, label %latch\nlatch:\n %done = icmp ugt i64 %progress, 7\n')
 cases.extend([('joined-zero-exit',joined,1),('joined-without-exit-proof',joined.replace('br i1 %zero, label %exit, label %latch','br label %latch'),0)])
 cases.extend([
  ('nonzero-initial-cursor',source.replace('[0, %entry]','[2, %entry]'),1),
  ('last-initial-cursor',source.replace('[0, %entry]','[7, %entry]'),1),
  ('initial-at-limit',source.replace('[0, %entry]','[8, %entry]'),0),
  ('initial-outside-width',source.replace('[0, %entry]','[64, %entry]'),0),
  ('negative-initial-cursor',source.replace('[0, %entry]','[-1, %entry]'),0),
  ('wide-filter-high-start',source.replace('[0, %entry]','[63, %entry]').replace(
      'and i64 %shift, 255','and i64 %shift, -1').replace('%next, 7','%next, 63'),1),
  ('eight-bit-filter-narrow-cursor',source.replace('4294967295','15'),1),
  ('eight-bit-filter-wrapping-cursor',source.replace('4294967295','7'),0),
  ('wide-filter-wrapping-cursor',source.replace('and i64 %shift, 255','and i64 %shift, -1').replace('4294967295','63'),0),
  ('wide-filter-preserved-cursor',source.replace('and i64 %shift, 255','and i64 %shift, -1').replace('4294967295','127'),1),
 ])
 rows=[]
 for name,text,wanted in cases:
  before=a.out/(name+'.ll');after=a.out/(name+'-lower.bc');before.write_text(text)
  argv=['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-lower-cttz,verify',str(before),'-o',str(after)]
  r=subprocess.run(argv,capture_output=True);(a.out/(name+'.log')).write_bytes(json.dumps(dict(argv=argv,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr);r.check_returncode()
  assert r.stderr.count(b'bitmap_scan_bound ')==wanted,(name,r.stderr)
  ir=subprocess.check_output(['llvm-dis-18',str(after),'-o','-'])
  assert ir.count(b'store volatile i64')==1 and b'@effects' in ir
  assert (b'bitmap.iteration' in ir)==bool(wanted)
  rows.append(dict(case=name,bounds=wanted,source_effects=1,llvm_verified=True))
 (a.out/'summary.json').write_text(json.dumps(rows,indent=2));print('BITMAP_BOUND_HOST',len(rows))
if __name__=='__main__':main()
