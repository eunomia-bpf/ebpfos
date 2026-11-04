#!/usr/bin/env python3
"""Validate a frozen CRC proposal on source excerpts and equal-byte uniform data."""
import argparse,csv,datetime,gzip,importlib.util,json,os,random,subprocess,sys,tarfile,time,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import command,retained_work_members
IMAGE=Path('/workspaces/canonical/wk-live-20261017/runtime358/image/arch/x86/boot/bzImage')
def packed(path,value):path.write_bytes(gzip.compress(json.dumps(value,indent=2).encode()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-git-crc-latest-agent-20261020-01');a=p.parse_args();out=a.out.resolve();out.mkdir();w=out/'work';w.mkdir();source=a.source_run.resolve();started=time.monotonic();original=json.loads(gzip.decompress((source/'plan.json.gz').read_bytes()));revision=subprocess.check_output(['git','-C',str(ROOT/'kernel'),'rev-parse','2d3e88d9f^{commit}'],text=True).strip()
 plan=dict(selected_before_run_ns=time.time_ns(),source_run=str(source),source_revision=revision,selection='first32 lexically sorted .c blobs of at least65536 bytes under fs/,kernel/,mm/; take first65536 bytes each',cases=['source','uniform'],objects=32,bytes_per_object=65536,pack_options=['--window=0','--depth=0','--threads=1'],blocks=32,copies=2,future_jobs=4096,qualification_blocks=2,minimum_gain_percent=5,minimum_wins=24,authoring_start_ns=original['authoring_start_ns'],scope='held-out data distribution, fixed already qualified four-byte CRC proposal and unchanged component/controller binaries; unmodified Git index-pack through public userspace zlib adapter; no compiler or verifier change',orders='source/uniform in copy1,uniform/source in copy2; native then compiled; existing six treatment permutations reversed in copy2',cost_scope='same original authoring prefix and 4096-job two-control rule; prior completed compiled future-job walls in this run subtracted; current boot/setup,pre-prefix history,post-decision reporting and billing excluded; accounted net remains incomplete')
 packed(out/'plan.json.gz',plan);packed(out/'host-load.json.gz',dict(cpus=os.cpu_count(),loadavg=os.getloadavg(),isolated=False))
 for name in ['run.py','report.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 for name in ['context.json.gz','plan.json.gz']:(out/('source-'+name)).write_bytes((source/name).read_bytes())
 status=dict(complete=False,KVM_boots=0,phase='preparing');packed(out/'state.json.gz',status)
 try:
  names={'control','base.o','unchanged.o','proposal.o','manager.o','required.bin','candidate.bin','wkcrc.so'}
  for name,data in retained_work_members(source,names).items():(w/name).write_bytes(data);(w/name).chmod(0o755)
  listing=subprocess.check_output(['git','-C',str(ROOT/'kernel'),'ls-tree','-r','-l',revision],text=True);selected=[]
  for line in listing.splitlines():
   meta,path=line.split('\t',1);parts=meta.split()
   if path.startswith(('fs/','kernel/','mm/'))and path.endswith('.c')and parts[1]=='blob'and int(parts[3])>=65536:selected.append(path)
  selected=sorted(selected)[:32]
  if len(selected)!=32:raise ValueError('source fixture has fewer than32 excerpts')
  packed(out/'source-files.json.gz',[dict(path=path,bytes=65536)for path in selected]);env=dict(os.environ,GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='/dev/null');rng=random.Random(0x574b435243);fixtures={}
  for case in plan['cases']:
   folder=w/case;folder.mkdir();repo=folder/'fixture.git';command(out,['git','init','--bare','--initial-branch=main','-q',repo],case+'-fixture-init',env=env);objects=[]
   for i,path in enumerate(selected):
    payload=subprocess.check_output(['git','-C',str(ROOT/'kernel'),'show',revision+':'+path])[:65536]if case=='source'else rng.randbytes(65536)
    objects.append(command(out,['git','--git-dir='+str(repo),'hash-object','-w','--stdin'],case+'-object-'+str(i),input=payload,env=env).strip().decode())
   payload=command(out,['git','--git-dir='+str(repo),'pack-objects','--stdout',*plan['pack_options']],case+'-pack',input=('\n'.join(objects)+'\n').encode(),env=env);(folder/'input.pack').write_bytes(payload)
   expected=command(out,['git','index-pack','-o',folder/'expected.idx',folder/'input.pack'],case+'-index',cwd='/var/tmp',env=env).strip();(folder/'expected.hash').write_bytes(expected)
   packed(out/('fixture-'+case+'.json.gz'),dict(requested_objects=32,distinct_objects=len(set(objects)),source_bytes=2097152,pack_bytes=len(payload),index_bytes=(folder/'expected.idx').stat().st_size,expected_hash=expected.decode()));fixtures[case]=folder
  path=ROOT/'archive/experiments/proto/archive/native-abi/percpu-gs-origin/run.py';spec=importlib.util.spec_from_file_location('source_pack_transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport);(out/'transport.py.gz').write_bytes(gzip.compress(path.read_bytes()))
  schedule=[(case,mode,1,2,0,'pilot-'+case+'-'+mode)for case in plan['cases']for mode in ['native','compiled']]
  schedule += [(case,mode,copy,32,4096,case+'-'+mode+'-'+str(copy))for copy in [1,2]for case in plan['cases'][::1 if copy==1 else -1]for mode in ['native','compiled']]
  productive=0
  for case,mode,copy,blocks,future,label in schedule:
   files={n:w/n for n in names};files.update({n:fixtures[case]/n for n in ['input.pack','expected.idx','expected.hash']});files.update({'git':Path('/usr/bin/git'),'ld.so':Path('/lib64/ld-linux-x86-64.so.2').resolve()})
   for n in ['libpcre2-8.so.0','libz.so.1','libc.so.6','libstdc++.so.6','libgcc_s.so.1','libm.so.6','libbpf.so.1','libelf.so.1','libzstd.so.1']:files[n]=Path('/lib/x86_64-linux-gnu/'+n).resolve()
   fee=max(0,time.time_ns()-plan['authoring_start_ns']-productive);status.update(phase=label,KVM_boots=status['KVM_boots']+1);packed(out/'state.json.gz',status)
   transport.guest(out,w,IMAGE,files,f'/control {mode} {copy} {fee} {future} {blocks} > /output/stdout 2> /output/stderr\necho $? > /output/control.rc',label,timeout=3600)
   rc=gzip.decompress((out/label/'control.rc.gz').read_bytes()).strip()
   if rc!=b'0':raise RuntimeError(label+' stopped with '+rc.decode())
   if mode=='compiled'and future:
    with gzip.open(out/label/'jobs.csv.gz','rt')as f:productive+=sum(int(r['job_ns'])for r in csv.DictReader(f)if int(r['block'])>=20000)
   print(label+' complete',flush=True)
  status.update(complete=True,phase='complete')
 except Exception as error:status.update(error=str(error),phase='stopped at actual failure');(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()));print(str(error),flush=True)
 finally:
  packed(out/'state.json.gz',status);packed(out/'clock.json.gz',dict(seconds=time.monotonic()-started))
  with tarfile.open(out/'work.tar.gz','w:gz')as archive:
   for entry in w.iterdir():
    if not entry.name.endswith('-guest'):archive.add(entry,arcname='work/'+entry.name)
  spec=importlib.util.spec_from_file_location('source_pack_report',HERE/'report.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader);reader.report(out)
 if not status['complete']:raise SystemExit(1)
if __name__=='__main__':main()
