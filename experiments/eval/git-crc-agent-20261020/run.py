#!/usr/bin/env python3
"""One command: compile, qualify, price and retain/restore a hook-free CRC component."""
import argparse,csv,datetime,gzip,importlib.util,json,os,sys,tarfile,time,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(HERE));import prepare
def packed(path,value):path.write_bytes(gzip.compress(json.dumps(value,indent=2).encode()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--compiler',type=Path,default=ROOT/'.build/wk-whole-kernel/20261020T153528Z');p.add_argument('--authoring-start',help='UTC ISO timestamp charged as current authoring prefix');p.add_argument('--source-run',type=Path);p.add_argument('--object-bytes',type=int,default=2048);p.add_argument('--report-dir',type=Path);p.add_argument('--prior-run',type=Path,action='append',default=[]);a=p.parse_args();out=a.out.resolve();out.mkdir();started=time.time_ns();authoring=int(datetime.datetime.fromisoformat(a.authoring_start).timestamp()*1e9)if a.authoring_start else started
 plan=dict(objects=32,bytes_per_object=2048,blocks=32,copies=2,future_jobs=4096,qualification_blocks=2,qualification_future=0,minimum_gain_percent=5,minimum_wins=24,criterion='gain and paired wins against BOTH original and unchanged compiled replacement, plus fixed 4096-job credit >= charged current prefix; separate native source/zlib are descriptive controls',orders='all six compiled treatment permutations, reversed copy two; native source/zlib alternate and reverse by copy, including every future job',authoring_start_ns=authoring,scope='unmodified Git index-pack; public userspace zlib API adapter; original Linux byte-table CRC and complete four-byte slicing source proposal as hook-free BPF components; no native kernel call substitution',call_binding='crc32_le retains its global BTF prototype and independent verifier entry; outlined private helpers remain static in their caller context',proposal='four-byte slicing, four 256-entry tables (4096 readonly bytes versus original 1024); earlier nibble source was host-tested but never priced because baseline packaging stopped first',cost_scope='current authoring wall, host compilation, failed/current pilots and own preceding native evaluation plus compiled calibration; prior completed future job walls subtracted; earlier idea/tool history, post-decision reporting and money/token fees excluded; accounted net is an upper bound')
 plan['bytes_per_object']=a.object_bytes
 packed(out/'plan.json.gz',plan);packed(out/'host-load.json.gz',dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),cpus=os.cpu_count(),loadavg=os.getloadavg(),isolated=False))
 plan['source_form']='unit-stride four-byte chunk counter and three explicit tail bytes; preceding length-decrement/tail-loop proposal refused at 8193 jumps before pricing';packed(out/'plan.json.gz',plan)
 packed(out/'prior-attempts.json.gz',[dict(raw=str(p.resolve()),**json.loads(gzip.decompress((p/'state.json.gz').read_bytes())))for p in a.prior_run])
 for name in ['api.h','component.cpp','caller.cpp','candidate.cpp','provider.cpp','control.cpp','test_native.cpp','test_linkage.py','prepare.py','run.py','report.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 status=dict(phase='preparing',complete=False,KVM_boots=0);packed(out/'state.json.gz',status)
 try:
  w=prepare.prepare(out,a.compiler,a.source_run,a.object_bytes)
  path=ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py';spec=importlib.util.spec_from_file_location('git_crc_transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
  (out/'transport.py.gz').write_bytes(gzip.compress(path.read_bytes()))
  files={n:w/n for n in ['control','base.o','unchanged.o','proposal.o','manager.o','required.bin','candidate.bin','wkcrc.so','input.pack','expected.idx','expected.hash']}
  files.update({'git':Path('/usr/bin/git'),'ld.so':Path('/lib64/ld-linux-x86-64.so.2').resolve()})
  for n in ['libpcre2-8.so.0','libz.so.1','libc.so.6','libstdc++.so.6','libgcc_s.so.1','libm.so.6','libbpf.so.1','libelf.so.1','libzstd.so.1']:files[n]=Path('/lib/x86_64-linux-gnu/'+n).resolve()
  productive=0
  for label,mode,repeat,blocks,future in [('pilot-native','native',1,2,0),('pilot-compiled','compiled',1,2,0),('native-1','native',1,32,4096),('compiled-1','compiled',1,32,4096),('native-2','native',2,32,4096),('compiled-2','compiled',2,32,4096)]:
   fee=max(0,time.time_ns()-authoring-productive);status.update(phase=label,KVM_boots=status['KVM_boots']+1);packed(out/'state.json.gz',status)
   transport.guest(out,w,prepare.IMAGE/'arch/x86/boot/bzImage',files,f'/control {mode} {repeat} {fee} {future} {blocks} > /output/stdout 2> /output/stderr\necho $? > /output/control.rc',label,timeout=3600)
   rc=gzip.decompress((out/label/'control.rc.gz').read_bytes()).strip()
   if rc!=b'0':raise RuntimeError(label+' failed with '+rc.decode()+'; raw failure retained')
   if label.startswith('compiled-'):
    with gzip.open(out/label/'jobs.csv.gz','rt')as stream:productive+=sum(int(r['job_ns'])for r in csv.DictReader(stream)if int(r['block'])>=20000)
   print(label+' complete',flush=True)
  status.update(phase='complete',complete=True)
 except Exception as error:
  status.update(phase='stopped at real preparation or KVM failure',error=str(error));(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()));print(str(error),flush=True)
 finally:
  packed(out/'state.json.gz',status);packed(out/'clock.json.gz',dict(seconds=(time.time_ns()-started)/1e9,complete=status['complete']))
  w=out/'work'
  if w.exists():
   with tarfile.open(out/'work.tar.gz','w:gz')as archive:
    for entry in w.iterdir():
     if not entry.name.endswith('-guest'):archive.add(entry,arcname='work/'+entry.name)
  spec=importlib.util.spec_from_file_location('git_crc_report',HERE/'report.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader);reader.report(out,a.report_dir)
 if not status['complete']:raise SystemExit(1)
if __name__=='__main__':main()
