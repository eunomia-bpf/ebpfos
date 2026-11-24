"""Read archive metadata/configuration without retaining a second kernel build."""
import argparse
import csv
import io
import json
from importlib import import_module
from pathlib import Path
import subprocess
import sys
import tarfile
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))


def workload_plan(args, config):
    """Reuse the retained co-run workload and its ordinary guest observer."""
    case = import_module('experiments.usecases.uc1-specialized.application_cases')
    parsed = case.argument_parser().parse_args([
        '--tree', str(args.tree), '--applications', str(args.applications),
        '--run', args.run, '--image', 'native', '--build-workload', 'libbpf',
        '--build-data-disk', str(args.build_data_disk), 'switch-prepare'])
    prepared = case.switch_workload(parsed, execute=False)
    files, script, out = prepared['files'], prepared['script'], prepared['out']
    files['stock-overlay.ko'] = args.overlay_module
    files['stock.config'] = args.stock_config
    script = ('/bin/busybox insmod /stock-overlay.ko > /output/stock-overlay.stdout '
              '2> /output/stock-overlay.stderr\n'
              'echo $? > /output/stock-overlay.rc\n'
              '/bin/busybox cat /proc/modules > /output/stock-modules\n'
              '/bin/busybox cat /proc/cmdline > /output/stock-cmdline\n'+script)
    subprocess.run(['sh', '-n'], input=script, text=True, check=True)
    (out/'stock-launch.sh').write_text(script)
    plan = dict(research_question='RQ6', archive=config,
                boot_storage=str(args.tree/'inputs/native.bzImage'),
                boot_identity='Ubuntu mainline7.1.8-070108-generic; native is the storage slot name',
                settings=dict(host_cpus=[0,1,2,3], threads=4, guest_memory_mib=2048,
                              warmup_seconds=5, service_seconds=30, redis_requests=1000000),
                workload=prepared['manifest'],
                files={name:str(path) for name,path in files.items()},
                missing_inputs=[str(path) for path in files.values() if not path.is_file()],
                limits='Preparation only; replace the single active base via archive restore before this guest. '
                       'The common runner requested-rung/config metadata describes its legacy tree; '
                       'this stock identity, stock.config, uname, cmdline and boot path identify this arm.')
    (out/'stock-plan.json').write_text(json.dumps(plan, indent=2)+'\n')
    if args.run_guest:
        from experiments.perf.attribution.compilation import disk_args
        from experiments.perf.realtime.run import execute
        execute(args.tree, out/'execution', 'native',
                dict(host_cpus=[0,1,2,3], threads=4, guest_memory_mib=2048,
                     extra_qemu_args=disk_args(args.build_data_disk)),
                30, files, script, timeout_seconds=600)
        # The common co-run reader consumes out/run. Preserve the actual
        # execution layout explicitly; it is never a replacement receipt.
        print(json.dumps(dict(execution=str(out/'execution'), plan=str(out/'stock-plan.json'))))
    else:
        print(json.dumps(dict(plan=str(out/'stock-plan.json'),
                              missing_inputs=plan['missing_inputs'], image_build=False, guest=False)))


def read_url(url):
    with urlopen(url, timeout=45) as response:
        return response.read()


def config_values(text):
    result = {}
    for line in text.splitlines():
        if line.startswith('CONFIG_') and '=' in line:
            name, value = line.split('=', 1)
            result[name] = value
        elif line.startswith('# CONFIG_') and line.endswith(' is not set'):
            result[line[2:-11]] = 'n'
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--native-config', type=Path, required=True)
    parser.add_argument('--native-label', required=True)
    parser.add_argument('--stock-config', type=Path,
                        help='reuse the retained text configuration after Native restoration')
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--guest-plan', action='store_true')
    parser.add_argument('--run-guest', action='store_true')
    parser.add_argument('--tree', type=Path, default=Path('/workspaces/store/trees/edit-loop-native'))
    parser.add_argument('--applications', type=Path, default=Path('/workspaces/store/apps/static'))
    parser.add_argument('--build-data-disk', type=Path,
        default=Path('/workspaces/store/trees/edit-loop-native/raw/will-run-preparation-20261124/userland-data/workload-data.ext4'))
    parser.add_argument('--overlay-module', type=Path,
        default=Path('/workspaces/store/trees/edit-loop-native/inputs/stock-modules/overlay.ko'))
    parser.add_argument('--run', default='20261124-will-stock-linux-plan')
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    if args.dry_run:
        print(json.dumps(dict(config=config, image_build=False, guest=False,
                              binary_retained=False, source_tree_created=False)))
        return
    if args.guest_plan or args.run_guest:
        workload_plan(args, config)
        return
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    if args.stock_config:
        stock = args.stock_config.read_text()
        package_members = []
    else:
        (out/'archive-index.html').write_bytes(read_url(config['archive']))
        (out/'amd64-index.html').write_bytes(read_url(config['archive']+'amd64/'))
        # dpkg emits the tar to a pipe; the package and headers stay in memory.
        # Only .config text is saved, never vmlinuz or a source/header tree.
        package = read_url(config['headers'])
        result = subprocess.run(['dpkg-deb', '--fsys-tarfile', '/dev/stdin'],
                                input=package, capture_output=True)
        (out/'dpkg.stderr').write_bytes(result.stderr)
        result.check_returncode()
        with tarfile.open(fileobj=io.BytesIO(result.stdout), mode='r:*') as archive:
            package_members = [member.name for member in archive]
            member = archive.getmember(config['config_member'])
            stock = archive.extractfile(member).read().decode()
    native = args.native_config.read_text()
    (out/'stock.config').write_text(stock)
    (out/'native-observed.config').write_text(native)
    before, after = config_values(native), config_values(stock)
    rows = [dict(option=name, native=before.get(name, 'absent'),
                 stock=after.get(name, 'absent'))
            for name in sorted(before.keys() | after.keys())
            if before.get(name) != after.get(name)]
    with (out/'config-differences.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, ['option', 'native', 'stock'], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    locations = {}
    for name in ('image', 'modules'):
        with urlopen(Request(config[name], method='HEAD'), timeout=45) as response:
            locations[name] = dict(url=response.url, status=response.status,
                                   bytes=response.headers.get('Content-Length'),
                                   last_modified=response.headers.get('Last-Modified'))
    stat = args.native_config.stat()
    summary = dict(research_question='RQ6', native_label=args.native_label,
                   native_config=dict(path=str(args.native_config.resolve()),
                                      bytes=stat.st_size, mtime_ns=stat.st_mtime_ns),
                   native_options=len(before), stock_options=len(after),
                   different_options=len(rows),
                   different_recorded_values=sum(row['native']!='absent' and row['stock']!='absent' for row in rows),
                   absent_from_one_config=sum(row['native']=='absent' or row['stock']=='absent' for row in rows),
                   locations=locations,
                   package_members=package_members, CC=0, LD=0, AR=0,
                   guest=0, binary_retained=False,
                   limits='Configuration text only; no boot/config equivalence or performance result')
    (out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps({key:value for key,value in summary.items() if key!='package_members'}))


if __name__ == '__main__':
    main()
