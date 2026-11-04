#!/usr/bin/env python3
"""Measure existing linked CRC components across nested Git pack sizes."""
import argparse,gzip,importlib.util,json,os,random,shutil,subprocess,sys,tarfile,time,traceback
from pathlib import Path
from tempfile import mkdtemp
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import command,retained_work_members
IMAGE=Path('/workspaces/canonical/wk-live-20261017/runtime358/image')
def packed(p,v):p.write_bytes(gzip.compress(json.dumps(v).encode()))
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-git-crc-frozen-refresh-20261021-01');p.add_argument('--fixtures',type=Path,default=ROOT/'results/wk-git-crc-source-pack-20261020-01');p.add_argument('--resident-run',type=Path,default=ROOT/'results/wk-git-crc-resident-refresh-20261021-01');p.add_argument('--work-root',type=Path,default=Path('/var/tmp/ebpfos-wk-eval-work'));p.add_argument('--report-dir',type=Path);a=p.parse_args();out=a.out.resolve();out.mkdir();a.work_root.mkdir(parents=True,exist_ok=True);w=Path(mkdtemp(prefix=out.name+'-',dir=a.work_root.resolve()));(out/'work').symlink_to(w,target_is_directory=True);started=time.monotonic();state=dict(complete=False,KVM_boots=0,phase='preparation');packed(out/'state.json.gz',state)
 revision=record(a.fixtures/'plan.json.gz')['source_revision'];plan=dict(selected_before_run_ns=time.time_ns(),source_run=str(a.source_run.resolve()),resident_run=str(a.resident_run.resolve()),source_revision=revision,objects=[1,4,32,128],bytes_per_object=65536,cases=['source','uniform'],copies=2,blocks=24,replays=4,arms=['original','selected','native-source','native-zlib'],selection='first128 lexically sorted C blobs >=65536 bytes under fs/kernel/mm; first65536 bytes each; sizes are nested object prefixes; uniform uses deterministic seed0x574b53495a45',orders='all24 arm permutations; rotate all4 positions across4 replays; fixture,allocation,warmup and base arm orders reverse in copy2',scope='unchanged original Linux compiled CRC and existing four-byte proposal through public userspace zlib API; unmodified Git index-pack; one private linked owner per compiled arm; full job includes fork/exec/dispatch/wait; checking outside timer; warm pack; no new retention decision or agent-payback credit')
 packed(out/'plan.json.gz',plan);packed(out/'host-load.json.gz',dict(cpus=os.cpu_count(),loadavg=os.getloadavg(),isolated=False));
 for name in ['run.py','report.py','control.cpp']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 env=dict(os.environ,GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='/dev/null');repo=w/'fixture.git'
 def git(label,args,data=None):return command(out,args,label,input=data,env=env,cwd='/var/tmp')
 try:
  names={'base.o','unchanged.o','proposal.o','manager.o','required.bin','candidate.bin','wkcrc.so'};restored=retained_work_members(a.source_run,names)
  for name,data in restored.items():(w/name).write_bytes(data)
  (out/'source-context.json.gz').write_bytes((a.source_run/'context.json.gz').read_bytes())
  for name in ['api.h','manager.h','bound.h','fixture.h','load.h','link.h']:(w/name).write_bytes(gzip.decompress((a.source_run/(name+'.gz')).read_bytes()))
  for name,target in [('control.cpp','resident-control.cpp'),('support.h','support.h')]:(w/target).write_bytes(gzip.decompress((a.resident_run/(name+'.gz')).read_bytes()))
  for directory in [w/'archive/experiments/rt-component-runtime/sha-init',w/'runtime/link/compiled']:directory.mkdir(parents=True)
  for name in ['manager.h','bound.h','fixture.h']:(w/'archive/experiments/rt-component-runtime/sha-init'/name).write_bytes((w/name).read_bytes())
  for name in ['load.h','link.h']:(w/'runtime/link/compiled'/name).write_bytes((w/name).read_bytes())
  listing=git('source-list',['git','-C',ROOT/'kernel','ls-tree','-r','-l',revision]).decode();eligible=[]
  for line in listing.splitlines():
   metadata,path=line.split('\t',1);parts=metadata.split()
   if path.startswith(('fs/','kernel/','mm/'))and path.endswith('.c')and parts[1]=='blob'and int(parts[3])>=65536:eligible.append(path)
  paths=sorted(eligible)[:128]
  if len(paths)!=128:raise ValueError('fewer than128 qualifying source files')
  packed(out/'source-files.json.gz',[dict(path=path,bytes=65536)for path in paths]);git('init',['git','init','--bare','--initial-branch=main','-q',repo]);rng=random.Random(0x574b53495a45);fixtures=[]
  for case in plan['cases']:
   objects=[]
   for i,path in enumerate(paths):
    payload=subprocess.check_output(['git','-C',str(ROOT/'kernel'),'show',revision+':'+path])[:65536]if case=='source'else rng.randbytes(65536);objects.append(git(case+'-object-'+str(i),['git','--git-dir='+str(repo),'hash-object','-w','--stdin'],payload).strip())
   for count in plan['objects']:
    label=case+'-'+str(count);folder=w/label;folder.mkdir();args=['git','--git-dir='+str(repo),'pack-objects','--stdout','--window=0','--depth=0','--threads=1'];result=subprocess.run(args,input=b'\n'.join(objects[:count])+b'\n',capture_output=True,env=env,cwd='/var/tmp');(out/(label+'-pack.log.gz')).write_bytes(gzip.compress(result.stderr));result.check_returncode();(folder/'input.pack').write_bytes(result.stdout)
    expected=git(label+'-index',['git','index-pack','-o',folder/'expected.idx',folder/'input.pack']).strip();(folder/'expected.hash').write_bytes(expected);fixtures.append(dict(fixture=label,case=case,objects=count,source_bytes=count*65536,pack_bytes=len(result.stdout),index_bytes=(folder/'expected.idx').stat().st_size,expected_hash=expected.decode()))
  shutil.rmtree(repo);packed(out/'fixtures.json.gz',fixtures)
  includes=['-I',w,'-I',w/'archive/experiments/rt-component-runtime/sha-init','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include','-I',ROOT/'kernel/tools/include/uapi'];lib=IMAGE/'tools/bpf/resolve_btfids/libbpf/libbpf.a'
  command(out,['clang++-18','-O2','-Wall','-Wextra','-Werror','-static',*includes,HERE/'control.cpp',lib,'-lelf','-lz','-lzstd','-o',w/'control'],'controller');packed(out/'input-readback.json.gz',dict(all_byte_equal=all((w/n).read_bytes()==v for n,v in restored.items()),reused_objects=len(restored)))
  path=ROOT/'archive/experiments/proto/archive/native-abi/percpu-gs-origin/run.py';spec=importlib.util.spec_from_file_location('size_crc_transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport);(out/'transport.py.gz').write_bytes(gzip.compress(path.read_bytes()));files={n:w/n for n in names|{'control'}};files['git']=Path('/usr/bin/git');files['ld.so']=Path('/lib64/ld-linux-x86-64.so.2').resolve()
  for item in fixtures:
   for name in ['input.pack','expected.idx','expected.hash']:files[item['fixture']+'-'+name]=w/item['fixture']/name
  for name in ['libpcre2-8.so.0','libz.so.1','libc.so.6','libstdc++.so.6','libgcc_s.so.1','libm.so.6','libbpf.so.1','libelf.so.1','libzstd.so.1']:files[name]=Path('/lib/x86_64-linux-gnu',name).resolve()
  for copy in [1,2]:
   label='copy-'+str(copy);state.update(phase=label,KVM_boots=state['KVM_boots']+1);packed(out/'state.json.gz',state);transport.guest(out,w,IMAGE/'arch/x86/boot/bzImage',files,f'/control {copy} > /output/stdout 2> /output/stderr\necho $? > /output/control.rc',label,timeout=1800)
   if gzip.decompress((out/label/'control.rc.gz').read_bytes()).strip()!=b'0':raise RuntimeError(label+' stopped at actual failure')
   print(label+' complete',flush=True)
  state.update(complete=True,phase='complete')
 except Exception as error:state.update(error=str(error),phase='stopped');(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()));print(str(error),flush=True)
 finally:
  packed(out/'state.json.gz',state);packed(out/'clock.json.gz',dict(seconds=time.monotonic()-started))
  if repo.exists():shutil.rmtree(repo)
  with tarfile.open(out/'work.tar.gz','w:gz')as archive:
   for entry in w.iterdir():
    if not entry.name.endswith('-guest'):archive.add(entry,arcname='work/'+entry.name)
  argv=[sys.executable,HERE/'report.py',out]
  if a.report_dir:argv+=['--report-dir',a.report_dir.resolve()]
  subprocess.run(list(map(str,argv)),cwd=ROOT,check=True)
 if not state['complete']:raise SystemExit(1)
if __name__=='__main__':main()
