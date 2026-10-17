#!/usr/bin/env python3
"""Scoped runtime entry admission, using the same controller for every member."""
import argparse,gzip,importlib.util,json,shlex,subprocess,sys,tarfile,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'experiments/rt-component-runtime'))
from run_minmax import command,packed
def main():
 p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--reports',type=Path,required=True);p.add_argument('--start',type=int,default=0);p.add_argument('--count',type=int);p.add_argument('--guest-members',type=int,default=20);a=p.parse_args()
 work=a.work.resolve();out=a.out.resolve();out.mkdir(exist_ok=True);guestwork=work/out.name;guestwork.mkdir(exist_ok=True)
 selected=[r for r in json.loads(gzip.decompress(a.reports.read_bytes())) if r['status']=='emitted'][a.start:None if a.count is None else a.start+a.count]
 spec=importlib.util.spec_from_file_location('transport',ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py');transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
 if a.guest_members<1:raise RuntimeError('guest member count must be positive')
 destination=out/'prepare';destination.mkdir()
 for start in range(0,len(selected),a.guest_members):
  chunk=selected[start:start+a.guest_members];label='chunk-'+str(start);raw=out/label;raw.mkdir();scratch=guestwork/label;scratch.mkdir()
  with tarfile.open(scratch/'bundle.tar.gz','w:gz') as stream:
   for row in chunk:
    for name in ['candidate1.o','candidate2.o','fields1.tsv','fields2.tsv']:
     path=work/'adapters'/str(row['id'])/name;stream.add(path,arcname=str(row['id'])+'/'+name)
  (scratch/'members.tsv').write_text(''.join(str(row['id'])+'\t'+row['function']+'\n' for row in chunk))
  files={'bundle.tar.gz':scratch/'bundle.tar.gz','members.tsv':scratch/'members.tsv','control':work/'control','manager.o':work/'manager.o','workload':HERE/'workload.sh'}
  launch='''/bin/busybox mkdir -p /bundle /tmp
/bin/busybox tar -xzf /bundle.tar.gz -C /bundle
while read -r uid symbol; do
 /control prepare "$symbol" /bundle/"$uid" /output/"$uid" > /output/"$uid".stdout 2> /output/"$uid".log
 echo $? > /output/"$uid".rc
done < /members.tsv
'''
  transport.guest(raw,scratch,work/'image/arch/x86/boot/bzImage',files,launch,'prepare')
  kernel=gzip.decompress((raw/'prepare/kernel.log.gz').read_bytes())
  if b'Oops:' in kernel or b'Kernel panic' in kernel:raise RuntimeError('entry admission guest faulted; retain raw output and rerun after repair')
  for row in chunk:
   uid=str(row['id'])
   for path in [raw/'prepare'/uid,*list((raw/'prepare').glob(uid+'.*'))]:
    if path.exists():shutil.move(str(path),destination/path.name)
  print(label,'entry admission completed',len(chunk),'members',flush=True)
 rows=[]
 for row in selected:
  path=out/'prepare'/str(row['id'])/'result.csv.gz'
  rows.append(dict(row,result_csv=gzip.decompress(path.read_bytes()).decode() if path.exists() else '',controller_rc=gzip.decompress((out/'prepare'/(str(row['id'])+'.rc.gz')).read_bytes()).decode().strip()))
 packed(out/'results.json.gz',json.dumps(rows,indent=2).encode())
 print(json.dumps([dict(function=r['function'],result=r['result_csv'].splitlines()[-1] if r['result_csv'] else 'missing',rc=r['controller_rc']) for r in rows],indent=2),flush=True)
if __name__=='__main__':main()
