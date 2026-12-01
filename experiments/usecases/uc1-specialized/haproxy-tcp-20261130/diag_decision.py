"""Diagnostic guest job for the decision/owner use-after-free: the HAProxy candidate arm with kprobe tracing of
decision and owner lifetimes, driven by repeated publication and concurrent accept bursts in one boot.
Not a measurement cohort. Reuses the nginx harness prepare() and the shared guest executor."""
import argparse,json,sys,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT))
from tools.eval.workloads import nginx as N
from tools.eval.workloads.realtime import execute
HERE=Path(__file__).resolve().parent

class Args(argparse.Namespace):
    """Harness options this diagnostic does not use read as off."""
    def __getattr__(self,name):
        if name.startswith('_'):raise AttributeError(name)
        return False

# Never probe a function the component replaces: a kprobe at its entry runs the original body.
PROBES=[
 'p:dg_get ebpfos_rule_decision_get d=%di refs=+0(%di):s32 ra=+0($stack):x64',
 'p:dg_put ebpfos_rule_decision_put d=%di refs=+0(%di):s32 ra=+0($stack):x64',
 'r:dg_res ebpfos_rule_resolve d=$retval',
 'r:dg_rsvr ebpfos_operations_reserve o=$retval',
 'p:dg_resolve ebpfos_operations_resolve o=%di dec=+8(%di):x64 glob=+0(%di):x64 rs=+44(%di):u8',
 'p:dg_ownput ebpfos_operations_owner_put o=%di',
 'p:dg_ownrcu operations_owner_rcu r=%di',
 'p:dg_reldec release_decision d=%di',
 'p:dg_tres task_rule_resolve nr=%si',
 'p:dg_tput task_rule_put b=%di dec=+0(%di):x64',
 'p:dg_resume ebpfos_task_rule_resume',
 'p:dg_changed ebpfos_task_rules_changed',
 'p:dg_warn refcount_warn_saturate t=%si',
]

TRACE_SETUP='''
TR=/sys/kernel/tracing
$bb mkdir -p $TR
$bb mount -t tracefs nodev $TR || $bb mount -t debugfs nodev /sys/kernel/debug
[ -d $TR/events ] || TR=/sys/kernel/debug/tracing
echo %(buffer)d > $TR/buffer_size_kb
%(probes)s
for e in $TR/events/kprobes/dg_*/enable; do echo 1 > $e; done
echo traceoff > $TR/events/kprobes/dg_warn/trigger
echo 1 > /proc/sys/kernel/ftrace_dump_on_oops
echo "TRACE_PROBES $($bb ls $TR/events/kprobes | $bb wc -l)" > /dev/console
( while [ "$($bb cat $TR/tracing_on)" = 1 ]; do $bb sleep 0.05; done
  echo DIAG_TRACE_BEGIN > /dev/console; $bb cat $TR/trace > /dev/console; echo DIAG_TRACE_END > /dev/console ) &
'''

def build(a,out):
    files,script=N.prepare(a,'candidate',out)
    files['diag_guest.py']=HERE/'diag_guest.py'
    lines=script.split('\n')
    index=next(i for i,line in enumerate(lines) if '/usr/local/bin/image-link' in line)
    head=lines[index].split(' -- ',1)[0]
    probes='\n'.join("echo '%s' >> $TR/kprobe_events"%p for p in PROBES)
    setup=TRACE_SETUP%dict(buffer=a.buffer_kb,probes=probes)
    loop=('diag_rc=0; diag_n=0\n'
          'while [ $diag_n -lt %d ]; do\n'
          ' echo DIAG_ITER_BOOT $diag_n > /dev/console\n'
          ' %s -- /usr/bin/python3.12 /diag_guest.py $diag_n %d >> /output/controller.stdout 2>> /output/controller.stderr || diag_rc=$?\n'
          ' diag_n=$((diag_n+1))\n'
          'done\n'
          'echo DIAG_ALL_DONE > /dev/console\n'
          '(exit $diag_rc)')%(a.iterations,head.replace('/output/publication.json','/output/publication-$diag_n.json'),a.bursts)
    lines[index]=setup+loop
    return files,'\n'.join(lines)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tree',type=Path,required=True);p.add_argument('--package',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--iterations',type=int,default=6);p.add_argument('--bursts',type=int,default=8);p.add_argument('--buffer-kb',type=int,default=1024)
    p.add_argument('--guest-mib',type=int,default=2048);p.add_argument('--prepare-only',action='store_true')
    a=p.parse_args(namespace=Args())
    a.server='haproxy';a.sweep=False;a.connections=32;a.peer=True;a.request_classes=False;a.memcached_mix=None;a.preflight=False;a.cohort=False
    a.out.mkdir(parents=True,exist_ok=True)
    files,script=build(a,a.out)
    import subprocess
    subprocess.run(['bash','-n'],input=script,text=True,check=True)
    (a.out/'diag-launch.sh').write_text(script)
    if a.prepare_only:
        print(json.dumps(dict(status='prepared',out=str(a.out))));return
    try:
        execute(a.tree,a.out,'native',dict(host_cpus=[0,1,2,3],threads=4,guest_memory_mib=a.guest_mib),30,files,script,timeout_seconds=900)
    except Exception:
        (a.out/'execution-error.txt').write_text(traceback.format_exc());print('guest run incomplete',flush=True)
        raise SystemExit(2)

if __name__=='__main__':main()
