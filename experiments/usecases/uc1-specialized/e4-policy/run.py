"""E4 real fio strided-read policy through the existing E7 scoped publisher."""
import argparse, csv, gzip, io, json, os, re, shutil, subprocess, sys, tarfile, urllib.request
from statistics import median
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT))
HERE=Path(__file__).resolve().parent
CONFIG=json.loads((HERE/'config.json').read_text())
DATA=Path(CONFIG['data']); SCRATCH=Path(CONFIG['scratch'])
RAW=ROOT/'results/uc1-specialized/e4-policy'

def command(label,argv,**kw):
    RAW.mkdir(parents=True,exist_ok=True)
    argv=list(map(str,argv))
    with (RAW/(label+'.log')).open('w') as log:
        log.write(json.dumps(argv)+'\n'); log.flush()
        result=subprocess.run(argv,stdout=log,stderr=subprocess.STDOUT,**kw)
    result.check_returncode()

def setup(names=('stock','support')):
    from tools.kvm_guest import wait_for_guest_memory
    DATA.mkdir(parents=True,exist_ok=True);SCRATCH.mkdir(parents=True,exist_ok=True)
    stock=Path(CONFIG['stock_source']); support=Path(CONFIG['support_source'])
    for name in names:
        source=stock if name=='stock' else support
        command(name+'-memory-before-build',['free','-g'])
        wait_for_guest_memory('E4 '+name+' build',minimum=12)
        output=DATA/name;output.mkdir(exist_ok=True)
        work=SCRATCH/('build-'+name);work.mkdir(exist_ok=True)
        config=output/'requested.config'
        shutil.copyfile(CONFIG['stock_config'],config)
        command(name+'-configure',[source/'scripts/config','--file',config,
            '-e','PCI','-e','VIRTIO_MENU','-e','VIRTIO_PCI','-e','VIRTIO_BLK'])
        if name=='support':
            command('support-options',[source/'scripts/config','--file',config,
                '-e','EBPFOS','-e','EBPFOS_PTVIEW'])
            command('memory-before-support',['free','-g'])
            command('support-build',[sys.executable,'-u','-m','tools.aot.build',
                '--kernel-source',source,'--work',work,'--inputs',output,
                '--config',config,'--jobs','4','--pahole',CONFIG['pahole'],'--native-only'])
        else:
            make=['make','-C',source,'O='+str(work),'LLVM=-18','-j4',
                  'PAHOLE='+CONFIG['pahole']]
            shutil.copyfile(config,work/'.config')
            command('stock-olddefconfig',[*make,'olddefconfig'])
            command('memory-before-stock',['free','-g'])
            command('stock-build',[*make,'bzImage','vmlinux'])
            shutil.copyfile(work/'arch/x86/boot/bzImage',output/'native.bzImage')
            shutil.copyfile(work/'.config',output/'kernel.config')
        print(name+' kernel ready',flush=True)
    assets()

def assets():
    archive=SCRATCH/'fio.tar.gz'
    urllib.request.urlretrieve(CONFIG['fio_url'],archive)
    with tarfile.open(archive) as source:source.extractall(SCRATCH,filter='data')
    fio=SCRATCH/'fio-3.36'
    command('fio-configure',['./configure'],cwd=fio)
    command('fio-build',['make','-j4'],cwd=fio)
    shutil.copyfile(fio/'fio',DATA/'fio')
    fixture()

def fio_guest():
    """Select fio's existing poll helper for the TIMERFD=n target kernels."""
    source=SCRATCH/'fio-3.36'
    for name in ('config-host.h','config-host.mak'):
        path=source/name
        path.write_text(''.join(line for line in path.read_text().splitlines(True)
                                if 'CONFIG_HAVE_TIMERFD_CREATE' not in line))
        shutil.copyfile(path,RAW/('fio-guest-'+name))
    command('fio-guest-clean',['make','clean'],cwd=source)
    for name in ('config-host.h','config-host.mak'):
        shutil.copyfile(RAW/('fio-guest-'+name),source/name)
    command('fio-guest-build',['make','-j4'],cwd=source)
    shutil.copyfile(source/'fio',DATA/'fio')
    print('fio target build ready',flush=True)

def fixture():
    tree=SCRATCH/'tree';tree.mkdir(exist_ok=True)
    # mke2fs -d represents an all-zero payload as holes. Keep actual data blocks.
    with (tree/'payload').open('wb') as stream:
        block=b'\x5a'*(1024*1024)
        for _ in range(CONFIG['file_mib']):stream.write(block)
    image=DATA/'disk.raw'
    command('disk-size',['truncate','-s','320M',image])
    command('filesystem',['mkfs.ext4','-q','-F','-d',tree,image])
    command('filesystem-stat',['debugfs','-R','stat /payload',image])
    shutil.rmtree(tree)
    print('E4 setup complete',flush=True)

