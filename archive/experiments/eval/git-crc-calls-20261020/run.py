#!/usr/bin/env python3
"""Price witnessed CRC component calls, with retained refusals and stock-JIT readback."""
import argparse,gzip,importlib.util,json,os,sys,tarfile,time,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];sys.path.insert(0,str(HERE));import prepare
def packed(path,value):path.write_bytes(gzip.compress(json.dumps(value,indent=2).encode()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-git-crc-agent-20261020-07');p.add_argument('--compiler',type=Path,default=ROOT/'.build/wk-whole-kernel/20261020T153528Z');p.add_argument('--prior-run',type=Path,action='append',default=[]);a=p.parse_args();out=a.out.resolve();out.mkdir();started=time.monotonic()
 plan=dict(lengths=[0,8,64,1024,8192],maximum=1024,fallback_maximum=64,counts='0, maximum/16, maximum/4, maximum',blocks=32,replays=8,copies=2,source_run=str(a.source_run.resolve()),qualification='all three separately loaded base/unchanged/proposal arms, CRC boundaries; retry the 64-call driver only after a real 1024-call refusal',orders='six compiled arm orders by block, native arm order alternates; copy two reverses both, lengths/counts reverse by block',scope='witnessed Git CRC component export, including original kernel CRC or four-byte proposal, owner writes, wrapper, loop and return accumulation; independent native source/candidate; ordinary U279 coverage remains17')
 packed(out/'plan.json.gz',plan);packed(out/'host-load.json.gz',dict(cpus=os.cpu_count(),loadavg=os.getloadavg(),isolated=False));state=dict(complete=False,KVM_boots=0,phase='preparing',maximum=None);packed(out/'state.json.gz',state)
 packed(out/'prior-attempts.json.gz',[dict(raw=str(p.resolve()),**json.loads(gzip.decompress((p/'state.json.gz').read_bytes())))for p in a.prior_run])
 for name in ['measure.h','driver.cpp','control.cpp','prepare.py','run.py','report.py','audit.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 try:
  w,context=prepare.prepare(out,a.source_run.resolve(),a.compiler.resolve());path=ROOT/'archive/experiments/proto/archive/native-abi/percpu-gs-origin/run.py';spec=importlib.util.spec_from_file_location('crc_call_transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport);(out/'transport.py.gz').write_bytes(gzip.compress(path.read_bytes()))
  def guest(mode,repeat,maximum,label):
   files={name:w/name for name in ['unchanged.o','proposal.o','manager.o','required.bin','candidate.bin']};files.update({'base.o':w/('base-'+str(maximum)+'.o'),'control':w/('control-'+str(maximum))});state.update(phase=label,KVM_boots=state['KVM_boots']+1);packed(out/'state.json.gz',state)
   transport.guest(out,w,Path(context['image']),files,f'/control {mode} {repeat} {maximum} > /output/stdout 2> /output/stderr\necho $? > /output/control.rc',label,timeout=1800)
   rc=gzip.decompress((out/label/'control.rc.gz').read_bytes()).strip();print(label+' rc='+rc.decode(),flush=True);return rc==b'0'
  maximum=1024
  if not guest('qualify',1,maximum,'qualify-1024'):
   maximum=64
   if not guest('qualify',1,maximum,'qualify-64'):raise RuntimeError('Both declared caller bounds refused; first raw failures retained')
  state['maximum']=maximum;packed(out/'state.json.gz',state)
  for repeat in [1,2]:
   for mode in ['native','compiled']:
    if not guest(mode,repeat,maximum,mode+'-'+str(repeat)):raise RuntimeError(mode+'-'+str(repeat)+' failed; raw output retained')
  spec=importlib.util.spec_from_file_location('crc_call_jit_audit',HERE/'audit.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader);reader.audit(out)
  state.update(complete=True,phase='complete')
 except Exception as error:
  state.update(error=str(error),phase='stopped at actual failure');(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()));print(str(error),flush=True)
 finally:
  packed(out/'state.json.gz',state);packed(out/'clock.json.gz',dict(seconds=time.monotonic()-started));w=out/'work'
  if w.exists():
   with tarfile.open(out/'work.tar.gz','w:gz')as archive:
    for entry in w.iterdir():
     if not entry.name.endswith('-guest'):archive.add(entry,arcname='work/'+entry.name)
  spec=importlib.util.spec_from_file_location('crc_call_report',HERE/'report.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader);reader.report(out)
 if not state['complete']:raise SystemExit(1)
if __name__=='__main__':main()
