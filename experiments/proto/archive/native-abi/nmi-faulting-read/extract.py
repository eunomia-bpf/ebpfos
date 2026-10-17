#!/usr/bin/env python3
"""Audit completed KVM case tables and retain failed attempts in small CSVs."""
import argparse,csv,gzip,io,json,re,subprocess,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
ERRORS=('value_errors','local_errors','timeouts','not_nmi','irq_enabled','missing_regs','changed_state','cr2_restore_errors','errors')
def unpack(p):return gzip.decompress(p.read_bytes()).decode()
def table(p):return list(csv.DictReader(io.StringIO(unpack(p))))
def write(name,rows):
 fields=list(dict.fromkeys(key for row in rows for key in row))
 with (HERE/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fields,lineterminator='\n');w.writeheader();w.writerows(rows)
 assert (HERE/name).stat().st_size<=1_000_000
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,action='append',required=True);a=p.parse_args()
 cases=[];attempts=[];programs=[];summary=[]
 for raw in a.raw:
  for mode in ('native','typed','helper'):
   guest=raw/mode
   if not guest.exists():continue
   rc=int(unpack(guest/'control.rc.gz'));rows=table(guest/'cases.csv.gz');admit=guest/'admission.csv.gz'
   attempts.append(dict(run=raw.name,mode=mode,controller_rc=rc,case_rows=len(rows),admission_error=table(admit)[0]['error'] if admit.exists() else '',executed=int(bool(rows))))
   for row in rows:
    assert row['mode']==mode
    assert int(row['mapped'])==int(row['guard_unmapped'])==1
    assert int(row['fires'])==int(row['delivered'])==int(row['calls'])==64
    assert not any(int(row[e]) for e in ERRORS)
    index=int(row['index']);fault=index>=2
    value=(0x1122334455667788 if mode=='native' else 0) if fault else (0xa5a5a5a5a5a5a5a5 if index==0 else 0)
    status=(1 if mode=='native' else -14 if mode=='helper' else 0) if fault else 0
    assert int(row['value'],16)==value and int(row['status'])==status
    # A changed CR2 demonstrates an actual recoverable page fault; Linux's
    # NMI return must then restore the interrupted value, already checked above.
    assert int(row['cr2_changes'])==(64 if fault else 0)
    cases.append(dict(run=raw.name,**row))
   if rc==0:
    assert {(int(r['cpu']),int(r['index'])) for r in rows}=={(c,i) for c in range(4) for i in range(10)} and len(rows)==40
    done=table(guest/'completion.csv.gz')[0];assert done==dict(calls='2560',recursion_misses='0',failures='0')
   if admit.exists():
    log=unpack(guest/'verifier.log.gz');s=re.search(r'processed (\d+) insns \(limit (\d+)\).*total_states (\d+) peak_states (\d+)',log)
    assert s and s[2]=='1000000'
    program=dict(run=raw.name,mode=mode,admission_error=table(admit)[0]['error'],processed=s[1],limit=s[2],total_states=s[3],peak_states=s[4],executed=int(rc==0))
    if (guest/'program.csv.gz').exists():program.update(table(guest/'program.csv.gz')[0])
    programs.append(program)
 final=a.raw[-1];images=[]
 (final/'extract.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
 for mode in ('native','typed','helper'):
  images.append(json.loads(unpack(final/(mode+'-command.json.gz')))['image_sha256'])
  rows=[r for r in cases if r['run']==final.name and r['mode']==mode];assert len(rows)==40
  assert int(unpack(final/mode/'control.rc.gz'))==0
  log=unpack(final/mode/'kernel.log.gz');assert not re.search(r'BUG:|WARNING:|Oops:|Kernel panic|watchdog: BUG',log)
  summary.append(dict(run=final.name,mode=mode,calls=sum(int(r['calls']) for r in rows),successful_reads=sum(int(r['calls']) for r in rows if int(r['index'])<2),faulting_reads=sum(int(r['calls']) for r in rows if int(r['index'])>=2),cr2_changes=sum(int(r['cr2_changes']) for r in rows),cr2_restore_errors=0,local_errors=0,context_errors=0,recursion_misses=0))
  if mode!='native':
   data=gzip.decompress((final/mode/'jit.bin.gz').read_bytes());lengths=table(final/mode/'function-lengths.csv.gz');assert sum(int(r['bytes']) for r in lengths)==len(data)
   offset=0
   for row in lengths:
    size=int(row['bytes'])
    with tempfile.NamedTemporaryFile(dir=final) as binary:
     binary.write(data[offset:offset+size]);binary.flush()
     out=subprocess.check_output(['objdump','-D','-b','binary','-m','i386:x86-64',binary.name])
    (final/(mode+'-jit-function-'+row['function']+'.log.gz')).write_bytes(gzip.compress(out));offset+=size
 assert len(set(images))==1
 write('cases.csv',cases);write('attempts.csv',attempts);write('programs.csv',programs);write('summary.csv',summary)
 print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
