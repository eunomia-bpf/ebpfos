"""Prepare frozen Native inventory and FD-holder controls with shared readers."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT))
from experiments.perf.attribution.applications import python_runtime_files, loader_capture_command
from runtime.measure.native_trace import tracefs_mount
from tools.aot.tasks import struct_members


def unit_requests(args):
    """List retained provider inputs for each producer, without producing code."""
    providers=json.loads((args.tree/'inputs/prepared/source-providers.json').read_text())['units']
    groups={'item8-A-B':{'filemap_splice_read','splice_folio_into_pipe'}}
    for label,path in (
        ('item23-W1',ROOT/'experiments/usecases/parallel-directory-20261124/functions.csv'),
        ('item21-stream',ROOT/'experiments/usecases/update-stream-20261124/functions.csv')):
        with path.open()as stream:
            groups[label]={row['function']for row in csv.DictReader(stream)
                           if row.get('kind')=='function' and row.get('function')}
    rows=[];missing=[]
    def records(unit):
        folder=args.tree/'inputs/prepared'/unit
        inputs=folder/'inputs.json'
        if not inputs.exists():return unit,None,[]
        saved=json.loads(inputs.read_text())
        imports=set()
        for path in folder.glob('provider-units-*.json'):
            imports.update(json.loads(path.read_text()))
        return unit,saved,sorted(imports)
    # Consult each retained unit's metadata once, even across producer groups.
    cache={}
    with ThreadPoolExecutor(max_workers=32)as pool:
        for group,names in groups.items():
            roots={providers[name][0]for name in names if name in providers}
            missing.extend(dict(producer=group,function=name,reason='no original unit in frozen provider map')
                           for name in sorted(names-providers.keys()))
            pending=roots;seen=set()
            while pending:
                new=sorted(pending-cache.keys())
                cache.update((unit,(saved,imports))for unit,saved,imports in pool.map(records,new))
                following=set()
                for unit in sorted(pending):
                    saved,imports=cache[unit];seen.add(unit)
                    if saved is None:
                        missing.append(dict(producer=group,function=unit,reason='retained inputs.json absent'))
                        continue
                    for name,binding in saved['bindings'].items():
                        if not binding[1] or name in names:continue
                        rows.append(dict(producer=group,unit='units/'+binding[1][0],symbol=name,
                            basis='retained native Source ABI consultation'if binding[0]else'retained provider binding',
                            parent_unit=unit))
                    for imported in imports:
                        rows.append(dict(producer=group,unit='units/'+imported,symbol='',
                            basis='retained provider-units import',parent_unit=unit))
                    following.update(set(imports)-seen)
                pending=following
    # Instrumentation adds this explicit native declaration to the pair.
    name='bpf_trace_vprintk'
    if name in providers:
        rows.append(dict(producer='item8-A-B',unit='units/'+providers[name][0],symbol=name,
            basis='instrumented pair explicit native declaration',parent_unit='new component'))
    unique=sorted({row['unit']for row in rows})
    previous=args.unit_requests.read_text().splitlines()if args.unit_requests.exists()else[]
    args.unit_requests.parent.mkdir(parents=True,exist_ok=True)
    args.unit_requests.write_text('\n'.join(dict.fromkeys([*previous,*unique]))+'\n')
    for name,values,fields in [('units.csv',rows,['producer','unit','symbol','basis','parent_unit']),
                               ('missing.csv',missing,['producer','function','reason'])]:
        with (args.out/name).open('w')as stream:
            writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader();writer.writerows(values)
    summary=dict(research_questions=['RQ2','RQ4'],units=len(unique),rows=len(rows),missing=len(missing),
        by_producer={group:len({row['unit']for row in rows if row['producer']==group})for group in groups},
        request=str(args.unit_requests),CC=0,LD=0,AR=0,producer=False,guest=False,
        scope='Exact directory names from retained original read dependencies plus explicit pair instrumentation. Changed-site private imports can extend this list; no complete new-version read trace is claimed.',
        readiness='inputs/build/src restored; each requested unit uses raw/units-<dir>-restored.marker; full restoration marker will not appear')
    (args.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary))


def fd_holder_plan(args):
    from runtime.link.image import prepare
    from experiments.perf.attribution.applications import runtime_dependencies
    from tools.toolchain import HOME
    entries=json.loads((args.tree/'inputs/prepared/entries.json').read_text())
    entry=next(row for row in entries if row.get('target')=='map_create')
    package=args.out/'package'
    prepare([dict(entry, text_target=False)],package)
    supplied=json.loads((package/'files.json').read_text())
    files=python_runtime_files()
    files.update({'program/'+name:Path(path) for name,path in supplied.items()})
    files.update({'usr/local/bin/image-link':HOME/'llvm-bpf/bin/image-link',
                  'libcomponent.so':HOME/'llvm-bpf/bin/libcomponent.so',
                  'usr/local/bin/bpftool':args.tree/'build/tools/bpf/bpftool/bpftool',
                  'segment_control.py':ROOT/'experiments/usecases/component-composition/high-frequency-20261123/controller.py',
                  'fd_holder_control.py':Path(__file__).with_name('fd_holder_control.py')})
    files.update(runtime_dependencies({name:path for name,path in files.items()
        if name.endswith('.so')or name.endswith('/bpftool')or name.endswith('/image-link')},()))
    script='PYTHONHOME=/usr PYTHONDONTWRITEBYTECODE=1 /usr/bin/python3.12 /fd_holder_control.py\n'
    config=dict(research_questions=['RQ2','RQ4','RQ5'],files={name:str(path)for name,path in files.items()},
        launch=script.splitlines(),scope='actual program FD liveness after original loader exit; no replacement or2472 workload',
        CC=0,LD=0,AR=0)
    (args.out/'guest.json').write_text(json.dumps(config,indent=2)+'\n')
    print(json.dumps(dict(config=str(args.out/'guest.json'),files=len(files),existing_program='map_create',
                         text_target=False,code_compilation=False,guest=False)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--fd-holder-plan', action='store_true')
    parser.add_argument('--unit-requests',type=Path,help='write exact retained provider directory requests; no producer')
    args = parser.parse_args()
    if args.unit_requests:
        if args.dry_run:
            print(json.dumps(dict(out=str(args.out),request=str(args.unit_requests),
                                  CC=0,LD=0,AR=0,producer=False,guest=False)))
        else:
            args.out.mkdir(parents=True,exist_ok=True)
            unit_requests(args)
        return
    if args.fd_holder_plan:
        if args.dry_run:
            print(json.dumps(dict(out=str(args.out),existing_program='map_create',text_target=False,
                                  image_build=False,producer=False,guest=False)))
        else:
            args.out.mkdir(parents=True,exist_ok=True)
            fd_holder_plan(args)
        return
    offsets = struct_members(args.tree/'inputs/native.vmlinux', dict(
        ext4_inode_info=['vfs_inode', 'i_rsv_conversion_work'],
        work_struct=['func'], bpf_prog=['bpf_func']))
    work = offsets['ext4_inode_info.i_rsv_conversion_work']-offsets['ext4_inode_info.vfs_inode']
    callback = dict(work=work, function=work+offsets['work_struct.func'])
    files = python_runtime_files()
    files['measure-observations.py'] = ROOT/'runtime/measure/host_contention.py'
    script = tracefs_mount()+'''/bin/busybox mkdir -p /sys/fs/cgroup
/bin/busybox mount -t cgroup2 none /sys/fs/cgroup
/bin/busybox uname -a > /output/preflight-uname
/bin/busybox cat /proc/meminfo > /output/preflight-meminfo
'''
    for moment in ('before', 'live', 'rollback'):
        script += loader_capture_command('retirement-preflight', 'native',
            'will-20261124', moment, None,
            release_trace_offset=offsets['bpf_prog.bpf_func'], callback_offsets=callback)
    script += 'echo done > /output/done\n'
    subprocess.run(['sh', '-n'], input=script, text=True, check=True)
    config = dict(research_questions=['RQ2','RQ4','RQ5'], files={k:str(v) for k,v in files.items()},
                  launch=script.splitlines(), offsets=offsets,
                  scope='Native inventory/trace support only; no component publication or2472 workload',
                  missing_bpftool='Recorded as missing by the existing capture reader; no substitute binary',
                  CC=0, LD=0, AR=0)
    if not args.dry_run:
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out/'guest.json').write_text(json.dumps(config, indent=2)+'\n')
    print(json.dumps(dict(files=len(files), offsets=offsets, syntax='passed',
                          compile=False, guest=False, config=str(args.out/'guest.json'))))


if __name__ == '__main__':
    main()
