#!/usr/bin/env python3
"""Pick fresh real-body offers; join source/trace by name, never producer IDs."""
from pathlib import Path
import argparse,csv,gzip,json,re,subprocess
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent

def main(out):
 inventory={r['function']:r for r in csv.DictReader(open('/workspaces/canonical/20261006-2d3e88d9f/inventory/functions.tsv'),delimiter='\t')}
 linked={r['function']for r in csv.DictReader((HERE.parent/'linked-coverage/functions.csv').open())};tried=set()
 for p in HERE.parent.glob('*/candidates.csv'):tried.update(r['function']for r in csv.DictReader(p.open()))
 busy={r['function']for r in csv.DictReader((ROOT/'experiments/m2-busybox-set/canonical-executed.tsv').open(),delimiter='\t')}
 offers=[]
 for p in sorted((HERE.parent/'open-image/wk-open-image-20261017T055349Z').glob('rt-admitted-*.csv')):
  for row in csv.DictReader(p.open()):
   if row['complete_load_admitted']!='1':continue
   n=row['function'];original=inventory.get(n)
   if not original or n in linked or n in tried or not all((ROOT/row[k]).is_file()for k in ['unit','object','load_object','fields']):continue
   src=original['source']
   if not(src.startswith(('kernel-src/lib/','kernel-src/mm/'))or src in ['kernel-src/kernel/workqueue.c','kernel-src/kernel/cpu.c','kernel-src/kernel/reboot.c']):continue
   if n.startswith('__init'):continue
   offers.append(dict(row,source=src,BusyBox=n in busy))
 offers.sort(key=lambda r:(not r['BusyBox'],not r['source'].startswith('kernel-src/lib/'),int(r['id'])))
 selected=[]
 for r in offers:
  q=subprocess.run(['llvm-dis-18','-o','-','-'],input=gzip.decompress((ROOT/r['unit']).read_bytes()),capture_output=True,check=True)
  lines=[line for line in q.stdout.decode().splitlines()if line.startswith('define ')and re.search('@(?:"'+re.escape(r['function'])+'"|'+re.escape(r['function'])+')\\(',line)]
  assert len(lines)==1,r['function'];line=lines[0]
  if not re.search(r'\b(?:void|i1|i8|i16|i32|i64) @',line)or '.init.text'in line:continue
  args=line.split('@',1)[1].split('(',1)[1].split(')',1)[0]
  if '...'in args or args.count(',')>3:continue
  pointers=len(re.findall(r'\bptr\b',args))
  # Entry-contract admission is still measured by the common loader.
  selected.append(dict(r,pointer_arguments=pointers,prototype=line))
  if len(selected)==80:break
 out.write_text(json.dumps(selected));print(json.dumps(dict(selected=len(selected),BusyBox=sum(r['BusyBox']for r in selected),selection=str(out))))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);main(p.parse_args().out)
