"""E4 real fio strided-read policy through the existing E7 scoped publisher."""
import argparse, csv, gzip, io, json, os, re, shutil, subprocess, sys, time
from statistics import median
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT))
HERE=Path(__file__).resolve().parent
CONFIG=json.loads((HERE/'config.json').read_text())
TREE=DATA=SCRATCH=RAW=None

def command(label,argv,**kw):
    RAW.mkdir(parents=True,exist_ok=True)
    argv=list(map(str,argv))
    with (RAW/(label+'.log')).open('w') as log:
        log.write(json.dumps(argv)+'\n'); log.flush()
        result=subprocess.run(argv,stdout=log,stderr=subprocess.STDOUT,**kw)
    result.check_returncode()

def assets():
    command('assets',['make','-f',ROOT/'runtime/measure/Makefile','T='+str(TREE),'e4-assets'])

def package():
    from runtime.link.source_proposal import prepare as compile_proposal
    from tools.aot.outputs import write_if_changed
    from runtime.link.image import prepare
    output=TREE/'inputs/usecases/e4';output.mkdir(parents=True,exist_ok=True)
    # Compile the policy as its own C definition with the original header
    # declarations. Renaming a whole TU also renames tracepoint macro tokens.
    wrapper=chr(10).join(['#include <linux/pagemap.h>',
        '#include "internal.h"', '#include "'+str(HERE/'policy.c')+'"', ''])
    source=output/'source.c';write_if_changed(source,wrapper)
    entries=compile_proposal(TREE,Path('mm/.readahead.o.cmd'),['page_cache_sync_ra'],output,source=source)
    prepare(entries,output/'package')
    result=dict(compilation=json.loads((output/'compiled/compilation.json').read_text()),
        targets=[entry['target'] for entry in entries],
        native_sync=json.loads((TREE/'sync.json').read_text()),
        native_readahead_recipe=(TREE/'build/mm/.readahead.o.cmd').read_text(),
        native_compiler_flags=(TREE/'inputs/native-kcflags.txt').read_text(),
        configuration=[line for line in (TREE/'kernel.config').read_text().splitlines()
                       if 'CONFIG_CC_OPTIMIZE' in line or 'CONFIG_LTO' in line],
        scope='Readahead package; actual tier and publication come from each measured guest.')
    (RAW/'preparation.json').write_text(json.dumps(result,indent=2)+chr(10))
    print('E4_PACKAGE',[(row['function'],row['stage']) for row in result['compilation']],flush=True)

def stock():
    from tools.aot.build import stock as build_stock
    revision=json.loads((HERE.parent/'stock-build.json').read_text())['stock_commit']
    image=build_stock(ROOT/'kernel', TREE.parent/'stock-isolation',
        TREE/'kernel.config', revision, RAW, seed=TREE/'build', pahole=TREE/'pahole')
    print('Stock image ready:', image, flush=True)

def build_conditions():
    # These are the actual retained Kbuild and BPF recipes, not a claimed
    # common optimization level for two different compilation pipelines.
    paths = {
        'ordinary_config': TREE/'build/.config',
        'ordinary_readahead_command': TREE/'build/mm/.readahead.o.cmd',
        'ordinary_kcflags': TREE/'inputs/native-kcflags.txt',
        'aot_link_command': TREE/'build/.vmlinux.o.cmd',
        'bpf_optimization': TREE/'units/optimize.recipe.json',
        'bpf_codegen': TREE/'units/codegen.recipe.json',
    }
    records = {}
    for name, path in paths.items():
        records[name] = dict(path=str(path), mtime_ns=path.stat().st_mtime_ns,
                             contents=path.read_text())
    for name in ('aot.bzImage', 'native.bzImage'):
        path = TREE/'inputs'/name
        records[name] = dict(path=str(path), mtime_ns=path.stat().st_mtime_ns,
                             bytes=path.stat().st_size)
    (RAW/'build-conditions.json').write_text(json.dumps(records,indent=2)+chr(10))

def prepare_current():
    assets();package();build_conditions()

