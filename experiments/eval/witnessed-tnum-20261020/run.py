#!/usr/bin/env python3
"""Price witnessed tnum_step with valid scalar inputs and existing BSR lowering."""
import argparse,csv,gzip,importlib.util,json,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def packed(path,value):path.write_bytes(gzip.compress(value))
def comparison(out,compiler):
 packed(out/'executed-comparison.py.gz',Path(__file__).read_bytes())
 functions=out/'comparison-functions.txt';functions.write_text('tnum_step\n')
 source=out/'timing-short';destination=out/'older-short';log=out/'older-short.log'
 command=[sys.executable,str(HERE.parent/'witnessed-pure-20261020/run.py'),'--out',str(destination),'--compiler',str(compiler.resolve()),'--source-ir',str(source/'source.bc.gz'),'--functions',str(functions),'--tnum-inputs','--short-counts','--report-dir',str(ROOT/'.build/wk-whole-kernel/tnum-comparison'/out.name)]
 with log.open('wb')as stream:result=subprocess.run(command,stdout=stream,stderr=subprocess.STDOUT,cwd=ROOT)
 packed(log.with_suffix('.log.gz'),log.read_bytes());log.unlink();functions.unlink()
 if result.returncode:raise RuntimeError('older compiler comparison failed; raw retained')
 path=HERE.parent/'witnessed-void-20261020/audit.py';spec=importlib.util.spec_from_file_location('tnum_comparison_audit',path);audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)
 calls=audit.audit(destination,label='jit',function='tnum_step');packed(out/'older-calls.json.gz',json.dumps(calls).encode())
 if gzip.decompress((source/'source.bc.gz').read_bytes())!=gzip.decompress((destination/'source.bc.gz').read_bytes()):raise ValueError('comparison source inputs differ')
 def section(folder,part,name):
  result=subprocess.check_output(['llvm-readobj-18','--elf-output-style=JSON','--sections','--section-data',str(folder/'work'/('0-'+part+'.o'))]);sections=json.loads(result)[0]['Sections']
  return bytes(next(r['Section']['SectionData']['Bytes']for r in sections if r['Section']['Name']['Name']==name))
 code=[]
 for part,name in [('body','.text'),('caller','syscall')]:
  before=section(destination,part,name);after=section(source,part,name);code.append(dict(part=part,old_slots=len(before)//8,new_slots=len(after)//8,bytes_equal=before==after))
 packed(out/'code-readback.json.gz',json.dumps(dict(source_IR_equal=True,sections=code,native_objects_equal=all((source/'work'/n).read_bytes()==(destination/'work'/n).read_bytes()for n in ['native.o','native-source.o']))).encode())

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--compiler',type=Path,default=ROOT/'.build/wk-whole-kernel/20261020T191837Z');p.add_argument('--selected-run',type=Path,default=ROOT/'results/wk-witnessed-pure-20261020-16');p.add_argument('--jobs',type=int,default=4);p.add_argument('--compare-compiler',type=Path,default=ROOT/'.build/wk-whole-kernel/20261020T070321Z');p.add_argument('--refused-run',type=Path);p.add_argument('--prior-run',type=Path,action='append',default=[]);a=p.parse_args();out=a.out.resolve();out.mkdir();started=time.monotonic()
 if a.prior_run:packed(out/'prior-attempts.json.gz',json.dumps([json.loads(gzip.decompress((r/'attempt-failure.json.gz').read_bytes()))for r in a.prior_run]).encode())
 if a.refused_run:
  packed(out/'prior-refusals.csv.gz',gzip.decompress((a.refused_run/'refusals.csv.gz').read_bytes()));packed(out/'refused-run.json.gz',json.dumps(dict(raw=str(a.refused_run.resolve().relative_to(ROOT)),KVM_boots=8)).encode())
 for name in ['run.py','report.py']:packed(out/(name+'.gz'),(HERE/name).read_bytes())
 packed(out/'prior-current.csv.gz',(HERE.parent/'witnessed-sparse-20261020/results.csv').read_bytes())
 packed(out/'plan.json.gz',json.dumps(dict(function='tnum_step',compiler=str(a.compiler.resolve()),selected_run=str(a.selected_run.resolve()),maximum_calls=64,replays=4096,blocks=32,copies=2,fallback='none; 64-call study declared after the older compiler refused both 16384/1024-copy windows; retain every refusal; no compiler or verifier change',scope='unchanged tnum_step body; physical three i64 words; disjoint value/mask, bounded 16-bit mask, bounds at maximum/below minimum/interior/minimum; full native-source differential, no live verifier integration or new compiler rule')).encode())
 functions=out/'functions.txt';functions.write_text('tnum_step\n');packed(out/'functions.txt.gz',functions.read_bytes())
 protocols=[]
 for label,scale in [('timing-short',False)]:
  command=[sys.executable,str(HERE.parent/'witnessed-pure-20261020/run.py'),'--out',str(out/label),'--compiler',str(a.compiler.resolve()),'--selected-run',str(a.selected_run.resolve()),'--functions',str(functions),'--tnum-inputs','--jobs',str(a.jobs),'--report-dir',str(ROOT/'.build/wk-whole-kernel/tnum-derived'/out.name/label)]
  command.append('--short-counts')
  log=out/(label+'.log')
  with log.open('wb')as stream:result=subprocess.run(command,stdout=stream,stderr=subprocess.STDOUT,cwd=ROOT)
  packed(log.with_suffix('.log.gz'),log.read_bytes());log.unlink()
  if result.returncode:raise SystemExit('tnum fixture failed; raw retained')
  with gzip.open(out/label/'report.csv.gz','rt')as stream:rows=list(csv.DictReader(stream))
  admitted=[r for r in rows if r['kind']=='admission'and r['status']=='admitted'];protocols.append(label);packed(out/'protocols.json.gz',json.dumps(protocols).encode())
  print(label+' complete; '+str(len(admitted))+'/2 admitted',flush=True)
  if len(admitted)==2:break
 else:raise SystemExit('declared 64-call fixture refused; raw retained')
 functions.unlink()
 path=HERE.parent/'witnessed-void-20261020/audit.py';spec=importlib.util.spec_from_file_location('tnum_audit',path);audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)
 calls=audit.audit(out/protocols[-1],label='jit',function='tnum_step');packed(out/'calls.json.gz',json.dumps(calls).encode())
 comparison(out,a.compare_compiler)
 spec=importlib.util.spec_from_file_location('tnum_report',HERE/'report.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader);reader.report(out)
 packed(out/'clock.json.gz',json.dumps(dict(elapsed_seconds=time.monotonic()-started,returncode=0)).encode())
if __name__=='__main__':main()
