#!/usr/bin/env python3
"""Run native, earlier, duplicate-earlier and latest callers in interleaved KVM blocks."""
import argparse,gzip,importlib.util,json,os,sys,tarfile,time,traceback
from pathlib import Path
from tempfile import mkdtemp
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import command,packed,retained_work_members,CANONICAL
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--single-code',type=Path,help='load three independent copies of this compiled fixture');p.add_argument('--function',default='tnum_step');p.add_argument('--kernel-clock',action='store_true');p.add_argument('--outer-only',action='store_true',help='interpret controller burst times for prebuilt untimed callers');p.add_argument('--medium-counts',action='store_true',help='use1024-call callers and256 replays');p.add_argument('--scale-counts',action='store_true',help='use admitted untimed callers through 16,384 calls, with16 interleaved single-request chunks');p.add_argument('--work-root',type=Path,help='external regenerable scratch; compressed evidence remains under --out');p.add_argument('--report-dir',type=Path);p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-witnessed-tnum-20261020-03');a=p.parse_args();out=a.out.resolve();out.mkdir();w=out/'work'
 if a.work_root:
  a.work_root.mkdir(parents=True,exist_ok=True);backing=Path(mkdtemp(prefix=out.parent.name+'-'+out.name+'-',dir=a.work_root.resolve()));w.symlink_to(backing,target_is_directory=True)
 else:w.mkdir()
 started=time.monotonic();source=a.single_code.resolve()if a.single_code else a.source_run.resolve();state=dict(complete=False,KVM_boots=0)
 for name in ['run.py','control.cpp','report.py','audit.py']:packed(out/(name+'.gz'),(HERE/name).read_bytes())
 packed(out/'plan.json.gz',json.dumps(dict(source_run=str(source),arms=['native','older','older-copy','latest'],copies=2,blocks=48,counts=[0,4,16,64],replays=4096,chunk_requests=64,orders='all 24 arm permutations twice per copy; rotate each 64-request chunk; reverse permutation and object-load order in copy two',scope='unchanged borrowed compiled callers, shared identical native objects and original Linux body; valid tnum inputs; recipe/loop/sum costs included; all arms in each guest; no compiler,idiom or verifier changes; finite differential evidence')).encode());packed(out/'host-load.json.gz',json.dumps(dict(cpus=os.cpu_count(),loadavg=os.getloadavg(),isolated=False)).encode())
 if a.single_code:
  plan=json.loads(gzip.decompress((out/'plan.json.gz').read_bytes()));plan.update(function=a.function,scope='three identical separately loaded compiled fixtures versus native in each guest; preparation and output hashing included; finite differential evidence');packed(out/'plan.json.gz',json.dumps(plan).encode())
 if a.kernel_clock:
  plan=json.loads(gzip.decompress((out/'plan.json.gz').read_bytes()));plan['clock_selection']='kernel-default';packed(out/'plan.json.gz',json.dumps(plan).encode())
 if a.outer_only:
  plan=json.loads(gzip.decompress((out/'plan.json.gz').read_bytes()));plan['measurement']='outer-only';packed(out/'plan.json.gz',json.dumps(plan).encode())
 if a.medium_counts:
  plan=json.loads(gzip.decompress((out/'plan.json.gz').read_bytes()));plan.update(counts=[0,64,256,1024],replays=256,chunk_requests=16,orders='all24 arm permutations twice per copy; rotate arms after each16-request chunk; reverse permutation and object-load order in copy two');packed(out/'plan.json.gz',json.dumps(plan).encode())
 if a.scale_counts:
  plan=json.loads(gzip.decompress((out/'plan.json.gz').read_bytes()));plan.update(counts=[0,1024,4096,16384],replays=16,chunk_requests=1,orders='all24 arm permutations twice per copy; rotate arms after each request; reverse permutation and object-load order in copy two');packed(out/'plan.json.gz',json.dumps(plan).encode())
 try:
  for name,data in retained_work_members(a.single_code.resolve()if a.single_code else source/'timing-short',{'native.o','native-source.o'}).items():(w/name).write_bytes(data)
  contexts={}
  for label,folder in [('older','older-short'),('latest','timing-short')]:
   selected=a.single_code.resolve()if a.single_code else source/folder
   (w/(label+'.o')).write_bytes(gzip.decompress((selected/'0.o.gz').read_bytes()));contexts[label]=json.loads(gzip.decompress((selected/'context.json.gz').read_bytes()))
   packed(out/(label+'-context.json.gz'),json.dumps(contexts[label]).encode());packed(out/(label+'.o.gz'),(w/(label+'.o')).read_bytes())
  for name in ['code-readback.json.gz','call-readback.json.gz']:
   path=source/name
   if path.exists():(out/('prior-'+name)).write_bytes(path.read_bytes())
  if a.single_code:
   sections=[]
   for part in ['body','caller']:
    obj=w/(part+'.o');obj.write_bytes(gzip.decompress((a.single_code/('0-'+part+'.o.gz')).read_bytes()));data=json.loads(command(out,['llvm-readobj-18','--elf-output-style=JSON','--sections','--section-data',obj],part+'-sections'))[0]['Sections'];name='.text'if part=='body'else'syscall';slots=len(next(r['Section']['SectionData']['Bytes']for r in data if r['Section']['Name']['Name']==name))//8;sections.append(dict(part=part,old_slots=slots,new_slots=slots,bytes_equal=True))
   packed(out/'prior-code-readback.json.gz',json.dumps(dict(sections=sections)).encode())
  image=Path(contexts['latest']['image']);includes=['-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include']
  command(out,['clang++-18','-O2','-Wall','-Wextra','-Werror','-static',*includes,HERE/'control.cpp',w/'native.o',w/'native-source.o',CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/'control'],'controller')
  path=ROOT/'archive/experiments/proto/archive/native-abi/percpu-gs-origin/run.py';spec=importlib.util.spec_from_file_location('tnum_paired_transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport);packed(out/'transport.py.gz',path.read_bytes())
  for copy in [1,2]:
   label='copy-'+str(copy);state['KVM_boots']+=1;packed(out/'state.json.gz',json.dumps(state).encode());transport.guest(out,w,image,{n:w/n for n in ['control','older.o','latest.o']},f'/control {copy}'+(' --kernel-clock'if a.kernel_clock else '')+(' --scale-counts'if a.scale_counts else'')+(' --medium-counts'if a.medium_counts else'')+' > /output/stdout 2> /output/stderr\necho $? > /output/control.rc',label,timeout=1800)
   if gzip.decompress((out/label/'control.rc.gz').read_bytes()).strip()!=b'0':raise RuntimeError(label+' stopped at actual failure')
   print(label+' complete',flush=True)
  spec=importlib.util.spec_from_file_location('tnum_paired_audit',HERE/'audit.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader);reader.audit(out)
  spec=importlib.util.spec_from_file_location('tnum_paired_report',HERE/'report.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader);reader.report(out,a.report_dir);state['complete']=True
 except Exception as error:
  state['error']=str(error);packed(out/'failure.log.gz',traceback.format_exc().encode());print(error,flush=True)
 finally:
  packed(out/'state.json.gz',json.dumps(state).encode());packed(out/'clock.json.gz',json.dumps(dict(seconds=time.monotonic()-started)).encode())
  with tarfile.open(out/'work.tar.gz','w:gz')as archive:
   for entry in w.iterdir():
    if not entry.name.endswith('-guest'):archive.add(entry,arcname='work/'+entry.name)
 if not state['complete']:raise SystemExit(1)
if __name__=='__main__':main()
