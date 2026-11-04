#!/usr/bin/env python3
"""Apply saved site-only screening; every compiled ABI still goes through intake."""
from pathlib import Path
import argparse,csv,gzip,json,re,subprocess
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def main(out):
 offers=json.loads(gzip.decompress((ROOT/'results/wk-ready-entry-round6-20261017T212952Z/site-present-offers.json.gz').read_bytes()))
 inventory={r['function']:r for r in csv.DictReader(open('/workspaces/canonical/20261006-2d3e88d9f/inventory/functions.tsv'),delimiter='\t')};busy={r['function']for r in csv.DictReader((ROOT/'experiments/m2-busybox-set/canonical-executed.tsv').open(),delimiter='\t')}
 linked={r['function']for r in csv.DictReader((HERE.parent/'linked-coverage/functions.csv').open())};selected=[]
 for r in offers:r.update(source=inventory[r['function']]['source'],BusyBox=r['function']in busy)
 offers.sort(key=lambda r:(not r['source'].startswith('kernel-src/kernel/sched/'),not r['BusyBox'],not r['source'].startswith('kernel-src/fs/'),not r['source'].startswith('kernel-src/kernel/'),int(r['id'])))
 for r in offers:
  if r['function']in linked or r['source'].startswith(('kernel-src/kernel/bpf/','kernel-src/kernel/ebpfos/','kernel-src/include/trace/')):continue
  assert r['complete_load_admitted']=='1'
  q=subprocess.run(['llvm-dis-18','-o','-','-'],input=gzip.decompress((ROOT/r['unit']).read_bytes()),capture_output=True,check=True)
  lines=[l for l in q.stdout.decode().splitlines()if l.startswith('define ')and re.search('@(?:"'+re.escape(r['function'])+'"|'+re.escape(r['function'])+')\\(',l)];assert len(lines)==1
  line=lines[0]
  if not re.search(r'\b(?:void|i1|i8|i16|i32|i64) @',line)or '.init.text'in line:continue
  args=line.split('@',1)[1].split('(',1)[1].split(')',1)[0]
  if '...'in args or args.count(',')>3:continue
  selected.append(dict(r,pointer_arguments=len(re.findall(r'\bptr\b',args)),prototype=line))
  if len(selected)==64:break
 out.write_text(json.dumps(selected));print(json.dumps(dict(selected=len(selected),scheduler=sum(r['source'].startswith('kernel-src/kernel/sched/')for r in selected),BusyBox=sum(r['BusyBox']for r in selected))))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);main(p.parse_args().out)