def measure(witness=False):
    from tools.kvm_guest import guest
    assets();build_conditions()
    files={'controller':DATA/'controller','fio':DATA/'fio',
           'image-link':TREE/'toolchain/llvm-bpf/bin/image-link'}
    for line in subprocess.check_output(['ldd',str(DATA/'fio')],text=True).splitlines():
        match=re.search(r'(/\S+)',line)
        if match:files[match[1].lstrip('/')]=Path(match[1])
    for path in (TREE/'inputs/usecases/e4/package').glob('*'):
        if path.is_file():files['candidate/'+path.name]=path.resolve()
    disk=Path(os.environ['TMPDIR'])/'e4-data.raw'
    shutil.copyfile(DATA/'disk.raw', disk)
    command('measurement-storage',['findmnt','-T',disk])
    witness_run=str(time.time_ns())
    for cycle in ([99] if witness else range(CONFIG['repetitions'])):
        for name in (('stock','aot') if witness else (('stock','aot') if cycle%2==0 else ('aot','stock'))):
            out=RAW/((f'witness-{witness_run}-{name}') if witness else f'boot-{cycle:02d}-{name}');out.mkdir(exist_ok=True)
            launch='''exec 2>/output/controller.stderr
set -e
/bin/busybox ln -s busybox /bin/sh
/bin/busybox mkdir -p /data-a /data-b /sys/fs/cgroup
/bin/busybox mount -t cgroup2 none /sys/fs/cgroup
/bin/busybox mkdir /sys/fs/cgroup/a /sys/fs/cgroup/b
/bin/busybox mount -t ext4 -o ro /dev/vda /data-a
/bin/busybox mount -t ext4 -o ro /dev/vdb /data-b
/bin/busybox cat /sys/block/vda/queue/read_ahead_kb > /output/read-ahead-kb
set +e
/controller '''+('support' if name=='aot' else 'native')+''' 1 '''+str(cycle)+''' > /output/controller.stdout
echo $? > /output/controller.rc
/bin/busybox dmesg > /output/dmesg
'''
            if witness and name=='aot':
                tracing='''set +e
/bin/busybox mount -t tracefs tracefs /trace
echo __x64_sys_pread64 > /trace/set_ftrace_filter
echo function > /trace/current_tracer
echo $? > /output/function-tracing.rc
echo 1 > /trace/events/readahead/page_cache_ra_unbounded/enable
echo $? > /output/readahead-tracing.rc
'''
                launch=launch.replace('set +e\n/controller',tracing+'set +e\n/controller')
                launch=launch.replace('/bin/busybox dmesg','echo 0 > /trace/tracing_on\n/bin/busybox cat /trace/trace > /output/readahead.trace\n/bin/busybox dmesg')
            args=[]
            for _ in range(2):args+=['-drive','if=virtio,format=raw,readonly=on,cache=none,file='+str(disk)]
            command('memory-before-'+out.name,['free','-g'])
            subprocess.run(['bash','-n'],input=launch,text=True,check=True)
            image=TREE/'inputs/aot.bzImage' if name=='aot' else TREE.parent/'stock-isolation/inputs/stock.bzImage'
            guest(SCRATCH/out.name,out,image,files,launch,'guest',
                  memory_mib=2048,extra_qemu_args=tuple(args),kernel_args='pti=off',retire_staging=True)
            rc=int(gzip.decompress((out/'guest/controller.rc.gz').read_bytes()))
            subprocess.CompletedProcess(['controller',name],rc).check_returncode()
            print(out.name+' complete',flush=True)

def summarize():
    rows=[]
    for folder in sorted(RAW.glob('boot-*')):
        _,cycle,kernel=folder.name.split('-')
        output=folder/'guest'
        for record in csv.DictReader(io.StringIO(gzip.decompress((output/'device.csv.gz').read_bytes()).decode())):
            fio=json.loads(gzip.decompress((output/f"fio-{record['rep']}-{record['mode']}-{record['tenant']}.json.gz").read_bytes()))['jobs'][0]
            rows.append(dict(cycle=cycle,kernel=kernel,**record,
                fio_read_runtime_ms=fio['read']['runtime'],
                fio_read_bytes=fio['read']['io_bytes'],fio_error=fio['error']))
    with (RAW/'measurements.csv').open('w') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]))
        writer.writeheader();writer.writerows(rows)
    print((RAW/'measurements.csv').read_text(),flush=True)
    summary=[]
    for kernel,mode,tenant in sorted({(r['kernel'],r['mode'],r['tenant']) for r in rows}):
        group=[r for r in rows if (r['kernel'],r['mode'],r['tenant'])==(kernel,mode,tenant)]
        times=[int(r['elapsed_ns'])/1e9 for r in group]
        summary.append(dict(kernel=kernel,mode=mode,tenant=tenant,n=len(group),
            elapsed_median_s=median(times),elapsed_min_s=min(times),elapsed_max_s=max(times),
            fio_runtime_median_s=median(float(r['fio_read_runtime_ms'])/1000 for r in group),
            read_ios_median=median(int(r['read_ios']) for r in group),
            read_sectors_median=median(int(r['read_sectors']) for r in group),
            fio_error_sum=sum(int(r['fio_error']) for r in group),
            child_status_sum=sum(int(r['exit_status']) for r in group)))
    for name,data in [('summary.csv',summary)]:
        with (RAW/name).open('w') as stream:
            writer=csv.DictWriter(stream,fieldnames=list(data[0]))
            writer.writeheader();writer.writerows(data)
        print((RAW/name).read_text(),flush=True)
    paired=[]
    indexed={(r['cycle'],r['kernel'],r['mode'],r['tenant']):r for r in rows}
    for kernel,mode in [('stock','default'),('stock','ra0'),('aot','default'),('aot','ra0')]:
        for tenant in ('a','b'):
            for metric in ('elapsed_ns','fio_read_runtime_ms','read_ios','read_sectors'):
                ratios=[float(indexed[(cycle,'aot','scoped',tenant)][metric])/float(indexed[(cycle,kernel,mode,tenant)][metric]) for cycle in sorted({r['cycle'] for r in rows})]
                paired.append(dict(comparison='scoped/'+kernel+'-'+mode,tenant=tenant,metric=metric,n=len(ratios),median_ratio=median(ratios),min_ratio=min(ratios),max_ratio=max(ratios),faster_pairs=sum(value<1 for value in ratios)))
    with (RAW/'paired.csv').open('w') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(paired[0]))
        writer.writeheader();writer.writerows(paired)
    print((RAW/'paired.csv').read_text(),flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree',type=Path,required=True)
    parser.add_argument('--run',default='current')
    parser.add_argument('phase',choices=['assets','package','prepare','stock','witness','measure','summarize'])
    args=parser.parse_args();TREE=args.tree.resolve()
    DATA=TREE/'inputs/workloads/e4';DATA.mkdir(parents=True,exist_ok=True)
    SCRATCH=TREE/'raw/e4/staging';SCRATCH.mkdir(parents=True,exist_ok=True)
    RAW=TREE/'raw/e4'/args.run;RAW.mkdir(parents=True,exist_ok=True)
    {'assets':assets,'package':package,'prepare':prepare_current,'stock':stock,'witness':lambda:measure(True),'measure':measure,'summarize':summarize}[args.phase]()
