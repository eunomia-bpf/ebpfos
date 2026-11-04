#!/usr/bin/env python3
"""Compile untimed callers and measure whole bursts without changing Linux bodies."""
import argparse,gzip,importlib.util,json,subprocess,sys,time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import retained_work_members
def packed(p,value):p.write_bytes(gzip.compress(json.dumps(value).encode()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-witnessed-tnum-20261020-03');p.add_argument('--clock-run',type=Path,default=ROOT/'results/wk-witnessed-tnum-clock-20261020-01');p.add_argument('--wait-clock',action='store_true');p.add_argument('--compiled-code',type=Path);p.add_argument('--prior-run',type=Path,action='append',default=[]);a=p.parse_args();out=a.out.resolve();out.mkdir();code=a.compiled_code.resolve()if a.compiled_code else out/'code';
 if not a.compiled_code:code.mkdir()
 source=a.source_run.resolve();started=time.monotonic();names=out/'functions.txt';names.write_text('tnum_step\n')
 packed(out/'plan.json.gz',dict(selected_before_run_ns=time.time_ns(),source_run=str(source),compiled_code=str(code),reused_code=bool(a.compiled_code),clock_run=str(a.clock_run.resolve()),measurement='outer burst CLOCK_MONOTONIC,64 requests per bracket; paired64-minus16 windows; per-request elapsed must be zero',scope='original Linux source IR and compiler snapshots unchanged; fixture caller omits its timer reads,source calls retained; syscall transport and control work included in outer estimates'))
 for n in ['run.py','report.py']:(out/(n+'.gz')).write_bytes(gzip.compress((HERE/n).read_bytes()))
 def compile(label,folder):
  context=json.loads(gzip.decompress((source/folder/'context.json.gz').read_bytes()));compiler=ROOT/'.build/wk-whole-kernel'/Path(context['census']).name.removeprefix('wk-');log=out/(label+'.log')
  command=[sys.executable,str(HERE.parent/'witnessed-pure-20261020/run.py'),'--out',str(code/folder),'--compiler',str(compiler),'--source-ir',str(source/folder/'source.bc.gz'),'--functions',str(names),'--tnum-inputs','--short-counts','--outer-clock','--compile-only']
  with log.open('wb')as stream:result=subprocess.run(command,cwd=ROOT,stdout=stream,stderr=subprocess.STDOUT)
  (out/(label+'.log.gz')).write_bytes(gzip.compress(log.read_bytes()));log.unlink();result.check_returncode()
 if not a.compiled_code:
  with ThreadPoolExecutor(max_workers=2)as pool:list(pool.map(lambda item:compile(*item),[('latest','timing-short'),('older','older-short')]))
 # Reuse the existing ELF-byte comparison and native-object comparison without another guest.
 def section(folder,part):
  data=json.loads(subprocess.check_output(['llvm-readobj-18','--elf-output-style=JSON','--sections','--section-data',str(folder/'work'/('0-'+part+'.o'))]))[0]['Sections'];name='.text'if part=='body'else'syscall';return bytes(next(r['Section']['SectionData']['Bytes']for r in data if r['Section']['Name']['Name']==name))
 rows=[]
 for part in ['body','caller']:
  old=section(code/'older-short',part);new=section(code/'timing-short',part);rows.append(dict(part=part,old_slots=len(old)//8,new_slots=len(new)//8,bytes_equal=old==new))
 packed(code/'code-readback.json.gz',dict(source_IR_equal=gzip.decompress((code/'older-short/source.bc.gz').read_bytes())==gzip.decompress((code/'timing-short/source.bc.gz').read_bytes()),sections=rows,native_objects_equal=all((code/'older-short/work'/n).read_bytes()==(code/'timing-short/work'/n).read_bytes()for n in ['native.o','native-source.o'])))
 source_comparisons=[]
 for label,folder in [('latest','timing-short'),('older','older-short')]:
  original=retained_work_members(source/folder,{'native-source.o'})['native-source.o'];reference=code/(label+'-reference-body.o');reference.write_bytes(gzip.decompress((source/folder/'0-body.o.gz').read_bytes()))
  data=json.loads(subprocess.check_output(['llvm-readobj-18','--elf-output-style=JSON','--sections','--section-data',str(reference)]))[0]['Sections'];body=bytes(next(r['Section']['SectionData']['Bytes']for r in data if r['Section']['Name']['Name']=='.text'))
  source_comparisons.append(dict(compiler=label,native_source_equal=original==(code/folder/'work/native-source.o').read_bytes(),BPF_body_equal=body==section(code/folder,'body')));reference.unlink()
 packed(out/'source-code-readback.json.gz',source_comparisons)
 packed(out/'prior-runs.json.gz',[str(r.resolve())for r in a.prior_run]);names.unlink()
 if a.wait_clock:
  while not(a.clock_run/'executed-clock-report.py.gz').exists():time.sleep(2)
 (out/'prior-clock.csv.gz').write_bytes((a.clock_run/'report.csv.gz').read_bytes())
 command=[sys.executable,str(HERE.parent/'witnessed-tnum-paired-20261020/run.py'),'--out',str(out/'timing'),'--source-run',str(code),'--kernel-clock','--outer-only','--report-dir',str(ROOT/'.build/wk-whole-kernel/tnum-outer-derived'/out.name)]
 result=subprocess.run(command,cwd=ROOT)
 spec=importlib.util.spec_from_file_location('tnum_outer_report',HERE/'report.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader);reader.report(out);packed(out/'clock.json.gz',dict(seconds=time.monotonic()-started,returncode=result.returncode));raise SystemExit(result.returncode)
if __name__=='__main__':main()
