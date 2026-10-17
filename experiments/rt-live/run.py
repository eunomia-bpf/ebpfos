#!/usr/bin/env python3
"""Run one identical entry-replacement experiment per admitted WK function.

The native and compiled arms boot separately. A preparation verdict is not
execution credit; the extractor also requires real program run counts.
"""
import argparse,gzip,importlib.util,json,sys,tarfile,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'experiments/rt-component-runtime'))
from run_minmax import packed

def main():
 p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--preflight',type=Path,required=True);p.add_argument('--start',type=int,default=0);p.add_argument('--count',type=int);p.add_argument('--guest-members',type=int,default=20);a=p.parse_args()
 work=a.work.resolve();out=a.out.resolve();out.mkdir();guestwork=work/out.name;guestwork.mkdir()
 rows=json.loads(gzip.decompress(a.preflight.read_bytes()))
 selected=[r for r in rows if ',entry_verified,0,' in r.get('result_csv','')][a.start:None if a.count is None else a.start+a.count]
 if not selected:raise RuntimeError('no entry-admitted members in the requested slice')
 packed(out/'members.json.gz',json.dumps(selected).encode())
 spec=importlib.util.spec_from_file_location('transport',ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py');transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
 # A fresh guest bounds each slice. This avoids silently truncating a large
 # admitted cohort at the transport's existing 240-second guest deadline.
 if a.guest_members<1:raise RuntimeError('guest member count must be positive')
 for start in range(0,len(selected),a.guest_members):
  chunk=selected[start:start+a.guest_members];label='chunk-'+str(start);raw=out/label;raw.mkdir();scratch=guestwork/label;scratch.mkdir();packed(raw/'members.json.gz',json.dumps(chunk).encode())
  with tarfile.open(scratch/'bundle.tar.gz','w:gz') as stream:
   for row in chunk:
    for name in ['candidate1.o','candidate2.o','fields1.tsv','fields2.tsv']:
     stream.add(work/'adapters'/str(row['id'])/name,arcname=str(row['id'])+'/'+name)
  (scratch/'members.tsv').write_text(''.join(str(r['id'])+'\t'+r['function']+'\n' for r in chunk))
  files={'bundle.tar.gz':scratch/'bundle.tar.gz','members.tsv':scratch/'members.tsv','control':work/'control','manager.o':work/'manager.o','workload':HERE/'workload.sh'}
  for mode in ['native','compiled']:
   launch='''/bin/busybox mkdir -p /bundle /tmp
/bin/busybox tar -xzf /bundle.tar.gz -C /bundle
while read -r uid symbol; do
 /control MODE "$symbol" /bundle/"$uid" /output/"$uid" > /output/"$uid".stdout 2> /output/"$uid".log
 echo $? > /output/"$uid".rc
done < /members.tsv
'''.replace('MODE',mode)
   transport.guest(raw,scratch,work/'image/arch/x86/boot/bzImage',files,launch,mode)
   kernel=gzip.decompress((raw/mode/'kernel.log.gz').read_bytes())
   if b'Oops:' in kernel or b'Kernel panic' in kernel:raise RuntimeError(label+' '+mode+' guest faulted; retain raw output and repair before crediting this slice')
   destination=out/mode;destination.mkdir(exist_ok=True)
   for row in chunk:
    uid=str(row['id'])
    for path in [raw/mode/uid,*list((raw/mode).glob(uid+'.*'))]:
     if path.exists():shutil.move(str(path),destination/path.name)
   print(label,mode,'completed',len(chunk),'members',flush=True)
 print('raw:',out,flush=True)
if __name__=='__main__':main()
