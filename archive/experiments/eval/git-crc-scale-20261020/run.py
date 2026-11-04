#!/usr/bin/env python3
"""Measure whole Git jobs at three pack sizes with the already qualified CRC objects."""
import argparse,datetime,gzip,importlib.util,json,os,random,sys,tarfile,time,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import command,retained_work_members
IMAGE=Path('/workspaces/canonical/wk-live-20261017/runtime358/image/arch/x86/boot/bzImage')
def packed(path,value):path.write_bytes(gzip.compress(json.dumps(value,indent=2).encode()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-git-crc-agent-20261020-07');a=p.parse_args();out=a.out.resolve();out.mkdir();w=out/'work';w.mkdir();started=time.monotonic()
 plan=dict(source_run=str(a.source_run.resolve()),sizes=[2048,16384,65536],objects=32,blocks=12,copies=2,future_jobs=0,orders='all six compiled permutations twice per size/copy; copy two reverses treatment order and pack-size order; native controls alternate and reverse',scope='whole unmodified Git index-pack jobs; public zlib API preload adapter; same admitted CRC/manager/controller binaries as prior trial; no new compiler performance or agent benefit claim',clock='guest HPET, CPU0, 4 vCPU 1 GiB KVM; shared host unisolated',UTC=datetime.datetime.now(datetime.timezone.utc).isoformat())
 packed(out/'plan.json.gz',plan);packed(out/'host-load.json.gz',dict(cpus=os.cpu_count(),loadavg=os.getloadavg(),isolated=False))
 for name in ['run.py','report.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 for name in ['context.json.gz','plan.json.gz']:(out/('source-'+name)).write_bytes((a.source_run/name).read_bytes())
 state=dict(complete=False,KVM_boots=0,phase='preparing');packed(out/'state.json.gz',state)
 try:
  names={'control','base.o','unchanged.o','proposal.o','manager.o','required.bin','candidate.bin','wkcrc.so'}
  for name,data in retained_work_members(a.source_run,names).items():(w/name).write_bytes(data);(w/name).chmod(0o755)
  fixtures={}
  for size in plan['sizes']:
   folder=w/str(size);folder.mkdir();repo=folder/'fixture.git';command(out,['git','init','--bare','--initial-branch=main','-q',repo],f'fixture-{size}-init');rng=random.Random(0x574b435243);objects=[]
   for index in range(32):objects.append(command(out,['git','--git-dir='+str(repo),'hash-object','-w','--stdin'],f'fixture-{size}-object-{index}',input=rng.randbytes(size)).strip().decode())
   payload=command(out,['git','--git-dir='+str(repo),'pack-objects','--stdout'],f'fixture-{size}-pack',input=('\n'.join(objects)+'\n').encode());(folder/'input.pack').write_bytes(payload)
   expected=command(out,['git','index-pack','-o',folder/'expected.idx',folder/'input.pack'],f'fixture-{size}-index',cwd='/var/tmp').strip();(folder/'expected.hash').write_bytes(expected)
   fixtures[size]=folder
   packed(out/f'fixture-{size}.json.gz',dict(objects=32,bytes_per_object=size,pack_bytes=len(payload),index_bytes=(folder/'expected.idx').stat().st_size,expected_hash=expected.decode()))
  path=ROOT/'archive/experiments/proto/archive/native-abi/percpu-gs-origin/run.py';spec=importlib.util.spec_from_file_location('git_crc_scale_transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport);(out/'transport.py.gz').write_bytes(gzip.compress(path.read_bytes()))
  for repeat in [1,2]:
   for size in plan['sizes'][::1 if repeat==1 else -1]:
    files={n:w/n for n in names};files.update({n:fixtures[size]/n for n in ['input.pack','expected.idx','expected.hash']});files.update({'git':Path('/usr/bin/git'),'ld.so':Path('/lib64/ld-linux-x86-64.so.2').resolve()})
    for n in ['libpcre2-8.so.0','libz.so.1','libc.so.6','libstdc++.so.6','libgcc_s.so.1','libm.so.6','libbpf.so.1','libelf.so.1','libzstd.so.1']:files[n]=Path('/lib/x86_64-linux-gnu/'+n).resolve()
    for mode in ['native','compiled']:
     label=f'{size}-{mode}-{repeat}';state.update(phase=label,KVM_boots=state['KVM_boots']+1);packed(out/'state.json.gz',state)
     transport.guest(out,w,IMAGE,files,f'/control {mode} {repeat} 0 0 12 > /output/stdout 2> /output/stderr\necho $? > /output/control.rc',label,timeout=3600)
     rc=gzip.decompress((out/label/'control.rc.gz').read_bytes()).strip()
     if rc!=b'0':raise RuntimeError(label+' failed with '+rc.decode()+'; raw output retained')
     print(label+' complete',flush=True)
  state.update(complete=True,phase='complete')
 except Exception as error:
  state.update(error=str(error),phase='stopped at actual failure');(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()));print(str(error),flush=True)
 finally:
  packed(out/'state.json.gz',state);packed(out/'clock.json.gz',dict(seconds=time.monotonic()-started))
  with tarfile.open(out/'work.tar.gz','w:gz')as archive:
   for entry in w.iterdir():
    if not entry.name.endswith('-guest'):archive.add(entry,arcname='work/'+entry.name)
  spec=importlib.util.spec_from_file_location('git_crc_scale_report',HERE/'report.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader);reader.report(out)
 if not state['complete']:raise SystemExit(1)
if __name__=='__main__':main()
