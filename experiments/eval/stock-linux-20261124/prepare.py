"""Read prebuilt stock baseline inputs without building a kernel."""
import argparse
import csv
import io
import json
from importlib import import_module
from pathlib import Path
import subprocess
import sys
import tarfile
import time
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


def stock_boot(config):
    """Read the pinned prebuilt boot member without extracting a build tree."""
    package=read_url(config['image'])
    result=subprocess.run(['dpkg-deb','--fsys-tarfile','/dev/stdin'],
                          input=package,capture_output=True,check=True)
    with tarfile.open(fileobj=io.BytesIO(result.stdout),mode='r:*')as archive:
        member=next(m for m in archive if m.isfile()and
                    m.name.endswith('/boot/vmlinuz-'+config['release']))
        payload=archive.extractfile(member).read()
    return payload, dict(source=config['image'],release=config['release'],member=member.name,
                        package_bytes=len(package),bytes=len(payload),image_CC=0,image_LD=0,image_AR=0)


def stage_kernel(args, config):
    """Retain the stock baseline input beside the unchanged c642 build outputs."""
    args.out.mkdir(parents=True,exist_ok=True)
    payload,record=stock_boot(config)
    target=args.tree/'inputs/stock.vmlinuz'
    target.write_bytes(payload)
    record.update(path=str(target.resolve()),staged_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()))
    (args.out/'stock-kernel.json').write_text(json.dumps(record,indent=2)+'\n')
    print(json.dumps(record))
    return 0


def run_stock_table(args, config):
    """Historical single-slot cohort; new triples use the separate stock input."""
    args.out.mkdir(parents=True, exist_ok=True)
    slot=args.tree/'inputs/native.bzImage'
    before=slot.stat()
    commands=json.loads(args.table_commands.read_text())['table_commands']
    payload,record=stock_boot(config)
    # All prior image readers finish before this queued command is started.
    # The original base is already archived off Workspace; no local copy.
    installed=dict(record,slot=str(slot.resolve()),
        previous_bytes=before.st_size,previous_mtime_ns=before.st_mtime_ns,
        installed_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),
        image_CC=0,image_LD=0,image_AR=0)
    results=[]
    try:
        slot.write_bytes(payload)
        (args.out/'stock-slot.json').write_text(json.dumps(installed,indent=2)+'\n')
        for item in commands:
            with(args.out/(item['name']+'.log')).open('w')as log:
                done=subprocess.run(item['command'],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
            results.append(dict(name=item['name'],command=item['command'],returncode=done.returncode))
            (args.out/'table-results.json').write_text(json.dumps(results,indent=2)+'\n')
            print(json.dumps(results[-1]),flush=True)
    finally:
        args.restore_request.parent.mkdir(parents=True,exist_ok=True)
        request=dict(tree=str(args.tree.resolve()),source='um760:/srv/archive/ebpfos-images/phobos-vt/04-isolation/inputs/native.bzImage',
                     stock_results=str((args.out/'table-results.json').resolve()),
                     requested_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()))
        args.restore_request.write_text(json.dumps(request,indent=2)+'\n')
        (args.out/'restore-request.json').write_text(json.dumps(request,indent=2)+'\n')
    return int(any(row['returncode']for row in results))


def stage_modules(config, out):
    """Extract only the prebuilt overlay module and its recorded dependencies."""
    from tools.aot.outputs import restore_retained
    out.mkdir(parents=True, exist_ok=True)
    package = read_url(config['modules'])
    result = subprocess.run(['dpkg-deb', '--fsys-tarfile', '/dev/stdin'],
                            input=package, capture_output=True)
    (out/'dpkg.stderr').write_bytes(result.stderr)
    result.check_returncode()
    records = {}
    with tarfile.open(fileobj=io.BytesIO(result.stdout), mode='r:*') as archive:
        members = {member.name:member for member in archive if member.isfile()}
        pending = ['overlay']
        while pending:
            name = pending.pop()
            if name in records:
                continue
            matches = [member for path,member in members.items()
                if '/lib/modules/'+config['release']+'/' in path
                and Path(path).name.split('.ko')[0].replace('-', '_') == name.replace('-', '_')
                and '.ko' in Path(path).name]
            if len(matches) != 1:
                raise RuntimeError('module package member not unique: '+name)
            member = matches[0]
            target = out/Path(member.name).name
            target.write_bytes(archive.extractfile(member).read())
            metadata = subprocess.run(['modinfo', str(target)], text=True,
                                      capture_output=True, check=True).stdout
            fields = {}
            for line in metadata.splitlines():
                key, separator, value = line.partition(':')
                if separator:
                    fields.setdefault(key, []).append(value.strip())
            dependencies = [item for value in fields.get('depends', [])
                            for item in value.split(',') if item]
            decoded = target
            if target.suffix == '.zst':
                decoded = target.with_suffix('')
                restore_retained([decoded], out/('decode-'+name), jobs=1)
            elif target.suffix in ('.xz', '.gz'):
                import gzip, lzma
                decoded = target.with_suffix('')
                decoded.write_bytes((lzma.decompress if target.suffix == '.xz'
                                     else gzip.decompress)(target.read_bytes()))
            records[name] = dict(name=name, member=member.name,
                package_member_bytes=member.size, path=str(decoded.resolve()),
                bytes=decoded.stat().st_size, depends=dependencies,
                vermagic=fields.get('vermagic', []), metadata=fields)
            pending.extend(dependencies)
    ordered = []
    def visit(name):
        if name in ordered:
            return
        for dependency in records[name]['depends']:
            visit(dependency)
        ordered.append(name)
    visit('overlay')
    summary = dict(research_question='RQ6', source=config['modules'],
        package_bytes=len(package), expected_release=config['release'],
        modules=[records[name] for name in ordered], load_order=ordered,
        image_CC=0, image_LD=0, image_AR=0, component_frontends=0,
        binary_retained=False, guest=False,
        scope='prebuilt module dependency payload only; actual insmod and boot identity remain runtime observations')
    (out/'modules.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps({key:value for key,value in summary.items() if key != 'modules'}))
    return summary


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
    parser.add_argument('--run-table',action='store_true',
                        help='install the prebuilt kernel in the single Native slot and run the existing table commands')
    parser.add_argument('--table-commands',type=Path,default=Path(__file__).with_name('commands.json'))
    parser.add_argument('--restore-request',type=Path,
                        default=Path('/workspaces/.agent-state/coordinator/restore-native-slot.request'))
    parser.add_argument('--stage-modules', action='store_true',
                        help='extract the prebuilt overlay module and its dependency closure; retain no boot binary')
    parser.add_argument('--stage-kernel',action='store_true',
                        help='retain the prebuilt baseline as inputs/stock.vmlinuz; leave c642 slots unchanged')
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
                              binary_retained=bool(args.stage_kernel), source_tree_created=False)))
        return
    if args.guest_plan or args.run_guest:
        workload_plan(args, config)
        return
    if args.run_table:
        return run_stock_table(args,config)
    if args.stage_modules:
        stage_modules(config, args.out)
        return
    if args.stage_kernel:
        return stage_kernel(args,config)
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
    raise SystemExit(main())
