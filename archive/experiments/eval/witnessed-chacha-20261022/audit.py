#!/usr/bin/env python3
"""Audit the recorded write-permission refusal; successful prices require timing readback."""
import argparse,csv,gzip,json,re,struct,subprocess,tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent

def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.open(p,'rt')))
def elf_slots(p):
 b=p.read_bytes();assert b[:6]==b'\x7fELF\x02\x01'and struct.unpack_from('<H',b,18)[0]==247;off=struct.unpack_from('<Q',b,40)[0];width,count,strings=struct.unpack_from('<HHH',b,58);sections=[struct.unpack_from('<IIQQQQIIQQ',b,off+i*width)for i in range(count)];names=sections[strings];pool=b[names[4]:names[4]+names[5]];result=[]
 for name,kind,flags,addr,start,size,link,info,align,entry in sections:
  if flags&4 and size:
   assert size%8==0;result.append(dict(section=pool[name:].split(b'\0',1)[0].decode(),bytes=size,instruction_slots=size//8))
 return result
def audit(raw,report=None):
 state=record(raw/'state.json.gz');assert state['complete']and state['compiled']and not state['paired_complete']and state['KVM_boots']==1 and state['paired_returncode']==1
 if(raw/'supervisor-exit.json.gz').exists():assert record(raw/'supervisor-exit.json.gz')['returncode']==0
 assert record(raw/'source-extraction.json.gz')['returncode']==0 and record(raw/'source-abi.json.gz')['returncode']==0
 assert record(raw/'host-differential.json.gz')['returncode']==0 and table(raw/'native.csv.gz')==[dict(checked_requests='20480',source_calls='348160',seed_values='4096',round_classes='4',rejected_invalid_count='1')]
 assert state['native_checked']==20480
 context=record(raw/'untimed/context.json.gz');identity=context['compiler_identity'];assert identity['source_key']==identity['source_key_after']
 assert table(raw/'untimed/manifest.csv.gz')==[dict(id='0',function='chacha_permute',entry='wk_cost_0',status='ready',reason='')]
 actual=table(raw/'paired/copy-1/admission.csv.gz');assert len(actual)==3 and {r['arm']for r in actual}=={'older','older-copy','latest'}and all(r['status']=='load_failure'and r['result']=='-13'and int(r['entry_slots'])>0and r['translated_slots']=='0'and r['jit_bytes']=='0'for r in actual)
 assert table(raw/'paired/copy-1/functions.csv.gz')==[] and gzip.decompress((raw/'paired/copy-1/stdout.gz').read_bytes()).strip()==b''and gzip.decompress((raw/'paired/copy-1/control.rc.gz').read_bytes()).strip()==b'3'
 records=[]
 for arm in ['older','older-copy','latest']:
  log=gzip.decompress((raw/'paired/copy-1'/(arm+'-verifier.log.gz')).read_bytes()).decode();assert log.splitlines()[0]=='only read is supported';m=re.search(r'processed (\d+) insns \(limit (\d+)\)',log);assert m and int(m[1])>0 and m[2]=='1000000';records.append(dict(arm=arm,message=log.splitlines()[0],processed_insns=int(m[1]),instruction_limit=int(m[2]),instruction='',error_class='typed object write permission',owner='V types'))
 original=gzip.decompress((raw/'untimed/0.o.gz').read_bytes());assert original==(raw/'paired/work/older.o').read_bytes()==(raw/'paired/work/latest.o').read_bytes();sections=elf_slots(raw/'paired/work/latest.o')
 # The prepared native caller must still call the extracted source function.
 native_ir=subprocess.check_output(['llvm-dis-18',raw/'untimed/work/drivers/native.bc','-o','-'],text=True);assert re.search(r'call[^\n]*@chacha_permute\(',native_ir)
 archives=[]
 for path in sorted(raw.rglob('work.tar.gz')):
  count=size=0
  with tarfile.open(path,'r|gz')as stream:
   for member in stream:
    if member.isfile():assert stream.extractfile(member).read()==(path.parent/member.name).read_bytes(),member.name;count+=1;size+=member.size
  archives.append(dict(path=str(path.relative_to(raw)),files=count,bytes=size,byte_equal=True))
 assert len(archives)==3
 proof=dict(function='chacha_permute',compiled=True,source_native_calls_retained=True,actual_KVM_attempts=1,failed_loads=3,admitted_instances=0,timing_samples=0,new_controlled_prices=0,controlled_scale_coverage=27,denominator=279,native_host_checked_requests=20480,native_host_source_calls=348160,native_host_seed_values=4096,round_classes=4,compiler_source_key=identity['source_key'],body_and_loaded_ELFs_equal=True,executable_instruction_slots=sum(s['instruction_slots']for s in sections),work_archives_byte_equal=len(archives),new_agent_decisions=0,new_savings_credit_ns=0)
 if report:
  rows=list(csv.DictReader(report.open()));counts={r['metric']:r['value']for r in rows if r['kind']=='readback'}
  for key,value in proof.items():assert counts[key]==str(value),key
  failures=[r for r in rows if r['kind']=='verifier_failure'];assert len(failures)==3
  for row,expected in zip(failures,records):
   for key,value in expected.items():assert row[key]==str(value),(key,row[key],value)
 (raw/'independent-controls.json.gz').write_bytes(gzip.compress(json.dumps(proof).encode()));(raw/'verifier-readback.json.gz').write_bytes(gzip.compress(json.dumps(records).encode()));(raw/'ELF-sections.json.gz').write_bytes(gzip.compress(json.dumps(sections).encode()));(raw/'archive-readback.json.gz').write_bytes(gzip.compress(json.dumps(archives).encode()));(raw/'executed-audit.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()));print(json.dumps(proof))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report',type=Path);a=p.parse_args();audit(a.raw.absolute(),a.report)
