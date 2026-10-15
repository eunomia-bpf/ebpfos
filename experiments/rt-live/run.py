#!/usr/bin/env python3
"""Run one identical entry-replacement experiment per admitted WK function.

The native and compiled arms boot separately. A preparation verdict is not
execution credit; the extractor also requires real program run counts.
"""
import argparse,gzip,importlib.util,json,sys,tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'experiments/rt-component-runtime'))
from run_minmax import packed

def main():
 p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--preflight',type=Path,required=True);p.add_argument('--start',type=int,default=0);p.add_argument('--count',type=int,default=8);a=p.parse_args()
 work=a.work.resolve();out=a.out.resolve();out.mkdir();guestwork=work/out.name;guestwork.mkdir()
 rows=json.loads(gzip.decompress(a.preflight.read_bytes()))
 selected=[r for r in rows if ',entry_verified,0,' in r.get('result_csv','')][a.start:a.start+a.count]
 if not selected:raise RuntimeError('no entry-admitted members in the requested slice')
 with tarfile.open(guestwork/'bundle.tar.gz','w:gz') as stream:
  for row in selected:
   for name in ['candidate1.o','candidate2.o','fields1.tsv','fields2.tsv']:
    stream.add(work/'adapters'/str(row['id'])/name,arcname=str(row['id'])+'/'+name)
 members=''.join(str(r['id'])+'\t'+r['function']+'\n' for r in selected)
 (guestwork/'members.tsv').write_text(members)
 packed(out/'members.json.gz',json.dumps(selected).encode())
 files={'bundle.tar.gz':guestwork/'bundle.tar.gz','members.tsv':guestwork/'members.tsv','control':work/'control','manager.o':work/'manager.o','workload':HERE/'workload.sh'}
 spec=importlib.util.spec_from_file_location('transport',ROOT/'experiments/proto/percpu-gs-origin/run.py');transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
 for mode in ['native','compiled']:
  launch='''/bin/busybox mkdir -p /bundle /tmp
/bin/busybox tar -xzf /bundle.tar.gz -C /bundle
while read -r uid symbol; do
 /control MODE "$symbol" /bundle/"$uid" /output/"$uid" > /output/"$uid".stdout 2> /output/"$uid".log
 echo $? > /output/"$uid".rc
done < /members.tsv
'''.replace('MODE',mode)
  transport.guest(out,guestwork,work/'image/arch/x86/boot/bzImage',files,launch,mode)
  print(mode,'completed',len(selected),'members',flush=True)
 print('raw:',out,flush=True)
if __name__=='__main__':main()
