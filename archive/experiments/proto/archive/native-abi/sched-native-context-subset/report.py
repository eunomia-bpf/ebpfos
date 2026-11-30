#!/usr/bin/env python3
"""Compare unchanged source bodies and extract native-context KVM verdicts."""
from pathlib import Path
import argparse,csv,gzip,hashlib,importlib.util,json,re,struct
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'tools/jobs/__init__.py').is_file())
RT=ROOT/'.build/rt-scheduler-switch-20261015-05'
def write(name,rows):
 with (HERE/name).open('w') as f:writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--full',default='native-context-05');p.add_argument('--subset',default='native-context-06');a=p.parse_args();out=a.out.resolve();w=out/'work'
 members=list(csv.DictReader((HERE / 'context-selection.csv').open()));names={x['function'] for x in members if x['selected']=='1'}
 audit=HERE / '../../performance/sched-linked-body-cost/audit.py';spec=importlib.util.spec_from_file_location('audit',audit);helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper);helper.NAMES=names
 before=helper.functions(RT/'final/component.o');after=helper.functions(w/'context-subset.o');assert set(before)==set(after)==names
 code=[]
 for name,data in sorted(before.items()):assert data==after[name],name;code.append(dict(function=name,bpf_bytes=len(data),unchanged_source_bytecode=1,sha256=hashlib.sha256(data).hexdigest()))
 write('context-code.csv',code);records=[]
 scalar_names={x['function'] for x in csv.DictReader((HERE / 'subset-code.csv').open())}
 for label,expected in [(a.full,135),('native-context-03',63),(a.subset,88)]:
  path=out/label/'context';result=json.loads(gzip.decompress((path/'component.json.gz').read_bytes()));log=gzip.decompress((path/'component.verifier.gz').read_bytes()).decode();safe=set(re.findall(r"Func#\d+ \('([^']+)'\) is safe for any args that match its prototype",log));count=re.search(r'processed (\d+) insns \(limit (\d+)\)',log);assert count and int(count[2])==1000000
  command=json.loads(gzip.decompress((out/label/'context-command.json.gz').read_bytes()));borrowed=json.loads(gzip.decompress((out/label/'borrowed.json.gz').read_bytes()));clocks=[gzip.decompress((path/(n+'.gz')).read_bytes()).strip().decode() for n in ['clock-before','clock-after']];assert clocks==['tsc','tsc']
  if expected in [63,88]:assert result['rc']==0 and safe==(scalar_names if expected==63 else names)
  else:assert result['rc']==-2 and 'kfunc btf_id 32777 is not registered as a KOperation' in log and not safe
  records.append(dict(label=label,selected_originals=expected,result=result['rc'],independently_checked_originals=len(safe),processed=int(count[1]),limit=int(count[2]),sleepable=0,attach_type='BPF_TRACE_REPLACE',object_sha256=borrowed['component.o']['sha256'],image_sha256=command['image_sha256'],actual_entries_switched=0,root_executed=0,clock_before=clocks[0],clock_after=clocks[1]))
 assert records[0]['image_sha256']==records[2]['image_sha256'];write('admission.csv',records)
 # Match RT's existing cold ABI report and actual native sections. These
 # are publication candidates, never claims about a switch or execution.
 abi={x['function']:x for x in json.loads((RT/'cold-abi.json').read_text())['functions']};cells=json.loads((RT/'cells.json').read_text())['cells'];cell_count={n:sum(x['function']==n for x in cells) for n in names}
 data,sections,by_name=helper.section_map(RT/'native-build/image/vmlinux');sym=by_name['.symtab'];strings=sections[sym[6]];strings=data[strings[4]:strings[4]+strings[5]];native={}
 for offset in range(sym[4],sym[4]+sym[5],sym[9]):
  name,info,other,index,address,size=struct.unpack_from('<IBBHQQ',data,offset)
  if info&15!=2 or index>=len(sections) or not size:continue
  name=strings[name:strings.index(0,name)].decode()
  if name not in names:continue
  section_name=next(k for k,v in by_name.items() if v==sections[index]);native.setdefault(name,[]).append(section_name)
 publication=[]
 for name in sorted(names):
  locations=native.get(name,[]);live=len(locations)==1 and not any('.init' in x or '.exit' in x for x in locations)
  publication.append(dict(function=name,independently_checked=1,cold_native_abi=abi[name]['status'],native_sections=';'.join(locations),live_native_text=int(live),cold_abi_and_live=int(live and abi[name]['status']=='compatible'),rt_immutable_pointer_cells=cell_count[name],actually_published=0))
 write('publication.csv',publication)
 print('88 unchanged source bodies checked; compatible/live',sum(x['cold_abi_and_live'] for x in publication),'RT stored-call cells',sum(cell_count.values()),flush=True)
if __name__=='__main__':main()
