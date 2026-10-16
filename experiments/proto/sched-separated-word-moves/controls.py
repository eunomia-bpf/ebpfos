#!/usr/bin/env python3
"""Legal machine controls for non-interference across allocated instructions."""
from pathlib import Path
import argparse,csv,gzip,io,json,re,subprocess
HERE=Path(__file__).resolve().parent;BASE=HERE.parent/'sched-composed-word-arithmetic';p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();w=out/'work'
def run(label,args):
 args=list(map(str,args));r=subprocess.run(args,capture_output=True);(out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr));r.check_returncode();return r.stderr.decode()
run('control-allocate',['llc-18','-mtriple=bpf','-mcpu=v4','-stop-after=virtregrewriter',BASE/'late-controls.ll','-o',w/'control.mir'])
s=(w/'control.mir').read_text();left='    $r0 = SLL_ri killed $r0, 32';right='    $r0 = SRL_ri killed $r0, 32';assert s.count(left)==s.count(right)==1
between=lambda text:s.replace(right,text+'\n'+right)
# The called control puts the projection in a preserved register. A call
# still stops the scan even though its explicit clobbers leave r6 untouched.
called=s.replace('  define i64 @projection','  declare i64 @external()\n  define i64 @projection').replace('    $r0 = COPY $r1','    $r6 = COPY $r1').replace(left,left.replace('$r0','$r6')).replace(right,'    JAL @external, implicit-def $r0, implicit-def $r1, implicit-def $r2, implicit-def $r3, implicit-def $r4, implicit-def $r5\n'+right.replace('$r0','$r6')+'\n    $r0 = COPY $r6');called=re.sub(r'(hasCalls:\s*)false',r'\1true',called)
cases=[('adjacent',s,1,1,'v4',''),('independent-write',between('    $r2 = MOV_ri 7'),0,1,'v4',''),('unmodeled-target-move',between('    $r2 = MOV_rr $r1'),0,0,'v4',''),('independent-copy',between('    $r2 = COPY $r1'),0,1,'v4',''),('two-independent',between('    $r2 = MOV_ri 7\n    $r3 = COPY $r1'),0,1,'v4',''),('intermediate-read',between('    $r2 = MOV_rr $r0'),0,0,'v4',''),('intermediate-write',between('    $r0 = MOV_ri 7'),0,0,'v4',''),('partial-read',between('    $w2 = MOV_rr_32 $w0, implicit-def $r2'),0,0,'v4',''),('partial-write',between('    $w0 = MOV_ri_32 7, implicit-def $r0'),0,0,'v4',''),('independent-load',between('    $r2 = LDD $r1, 0'),0,1,'v4',''),('called-preserved-register',called,0,0,'v4',''),('inline-assembly',between('    INLINEASM &"", 1'),0,0,'v4',''),('left31',s.replace(left,left[:-2]+'31'),0,0,'v4',''),('right31',s.replace(right,right[:-2]+'31'),0,0,'v4',''),('signed-right',s.replace('SRL_ri','SRA_ri'),0,0,'v4',''),('v1',s,0,0,'v1',''),('disabled-alu32',s,0,0,'v4','-alu32')]
rows=[]
for label,text,adjacent,scan,cpu,feature in cases:
 source=w/('control-'+label+'.mir');source.write_text(text)
 for form,expected,passname in [('adjacent',adjacent,'proto-late-word-move'),('scan',scan,'proto-separated-word-move')]:
  args=['llc-18','-mtriple=bpf','-mcpu='+cpu,'-load',w/(form+'.so'),'-run-pass='+passname,'-verify-machineinstrs',source,'-o',w/('control-'+label+'-'+form+'.mir')]
  if feature:args.insert(3,'-mattr='+feature)
  log=run('control-'+label+'-'+form,args);actual=sum(int(x[1]) for x in re.finditer(r'^projection,(\d+)$',log,re.M));assert actual==expected,(label,form,actual,expected);rows.append(dict(control=label,form=form,expected=expected,actual=actual,machine_verified=True))
buf=io.StringIO();writer=csv.DictWriter(buf,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows);(out/'controls.csv.gz').write_bytes(gzip.compress(buf.getvalue().encode()));print(buf.getvalue())
