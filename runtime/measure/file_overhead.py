"""Price source-built file callbacks against concurrent native application peers."""
import argparse
import csv
import gzip
import hashlib
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time

from runtime.link.pipeline import ROOT
from runtime.link.source_module import build_versions, compile_callbacks


def retain_inputs(work, out, args):
    inputs = {'workload': work/'dd-workload', 'gnu-dd': Path('/usr/bin/dd'),
              'libc.so.6': Path('/lib/x86_64-linux-gnu/libc.so.6'),
              'ld-linux-x86-64.so.2': Path('/lib64/ld-linux-x86-64.so.2')}
    identities = {}
    for name, path in inputs.items():
        contents = path.read_bytes(); identities[name] = hashlib.sha256(contents).hexdigest()
        (out/(name+'.gz')).write_bytes(gzip.compress(contents))
    for name in ['image', 'driver', 'btf']:
        identities[name] = hashlib.sha256(getattr(args, name).read_bytes()).hexdigest()
    identities['clang'] = subprocess.check_output(['clang-18', '--version'], text=True)
    identities['dd'] = subprocess.check_output(['/usr/bin/dd', '--version'], text=True)
    (out/'inputs.json.gz').write_bytes(gzip.compress(json.dumps(identities).encode()))


def collect(out, report):
    rows = []
    for root in [out, out/'call-scaling']:
      for backend in ['native', 'verified']:
        for boot in sorted((root/backend).glob('run-*')):
            for path in sorted((boot/'object-link').glob('*.csv.gz')):
                for row in csv.DictReader(gzip.decompress(path.read_bytes()).decode().splitlines()):
                    if row.get('phase') in ['application', 'syscall', 'witness']:
                        if int(row['errors']): raise RuntimeError('workload error: '+str(path))
                        rows.append(dict(backend=backend, boot=root.name+'/'+boot.name, **row))
    pairs = {}
    for row in rows:
        if row['phase'] != 'witness': pairs.setdefault((row['backend'], row['boot'], row['round']), {})[row['tag']] = row
    samples = {}
    scaling = {}
    for (backend, boot, _), pair in pairs.items():
        if set(pair) != {'native', 'copy'}: raise RuntimeError('missing comparison group')
        native, copy = pair['native'], pair['copy']
        for field in ['phase', 'jobs', 'block_bytes', 'blocks_per_job']:
            if native[field] != copy[field]: raise RuntimeError('different work in comparison groups')
        if min(int(native['end_ns']), int(copy['end_ns'])) <= max(int(native['begin_ns']), int(copy['begin_ns'])):
            raise RuntimeError('comparison groups did not overlap')
        before = int(native['end_ns'])-int(native['begin_ns']); after = int(copy['end_ns'])-int(copy['begin_ns'])
        count = int(native['blocks_per_job']) if native['phase'] == 'syscall' else 0
        key = (backend, native['phase'], int(native['block_bytes']), count, boot)
        value = (after-before)/int(native['blocks_per_job']) if native['phase'] == 'syscall' else after/before
        samples.setdefault(key, []).append(value)
        if native['phase'] == 'syscall':
            scaling.setdefault((backend, boot), {}).setdefault(int(native['blocks_per_job']), []).append(after-before)
    summaries = {}
    for (backend, phase, size, count, boot), values in samples.items():
        summaries.setdefault((backend, phase, size, count), []).append(statistics.median(values))
    report.mkdir(parents=True, exist_ok=True)
    fields = ['backend', 'boot', 'phase', 'tag', 'round', 'jobs', 'block_bytes', 'blocks_per_job', 'begin_ns', 'end_ns', 'user_us', 'system_us', 'expected', 'calls', 'errors']
    with (report/'results.csv').open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n'); writer.writeheader(); writer.writerows(rows)
    descriptions = []
    for backend in ['native', 'verified']:
        values = [value for key, values in summaries.items() if key[0] == backend and key[1] == 'application' for value in values]
        if values: descriptions.append(f'{backend} copy GNU dd boot medians {min(values):.3f}–{max(values):.3f}× its native peer.')
    slopes = {}
    for (backend, boot), counts in scaling.items():
        if len(counts) < 3: continue
        points = [(count, statistics.median(values)) for count, values in counts.items()]
        xmean = statistics.mean(x for x, _ in points); ymean = statistics.mean(y for _, y in points)
        slope = sum((x-xmean)*(y-ymean) for x,y in points)/sum((x-xmean)**2 for x,_ in points)
        slopes.setdefault(backend, []).append(slope)
    for backend, values in sorted(slopes.items()):
        descriptions.append(f'{backend} copy three-count slope {min(values):.3f}–{max(values):.3f}ns/write (median {statistics.median(values):.3f}).')
    (out/'call-slopes.json.gz').write_bytes(gzip.compress(json.dumps(slopes).encode()))
    (out/'paired-medians.json.gz').write_bytes(gzip.compress(json.dumps([dict(backend=k[0], phase=k[1], bytes=k[2], iterations=k[3], boot_medians=v) for k,v in summaries.items()]).encode()))
    overlap = ('native' in slopes and 'verified' in slopes and
        max(min(slopes['native']), min(slopes['verified'])) <= min(max(slopes['native']), max(slopes['verified'])))
    (report/'analysis.md').write_text('Source-built Linux write_null runs as native and independently verified eBPF file callbacks against concurrent native peers. '
        +f'{len({(row["backend"], row["boot"]) for row in rows})} KVM boots, {sum(int(row["blocks_per_job"]) for row in rows if row["phase"] == "syscall"):,} loop writes and {sum(int(row["jobs"]) for row in rows if row["phase"] == "application")} GNU dd jobs complete without errors. '
        +' '.join(descriptions)+' '
        +('Control spread overlaps the verified slope, so these samples do not isolate BPF execution cost. ' if overlap else '')
        +'Open/binding and error-marker witnesses precede timing; CPU assignment and launch order reverse each round. The loop includes the whole write syscall and amortized userspace/fork/wait cost. Source-to-object correspondence remains trusted; protected admission and fault rollback remain open. '
        +f'Raw `{out.relative_to(ROOT) if out.is_relative_to(ROOT) else out}/`; [CSV](results.csv).\n')
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['config', 'kernel-source', 'kernel-build', 'sdk', 'libbpf', 'image', 'driver', 'btf', 'report']:
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--work', type=Path)
    parser.add_argument('--out', type=Path)
    parser.add_argument('--pahole', default='pahole')
    parser.add_argument('--collect-only', action='store_true')
    parser.add_argument('--build-work', type=Path, help='reuse these completed source/module/callback builds in another boot series')
    args = parser.parse_args(); config = json.loads(args.config.read_text())
    identity = 'wk-file-overhead-'+time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())+'-'+str(os.getpid())
    args.work = args.work or Path('/var/tmp/ebpfos-wk')/identity
    args.out = args.out or ROOT/'results'/identity
    work, out = args.work.resolve(), args.out.resolve(); work.mkdir(parents=True, exist_ok=True); out.mkdir(parents=True, exist_ok=True)
    if args.collect_only: return collect(out, args.report)
    (work/'tmp').mkdir(exist_ok=True); os.environ['TMPDIR'] = str(work/'tmp'); os.environ['EBPFOS_EFFECTS_CACHE'] = str(work/'effects-cache')
    for name in ['image', 'driver', 'btf']:
        source = getattr(args, name).resolve()
        if source.suffix == '.gz':
            destination = work/name; destination.write_bytes(gzip.decompress(source.read_bytes())); destination.chmod(0o755); setattr(args, name, destination)
    def run(label, argv, cwd=None):
        argv = list(map(str, argv)); result = subprocess.run(argv, cwd=cwd, capture_output=True)
        (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv, rc=result.returncode)).encode()+b'\n'+result.stdout+result.stderr))
        result.check_returncode(); return result.stdout
    source = args.kernel_source.resolve()/'drivers/char/mem.c'; original = source.read_text()
    before = 'static ssize_t write_null(struct file *file, const char __user *buf,\n\t\t\t  size_t count, loff_t *ppos)\n{\n\treturn count;\n}'
    if original.count(before) != 1: raise ValueError('Linux write_null definition changed')
    units = [(name, original.replace(before, before.replace('static ssize_t', 'ssize_t').replace('return count;', body)))
             for name, body in [('original', 'return count;'), ('marker', 'return -EIO;')]]
    built = args.build_work.resolve() if args.build_work else work
    if args.build_work:
        module = built/'versions'; versions = json.loads((module/'versions.json').read_text())['versions']
        effects = [built/(name+'.bc') for name in ['original', 'marker']]
        objects = json.loads((built/'callback-objects.json').read_text())
    else:
        module, versions, effects = build_versions(source_tree=args.kernel_source.resolve(), build=args.kernel_build.resolve(),
            recipe=args.kernel_build.resolve()/'drivers/char/.mem.o.cmd', root='write_null', module='wk_file_overhead',
            units=units, work=work, out=out, run=run, pahole=args.pahole)
        objects = compile_callbacks(effects=effects, root='write_null', driver=args.driver.resolve(), btf=args.btf.resolve(), work=work, out=out, run=run)
        (work/'callback-objects.json').write_text(json.dumps(objects))
        run('workload-build', ['clang-18', '-static', '-O2', '-Wall', '-Wextra', '-Werror', ROOT/'tests/file-evolution/dd_workload.c', '-o', work/'dd-workload'])
    retain_inputs(built, out, args)
    for path in ['runtime/measure/file_overhead.py', 'runtime/link/source_module.py', 'tests/file-evolution/dd_workload.c']:
        (out/(path.replace('/', '-')+'.gz')).write_bytes(gzip.compress((ROOT/path).read_bytes()))
    (out/'config.json.gz').write_bytes(gzip.compress(args.config.read_bytes()))
    for backend in ['native', 'verified']:
        commands = [dict(op='baseline', function='write_null', source=str(effects[0]))]
        if backend == 'native': commands.append(dict(op='exec', argv=['/bin/busybox', 'insmod', '/wk_file_overhead.ko']))
        for name, index in [('copy', 0), ('marker', 1)]:
            binding = dict(function='write_null', source_function='write_null', source=str(effects[index]))
            if backend == 'native': binding['replacement'] = versions[index]['entries'][0]['target']
            else: binding.update(objects[index])
            commands.append(dict(op='prepare', name=name, bindings=[binding], **(dict(module='wk_file_overhead') if backend == 'native' else {})))
        for name, view, error in [('native', None, 0), ('marker', 'marker', 5), ('copy', 'copy', 0), ('peer', None, 0)]:
            command = dict(op='exec', argv=['/dd-workload', 'write-witness', str(error)], stdout='/output/witness-'+name+'.csv')
            if view: command['view'] = view
            commands.append(command)
        for name in ['native', 'copy']:
            command = dict(op='exec', argv=['/dd-workload', 'trace', name, 'write'])
            if name == 'copy': command['view'] = name
            commands.append(command)
        cases = [('write', size, config['count'], 2) for size in config['blocks']]+[('loop', 64, count, 1) for count in config.get('loop_counts', [config['loop_count']])]
        for case, (mode, size, count, jobs) in enumerate(cases):
            for repeat in range(config['rounds']):
                tag = str(case)+'-'+str(repeat)
                for name in (['native', 'copy'] if repeat%2 == 0 else ['copy', 'native']):
                    first = 0 if (name == 'native') == (repeat%2 == 0) else 2
                    command = dict(op='spawn', id=name+'-'+tag, ready=True, argv=['/dd-workload', 'bench', name, tag, str(jobs), str(first), str(size), str(count), mode], stdout='/output/'+name+'-'+tag+'.csv')
                    if name == 'copy': command['view'] = name
                    commands.append(command)
                commands.append(dict(op='exec', argv=['/bin/busybox', 'touch', '/output/go-'+tag]))
                for name in ['native', 'copy']: commands.append(dict(op='join', id=name+'-'+tag))
        plan = work/(backend+'-plan.json'); plan.write_text(json.dumps(dict(commands=commands), indent=2)+'\n')
        for boot in range(config['boots']):
            files = ['--file', 'wk_file_overhead.ko='+str(module/'wk_file_overhead.ko')] if backend == 'native' else []
            launch = [sys.executable, ROOT/'tools/rt.py', 'object-link', '--mode', backend+'-comparison', '--plan', plan,
                '--sdk', args.sdk.resolve(), '--libbpf', args.libbpf.resolve(), '--image', args.image.resolve(),
                '--work', work/backend/str(boot), '--out', out/backend/('run-'+str(boot)), '--file', 'dd-workload='+str(built/'dd-workload'), *files,
                '--file', 'gnu-dd=/usr/bin/dd', '--file', 'libc.so.6=/lib/x86_64-linux-gnu/libc.so.6', '--file', 'ld-linux-x86-64.so.2=/lib64/ld-linux-x86-64.so.2', '--file', 'strace=/usr/bin/strace']
            for library in ['libunwind-ptrace.so.0', 'libunwind-x86_64.so.8', 'libunwind.so.8', 'liblzma.so.5']:
                launch += ['--file', library+'=/lib/x86_64-linux-gnu/'+library]
            run(backend+'-'+str(boot), launch)
    if config.get('loop_control'):
        control = dict(config, blocks=[], loop_counts=[65536, 262144, 1048576], loop_control=False)
        path = work/'scaling-config.json'; path.write_text(json.dumps(control, indent=2)+'\n')
        launch = [sys.executable, '-m', 'runtime.measure.file_overhead', '--config', path, '--build-work', built,
                  '--work', work/'call-scaling', '--out', out/'call-scaling', '--report', work/'scaling-report']
        for name in ['kernel_source', 'kernel_build', 'sdk', 'libbpf', 'image', 'driver', 'btf', 'pahole']:
            launch += ['--'+name.replace('_', '-'), getattr(args, name)]
        run('call-scaling', launch)
    rows = collect(out, args.report); print(json.dumps(dict(rows=len(rows), boots=len({(row['backend'], row['boot']) for row in rows}))))


if __name__ == '__main__': main()
