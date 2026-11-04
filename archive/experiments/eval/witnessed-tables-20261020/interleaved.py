#!/usr/bin/env python3
"""Price untimed callers: native and three identical compiled copies per guest."""
import argparse,gzip,json,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def compare(raw,protocol):
 code=raw/'untimed';reference=raw/protocol
 def text(folder):
  path=folder/'source-comparison.o';path.write_bytes(gzip.decompress((folder/'0-body.o.gz').read_bytes()))
  data=json.loads(subprocess.check_output(['llvm-readobj-18','--elf-output-style=JSON','--sections','--section-data',str(path)]))[0]['Sections'];path.unlink();return bytes(next(r['Section']['SectionData']['Bytes']for r in data if r['Section']['Name']['Name']=='.text'))
 sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
 from run_minmax import retained_work_members
 result=dict(source_IR_equal=gzip.decompress((code/'source.bc.gz').read_bytes())==gzip.decompress((reference/'source.bc.gz').read_bytes()),source_BPF_text_equal=text(code)==text(reference),native_source_object_equal=retained_work_members(code,{'native-source.o'})['native-source.o']==retained_work_members(reference,{'native-source.o'})['native-source.o'])
 (raw/'source-comparison.json.gz').write_bytes(gzip.compress(json.dumps(result).encode()))
def interleaved(raw,compiler,selected,functions):
 code=raw/'untimed';command=[sys.executable,str(HERE.parent/'witnessed-pure-20261020/run.py'),'--out',str(code),'--compiler',str(compiler),'--selected-run',str(selected),'--functions',str(functions),'--owned-tables','--short-counts','--outer-clock','--compile-only'];log=raw/'untimed-build.log'
 with log.open('wb')as stream:result=subprocess.run(command,cwd=ROOT,stdout=stream,stderr=subprocess.STDOUT)
 (raw/'untimed-build.log.gz').write_bytes(gzip.compress(log.read_bytes()));log.unlink();result.check_returncode()
 protocols=json.loads(gzip.decompress((raw/'protocols.json.gz').read_bytes()));compare(raw,protocols[-1])
 subprocess.run([sys.executable,str(HERE.parent/'witnessed-tnum-paired-20261020/run.py'),'--out',str(raw/'interleaved'),'--single-code',str(code),'--function',functions.read_text().split()[0],'--outer-only','--report-dir',str(ROOT/'.build/wk-whole-kernel/tables-interleaved-derived'/raw.name)],cwd=ROOT,check=True)
if __name__=='__main__':p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--functions',type=Path,default=HERE/'functions.txt');p.add_argument('--compiler',type=Path,default=ROOT/'.build/wk-whole-kernel/20261020T191837Z');p.add_argument('--selected-run',type=Path,default=ROOT/'results/wk-witnessed-pure-20261020-16');a=p.parse_args();interleaved(a.raw.resolve(),a.compiler.resolve(),a.selected_run.resolve(),a.functions.resolve())
