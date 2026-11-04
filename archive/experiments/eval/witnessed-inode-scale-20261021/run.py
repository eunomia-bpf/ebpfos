#!/usr/bin/env python3
"""Reuse the complete inode fixture for separately reported TSC and HPET curves."""
import argparse,ctypes,csv,gzip,hashlib,io,json,os,shutil,stat,subprocess,sys,tempfile,time,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import retained_work_members
def packed(path,value):path.write_bytes(gzip.compress(json.dumps(value).encode()))
def record(path):return json.loads(gzip.decompress(path.read_bytes()))
def digest(path):
 with path.open('rb')as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def relocate(out,epochs=None):
 # Only inactive, owned generated ELF tools. No IR, BTF, images or raw payloads.
 epochs=epochs if epochs is not None else ['20261021T022122Z','20261021T025145Z','20261021T025935Z','wk-open-image-20261019T194106Z'];names={'loader','linker','field-tool','driver','compiled-calls','result-codec','units'};base=ROOT/'.build/wk-whole-kernel';destination=Path('/var/tmp/ebpfos-wk-inactive-20261021')/out.name/'direct-elf';rows=[]
 libc=ctypes.CDLL(None,use_errno=True);exchange=libc.renameat2;exchange.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint];exchange.restype=ctypes.c_int
 def swap(left,right):
  if exchange(-100,os.fsencode(left),-100,os.fsencode(right),2):raise OSError(ctypes.get_errno(),'rename exchange')
 before=shutil.disk_usage(ROOT).free
 for epoch in epochs:
  folder=base/epoch
  if not folder.is_dir()or folder.is_symlink():continue
  for source in sorted(folder.iterdir()):
   if source.is_symlink()or not(source.name in names or source.suffix=='.so'):continue
   info=source.stat()
   if not stat.S_ISREG(info.st_mode)or info.st_nlink!=1:continue
   with source.open('rb')as stream:
    if stream.read(4)!=b'\x7fELF':continue
   dynamic=subprocess.run(['readelf','-d',str(source)],capture_output=True,check=True).stdout
   if b'ORIGIN'in dynamic:continue
   target=destination/epoch/source.name;target.parent.mkdir(parents=True,exist_ok=True)
   if target.exists():raise FileExistsError(target)
   original=digest(source);shutil.copy2(source,target)
   if digest(target)!=original or stat.S_IMODE(target.stat().st_mode)!=stat.S_IMODE(info.st_mode)or target.stat().st_mtime_ns!=info.st_mtime_ns:raise ValueError('ELF copy differs')
   now=source.stat()
   if(now.st_ino,now.st_size,now.st_mtime_ns)!=(info.st_ino,info.st_size,info.st_mtime_ns):raise ValueError('inactive ELF changed during copy')
   temporary=source.with_name('.wk-relocate-'+str(os.getpid())+'-'+source.name);temporary.symlink_to(target);swap(source,temporary)
   saved=temporary.stat()
   if(saved.st_ino,saved.st_size,saved.st_mtime_ns)!=(info.st_ino,info.st_size,info.st_mtime_ns)or digest(source)!=original:
    swap(source,temporary);temporary.unlink();raise ValueError('ELF changed at exchange')
   temporary.unlink();rows.append(dict(source=str(source.relative_to(ROOT)),backing=str(target),bytes=info.st_size,allocated_file_bytes=info.st_blocks*512,mode=stat.S_IMODE(info.st_mode),sha256=original,byte_equal=True,alias_preserved=True));packed(out/'storage-relocation.json.gz',dict(before_available_bytes=before,after_available_bytes=shutil.disk_usage(ROOT).free,relocations=rows,scope='owned inactive generated ELF tools only; canonical inputs and raw retained; allocated file bytes are not net shared-filesystem reclamation'))
 return rows
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-witnessed-inode-flags-20261021-02');p.add_argument('--work-root',type=Path,default=Path('/var/tmp/ebpfos-wk-eval-work'));p.add_argument('--relocate-inactive-builds',action='store_true');p.add_argument('--report-dir',type=Path);a=p.parse_args();out=a.out.resolve();out.mkdir();state=dict(complete=False,KVM_boots=0,phase='prepare');packed(out/'state.json.gz',state)
 plan=dict(selected_before_run_ns=time.time_ns(),source_run=str(a.source_run.resolve()),clocks=['tsc','hpet'],counts=[0,1,16,64,256,1024,4096,16384],controlled_names=23,scope='exact existing inode BPF/native objects; complete private inode and empty operation table; clock classes kept separate; no new function coverage,source/pass/verifier changes or agent decision; TSC eligibility checked without forcing it, at most one clock-only retry')
 packed(out/'plan.json.gz',plan)
 for name in ['run.py','report.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 errors=[];catalog=None
 try:
  if a.relocate_inactive_builds:relocate(out)
  a.work_root.mkdir(parents=True,exist_ok=True);s=io.StringIO(newline='');writer=csv.DictWriter(s,fieldnames=['fixture','function','source_run'],lineterminator='\n');writer.writeheader();writer.writerow(dict(fixture='inode',function='d_flags_for_inode',source_run=str(a.source_run.resolve())));data=s.getvalue().encode();(out/'catalog.csv.gz').write_bytes(gzip.compress(data))
  with tempfile.NamedTemporaryFile(prefix=out.name+'-',suffix='.csv',dir=a.work_root,delete=False)as stream:catalog=Path(stream.name);stream.write(data)
  for clock in plan['clocks']:
   state['phase']=clock;packed(out/'state.json.gz',state);argv=[sys.executable,HERE.parent/'witnessed-request-scale-20261021/run.py','--out',out/clock,'--catalog',catalog,'--clock',clock,'--controlled-names','23','--work-root',a.work_root.resolve(),'--report-dir',ROOT/'.build/wk-whole-kernel/inode-scale-child'/out.name/clock];result=subprocess.run(list(map(str,argv)),cwd=ROOT,capture_output=True);(out/(clock+'-run.log.gz')).write_bytes(gzip.compress(result.stdout+result.stderr));child=record(out/clock/'state.json.gz');state['KVM_boots']+=child['KVM_boots'];packed(out/'state.json.gz',state)
   if not child['complete']or result.returncode:errors.append(dict(clock=clock,returncode=result.returncode,error=child.get('error','child incomplete')))
   else:
    audited=subprocess.run(list(map(str,[sys.executable,HERE.parent/'witnessed-inode-flags-20261021/audit.py',out/clock,'--request-fixture','inode','--work-root',a.work_root.resolve()])),cwd=ROOT,capture_output=True);(out/(clock+'-body-readback.log.gz')).write_bytes(gzip.compress(audited.stdout+audited.stderr));audited.check_returncode()
   print(clock+' reported',flush=True)
  names={'inode-control','inode.o','inode/native.o','inode/native-source.o'};left=retained_work_members(out/'tsc',names);right=retained_work_members(out/'hpet',names);checks=[dict(artifact=name,bytes=len(left[name]),byte_equal=left[name]==right[name])for name in sorted(names)];packed(out/'clock-input-readback.json.gz',checks)
  if not all(r['byte_equal']for r in checks):errors.append(dict(stage='binary comparison',error='clock classes did not reuse identical controller/source bytes'))
  state.update(complete=not errors,phase='complete'if not errors else'reported actual refusal')
 except Exception as error:errors.append(dict(error=str(error)));state['phase']='stopped';(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()))
 finally:
  if catalog is not None:catalog.unlink(missing_ok=True)
  state['errors']=errors;packed(out/'state.json.gz',state);argv=[sys.executable,HERE/'report.py',out]
  if a.report_dir:argv+=['--report-dir',a.report_dir.resolve()]
  subprocess.run(list(map(str,argv)),cwd=ROOT,check=True)
 if not state['complete']:raise SystemExit(1)
if __name__=='__main__':main()
