"""Prepare frozen Native inventory and FD-holder controls with shared readers."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT))
from experiments.perf.attribution.applications import python_runtime_files, loader_capture_command
from runtime.measure.native_trace import tracefs_mount
from tools.aot.tasks import struct_members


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
    args = parser.parse_args()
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