def package():
    from tools.componentizer.native_set.compile_original_unit import frontend_command,without_source_declaration_plugin
    from runtime.native.native_entries import source_type_command
    from tools.componentizer.whole_kernel.compile_source import compile_source
    from tools.aot.census import prepare as prepare_census
    from runtime.link.image import prepare
    target='page_cache_sync_ra';context=DATA/'support';build=SCRATCH/'build-support'
    output=SCRATCH/'candidate';output.mkdir(exist_ok=True)
    source=(ROOT/'kernel/mm/readahead.c').read_text()
    start=source.index('void page_cache_sync_ra(');end=source.index('EXPORT_SYMBOL_GPL(page_cache_sync_ra);',start)
    (output/'source.c').write_text(source[:start]+(HERE/'policy.c').read_text()+'\n'+source[end:])
    argv=without_source_declaration_plugin(frontend_command(build,Path('mm/.readahead.o.cmd'),output/'source.bc',source=output/'source.c'))
    argv=source_type_command(argv,[target],context/'source-declarations.so',output/'declarations')
    command('policy-frontend',argv,cwd=build)
    compiler=Path(CONFIG['compiler'])
    command('policy-extract',[compiler/'units','--input',output/'source.bc','--out',output/'extracted','--native-pointer-results','--select-function='+target])
    selected=next(r for r in csv.DictReader((output/'extracted/functions-0.tsv').open(),delimiter='\t') if r['function']==target)
    record=compile_source(output/'extracted'/(selected['id']+'.bc'),compiler,context/'native.vmlinux',output/'compiled',jobs=2,cache=SCRATCH/'source-cache')
    (RAW/'compilation.json').write_text(json.dumps(record,indent=2)+'\n')
    prepare_census(output/'compiled',context/'native.o',output/'prepared',Path(CONFIG['packager']),compiler/'bpf-codegen',jobs=2)
    entries=json.loads((output/'prepared/entries.json').read_text())
    # Auto uses the existing normal load first and records any trusted retry.
    prepare(entries,output/'package')
    print('E4 package ready',flush=True)

def measure(witness=False,stock_preflight=False):
    import tempfile
    from tools.kvm_guest import guest
    command('controller-build',['clang-18','-O2','-static',HERE/'workload.c','-o',DATA/'controller'])
    files={'controller':DATA/'controller','fio':DATA/'fio',
           'image-link':Path('/workspaces/AOTDEMO-inputs/image-link')}
    for line in subprocess.check_output(['ldd',str(DATA/'fio')],text=True).splitlines():
        match=re.search(r'(/\S+)',line)
        if match:files[match[1].lstrip('/')]=Path(match[1])
    for path in (SCRATCH/'candidate/package').glob('*'):
        if path.is_file():files['candidate/'+path.name]=path.resolve()
    for cycle in ([99] if witness else [98] if stock_preflight else range(CONFIG['repetitions'])):
        for name in (('stock',) if stock_preflight else ('support',) if witness else (('stock','support') if cycle%2==0 else ('support','stock'))):
            out=RAW/(('preflight' if stock_preflight else 'witness' if witness else 'boot')+f'-{cycle:02d}-{name}');out.mkdir(exist_ok=True)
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
/controller '''+name+''' 1 '''+str(cycle)+''' > /output/controller.stdout
echo $? > /output/controller.rc
/bin/busybox dmesg > /output/dmesg
'''
            if witness:
                tracing='''/bin/busybox mount -t tracefs tracefs /trace
echo __x64_sys_pread64 > /trace/set_ftrace_filter
echo function > /trace/current_tracer
echo 1 > /trace/events/readahead/page_cache_ra_unbounded/enable
'''
                launch=launch.replace('set +e\n/controller',tracing+'set +e\n/controller')
                launch=launch.replace('/bin/busybox dmesg','echo 0 > /trace/tracing_on\n/bin/busybox cat /trace/trace > /output/readahead.trace\n/bin/busybox dmesg')
            args=[]
            for _ in range(2):args+=['-drive','if=virtio,format=raw,readonly=on,cache=none,file='+str(DATA/'disk.raw')]
            command('memory-before-'+out.name,['free','-g'])
            with tempfile.TemporaryDirectory(prefix='e4-guest-',dir=SCRATCH) as temporary:
                guest(Path(temporary),out,DATA/name/'native.bzImage',files,launch,'guest',
                      memory_mib=2048,extra_qemu_args=tuple(args),kernel_args='pti=off',retire_staging=True)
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
    for kernel,mode in [('stock','default'),('stock','ra0'),('support','default')]:
        for tenant in ('a','b'):
            for metric in ('elapsed_ns','fio_read_runtime_ms','read_ios','read_sectors'):
                ratios=[float(indexed[(cycle,'support','scoped',tenant)][metric])/float(indexed[(cycle,kernel,mode,tenant)][metric]) for cycle in sorted({r['cycle'] for r in rows})]
                paired.append(dict(comparison='scoped/'+kernel+'-'+mode,tenant=tenant,metric=metric,n=len(ratios),median_ratio=median(ratios),min_ratio=min(ratios),max_ratio=max(ratios),faster_pairs=sum(value<1 for value in ratios)))
    with (RAW/'paired.csv').open('w') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(paired[0]))
        writer.writeheader();writer.writerows(paired)
    print((RAW/'paired.csv').read_text(),flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase',choices=['setup','support','assets','fio-guest','fixture','package','stock-preflight','witness','measure','summarize'])
    args=parser.parse_args()
    {'setup':setup,'support':lambda:setup(('support',)),'assets':assets,'fio-guest':fio_guest,'fixture':fixture,'package':package,'stock-preflight':lambda:measure(stock_preflight=True),'witness':lambda:measure(True),'measure':measure,'summarize':summarize}[args.phase]()
