#!/usr/bin/env python3
"""Legal allocated-machine controls for the ordinary instruction-selection rule."""
from pathlib import Path
import argparse,csv,gzip,io,json,re,subprocess
HERE=Path(__file__).resolve().parent;p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();w=out/'work'
def run(label,args):
 args=list(map(str,args));r=subprocess.run(args,capture_output=True);(out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr));r.check_returncode();return r.stderr.decode()
run('late-control-allocate',['llc-18','-mtriple=bpf','-mcpu=v4','-stop-after=virtregrewriter',HERE/'late-controls.ll','-o',w/'late-control.mir'])
s=(w/'late-control.mir').read_text();left='    $r0 = SLL_ri killed $r0, 32';right='    $r0 = SRL_ri killed $r0, 32'
assert s.count(left)==1 and s.count(right)==1
cases=[('adjacent-self',s,1,'v4',''),('adjacent-r2',s.replace('    $r0 = COPY $r1','    $r2 = COPY $r1').replace(left,left.replace('$r0','$r2')).replace(right,right.replace('$r0','$r2')+'\n    $r0 = COPY $r2'),1,'v4',''),('left31',s.replace(left,left[:-2]+'31'),0,'v4',''),('right31',s.replace(right,right[:-2]+'31'),0,'v4',''),('signed-right',s.replace('SRL_ri','SRA_ri'),0,'v4',''),('intervening-write',s.replace(right,'    $r2 = MOV_ri 7\n'+right),0,'v4',''),('intervening-read',s.replace(right,'    $r2 = MOV_rr $r0\n'+right),0,'v4',''),('v1',s,0,'v1',''),('disabled-alu32',s,0,'v4','-alu32')]
rows=[]
for label,text,expected,cpu,feature in cases:
 source=w/('late-control-'+label+'.mir');target=w/('late-control-'+label+'-selected.mir');source.write_text(text)
 args=['llc-18','-mtriple=bpf','-mcpu='+cpu,'-load',w/'late.so','-run-pass=proto-late-word-move','-verify-machineinstrs',source,'-o',target]
 if feature:args.insert(3,'-mattr='+feature)
 log=run('late-control-'+label,args);actual=sum(int(x[1]) for x in re.finditer(r'^projection,(\d+)$',log,re.M));assert actual==expected,(label,actual,expected)
 rows.append(dict(control=label,expected=expected,selected=actual,machine_verified=True))
output=io.StringIO();writer=csv.DictWriter(output,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows);(out/'late-controls.csv.gz').write_bytes(gzip.compress(output.getvalue().encode()));print(output.getvalue())
