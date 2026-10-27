"""Measure shared entry switching with Linux's stock function-graph tracer."""
from pathlib import Path
from datetime import datetime,timezone
import gzip,hashlib,json,subprocess,sys,time,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from runtime.link.pipeline import guest
from runtime.measure.measurement import table

def main():
 stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ');raw=ROOT/'results'/('wk-entry-switch-trace-'+stamp);work=ROOT/'.build/wk-whole-kernel'/raw.name
 raw.mkdir();work.mkdir();state=dict(raw=str(raw),build=str(work),out=str(HERE),phase='source-preserving measurement pending',started_UTC=datetime.now(timezone.utc).isoformat())
 (ROOT/'.build/wk-whole-kernel/entry-switch-trace-current.json').write_text(json.dumps(state))
 (raw/'state.json.gz').write_bytes(gzip.compress(json.dumps(state).encode(),mtime=0))
 (HERE/'analysis.md').write_text('# Cold entry-switch measurement\n\nRaw: `'+str(raw.relative_to(ROOT))+'/`. Stock function-graph tracing of the existing entry linker and per-CPU stopper callbacks is pending. Actual original/cap64 memory policy bodies are reused from the pushed application loop;no kernel,compiler,verifier orbudget change. No new admission,link,call price orpause result is yet claimed.\n')
 table(HERE,'progress',[dict(raw=str(raw.relative_to(ROOT)),boots=0,status='pending',new_links=0)])
 old=ROOT/'results/wk-agent-evolution-memory-20261018T212833Z/round2/consumed-inputs.zip'
 files={}
 with zipfile.ZipFile(old) as z:
  for name in z.namelist():
   if not name.startswith('build/'):continue
   short=name.removeprefix('build/')
   if short=='known-cost.ns':continue
   target=work/short;target.write_bytes(z.read(name));target.chmod(0o755);files[short]=target
 plan=json.loads((work/'plan.json').read_text());plan.update(clock='CLOCK_MONOTONIC',rounds=4,samples=4,warmups=1);plan.pop('evolution',None)
 (work/'plan.json').write_text(json.dumps(plan));(HERE/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
 # Keep the real application and all effects; only align its measurement clock.
 source=(ROOT/'experiments/eval/crypto-agent-loop/client.c').read_text();assert source.count('CLOCK_MONOTONIC_RAW')==1
 source=source.replace('CLOCK_MONOTONIC_RAW','CLOCK_MONOTONIC');(work/'client.c').write_text(source);(raw/'client.c.gz').write_bytes(gzip.compress(source.encode(),mtime=0))
 with zipfile.ZipFile(ROOT/'results/wk-agent-evolution-memory-20261018T212833Z/derived-inputs.zip') as z:
  for name in z.namelist():
   if name.startswith('sodium/usr/include/') and not name.endswith('/'):
    p=work/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(name))
 argv=['clang-18','-O2','-Wall','-Wextra','-I'+str(work/'sodium/usr/include'),str(work/'client.c'),str(work/'libsodium.so.23'),'-Wl,-rpath,/','-o',str(work/'crypto-client')]
 result=subprocess.run(argv,capture_output=True)
 (raw/'client-build.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=result.returncode)).encode()+b'\n'+result.stdout+result.stderr,mtime=0));result.check_returncode()
 with zipfile.ZipFile(raw/'consumed-inputs.zip','w',zipfile.ZIP_DEFLATED) as z:
  for name,p in files.items():z.write(p,'build/'+name)
  for p in [Path(__file__),ROOT/'runtime/link/pipeline.py',ROOT/'runtime/measure/measurement.py',*sorted((ROOT/'tools/kvm_guest').glob('*.py')), ROOT/'tools/kvm_guest/export.c']:z.write(p,'source/'+str(p.relative_to(ROOT)))
 table(HERE,'inputs',[dict(name=n,bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for n,p in files.items()])
 image=Path('/workspaces/canonical/wk-live-20261017/runtime358/image/arch/x86/boot/bzImage')
 # First traced pilot; only cold functions are instrumented. Retain refusals.
 run(state,files,plan,image,'traced',True,False)
 print(json.dumps(state),flush=True)

def run(state,files,plan,image,label,traced,counted,capture=False):
 raw,work=Path(state['raw']),Path(state['build']);out=raw/'kvm';out.mkdir(exist_ok=True)
 setup='''/bin/busybox --install -s /bin
mkdir -p /tmp /trace
'''
 if traced:
  setup+='''mount -t tracefs tracefs /trace || exit 110
cat /trace/trace_clock > /output/trace-clocks-before
cat /trace/available_filter_functions > /output/trace-functions
for fn in stop_machine multi_cpu_stop smp_text_poke_batch_finish; do
 grep -q -E "^$fn([[:space:]]|$)" /trace/available_filter_functions || exit 111
 echo "$fn" >> /trace/set_ftrace_filter || exit 112
done
echo stop_machine > /trace/set_graph_function || exit 113
echo multi_cpu_stop >> /trace/set_graph_function || exit 113
echo smp_text_poke_batch_finish >> /trace/set_graph_function || exit 113
echo 1024 > /trace/buffer_size_kb || exit 113
echo mono > /trace/trace_clock || exit 114
echo function_graph > /trace/current_tracer || exit 116
for option in funcgraph-duration funcgraph-abstime funcgraph-proc funcgraph-cpu funcgraph-tail sleep-time; do
 echo "$option" > /trace/trace_options || exit 115
done
cat /trace/set_ftrace_filter > /output/trace-filter
cat /trace/set_graph_function > /output/trace-roots
cat /trace/trace_options > /output/trace-options
cat /trace/trace_clock > /output/trace-clock
cat /trace/current_tracer > /output/trace-tracer
echo 1 > /trace/tracing_on
'''
 env='RT_LINK_COUNT_PLAN=/sample-plan.json RT_LINK_COUNT_OBJECT=/observer.o ' if counted else''
 mode='native' if label.startswith('native') else 'resident'
 launch=setup+env+'/function-measure /function-link /catalog-v0.json /manager.o /output '+mode+' /plan.json > /output/client.log 2>&1\nrc=$?\necho "$rc" > /output/controller.rc\n'
 if traced:launch+='''echo 0 > /trace/tracing_on
cat /trace/trace > /output/function-graph
for cpu in /trace/per_cpu/cpu*; do cat "$cpu/stats" > "/output/trace-stats-${cpu##*/}"; done
'''
 if capture:launch+='''cat /trace/events/ftrace/funcgraph_entry/format > /output/graph-entry-format
cat /trace/events/ftrace/funcgraph_exit/format > /output/graph-return-format
cat /trace/events/header_page > /output/trace-header-page
cat /proc/kallsyms > /output/trace-kallsyms
getconf PAGESIZE > /output/trace-page-size 2>/dev/null || echo 4096 > /output/trace-page-size
/capture /trace /output
echo $? > /output/trace-capture.rc
'''
 if traced:launch+='echo nop > /trace/current_tracer\n'
 launch+='echo "$rc" > /output/launch.rc\n'
 (raw/(label+'-launch.sh.gz')).write_bytes(gzip.compress(launch.encode(),mtime=0))
 begin=time.monotonic_ns()
 guest(work/'guests',out,image,files,launch,label,memory_mib=4096,timeout_seconds=600,retire_staging=True)
 (raw/(label+'-host.json.gz')).write_bytes(gzip.compress(json.dumps(dict(elapsed_ns=time.monotonic_ns()-begin,clock='CLOCK_MONOTONIC')).encode(),mtime=0))
 p=out/label/'controller.rc.gz';rc=int(gzip.decompress(p.read_bytes())) if p.exists() else int(gzip.decompress((out/label/'launch.rc.gz').read_bytes()))
 print(label,'controller',rc,flush=True)
 if rc:raise RuntimeError(label+' controller refused '+str(rc))

if __name__=='__main__':main()
