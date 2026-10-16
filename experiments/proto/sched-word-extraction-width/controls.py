#!/usr/bin/env python3
"""LLVM machine controls for width, ISA availability and additional users."""
from pathlib import Path
import argparse,subprocess,json,gzip,csv,io
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();w=out/'work';here=Path(__file__).resolve().parent
def run(name,args):
 args=list(map(str,args));r=subprocess.run(args,capture_output=True);(out/(name+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr));r.check_returncode();return r.stderr.decode()
rows=[]
for label,flags,enabled in [('v3',['-mcpu=v3'],True),('v4',['-mcpu=v4'],True),('disabled',['-mcpu=v3','-mattr=-alu32'],False),('v1',['-mcpu=v1'],False)]:
 source=w/('control-'+label+'.mir');dest=w/('control-'+label+'-move.mir');run('control-'+label+'-isel',['llc-18','-mtriple=bpf',*flags,'-stop-after=finalize-isel',here/'control.ll','-o',source]);text=run('control-'+label+'-select',['llc-18','-mtriple=bpf',*flags,'-load',w/'move.so','-run-pass=proto-word-extract-move','-verify-machineinstrs',source,'-o',dest]);counts=dict(line.split(',') for line in text.splitlines() if ',' in line)
 for name,n in [('mask',1),('explicit_width',1),('consumer_width',0),('kept_width',1),('typed_move',2)]:
  got=int(counts.get(name,0));expected=n if enabled else 0;assert got==expected,(label,name,text);rows.append(dict(control=label+'-'+name,expected_rewrites=expected,actual_rewrites=got,machine_verified=True))
text=(w/'control-v4.mir').read_text();old='    %2:gpr = SRL_ri %1, 32';assert old in text;text=text.replace(old,'    $r1 = COPY %1\n'+old,1);(w/'control-shared-left.mir').write_text(text);result=run('control-shared-left',['llc-18','-mtriple=bpf','-mcpu=v4','-load',w/'move.so','-run-pass=proto-word-extract-move','-verify-machineinstrs',w/'control-shared-left.mir','-o',w/'control-shared-left-move.mir']);assert 'mask,' not in result;rows.append(dict(control='shared-left-extra-user',expected_rewrites=0,actual_rewrites=0,machine_verified=True))
code='''define i64 @shift31(i64 %x) { %a=shl i64 %x,31
 %b=lshr i64 %a,31
 ret i64 %b }
define i64 @signed_right(i64 %x) { %a=shl i64 %x,32
 %b=ashr i64 %a,32
 ret i64 %b }
define i64 @unequal_shifts(i64 %x) { %a=shl i64 %x,32
 %b=lshr i64 %a,31
 ret i64 %b }
''';(w/'control-widths.ll').write_text(code);run('control-widths-isel',['llc-18','-mtriple=bpf','-mcpu=v4','-stop-after=finalize-isel',w/'control-widths.ll','-o',w/'control-widths.mir']);result=run('control-widths',['llc-18','-mtriple=bpf','-mcpu=v4','-load',w/'move.so','-run-pass=proto-word-extract-move','-verify-machineinstrs',w/'control-widths.mir','-o',w/'control-widths-move.mir']);assert not result.strip(),result
for name in ['shift31','signed_right','unequal_shifts']:rows.append(dict(control=name,expected_rewrites=0,actual_rewrites=0,machine_verified=True))
s=io.StringIO();writer=csv.DictWriter(s,fieldnames=rows[0],lineterminator='\n');writer.writeheader();writer.writerows(rows);(out/'controls.csv.gz').write_bytes(gzip.compress(s.getvalue().encode()));print(s.getvalue())
