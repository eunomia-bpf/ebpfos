"""Run Linux native source-unit integration checks through RT."""
import argparse
import gzip
import json
import subprocess
import sys
from pathlib import Path
from runtime.link.pipeline import ROOT


def main(arguments=None):
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['config', 'kernel-build', 'kernel-source', 'unit-ir', 'image',
                 'reader', 'extractor', 'libbpf', 'pahole', 'work', 'out']:
        p.add_argument('--'+name, type=Path, required=True)
    p.add_argument('--csv', type=Path)
    p.add_argument('--repository', type=Path, default=ROOT,
                   help='Repository providing the committed controller for frozen tools')
    p.add_argument('--native-ir',type=Path,help='Prepared native image IR for static source entry ABI checks')
    p.add_argument('--native-imports',type=Path,help='Unchanged functions exported by this image')
    a = p.parse_args(arguments)
    config = json.loads(a.config.read_text())
    w, out = a.work.resolve(), a.out.resolve()
    w.mkdir(parents=True, exist_ok=True); out.mkdir(parents=True, exist_ok=True)
    build, source = a.kernel_build.resolve(), a.kernel_source.resolve()

    def run(label, command, expected_failure=None):
        command = list(map(str, command))
        q = subprocess.run(command, capture_output=True)
        (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(
            argv=command, rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr))
        print(label, q.returncode, flush=True)
        if expected_failure:
            if not q.returncode or expected_failure.encode() not in q.stderr:
                raise RuntimeError(label+': expected refusal '+expected_failure)
            return
        if q.returncode:
            raise RuntimeError(label+': '+q.stderr.decode(errors='replace')[-2500:])

    rt = [sys.executable, ROOT/'tools/rt.py']
    controller = w/'controller-source.cpp'
    controller.write_bytes(subprocess.check_output(['git', '-C', a.repository.resolve(),
        'show', 'HEAD:runtime/link/host/native_link.cpp']))
    (out/'controller-source.cpp.gz').write_bytes(gzip.compress(controller.read_bytes()))
    changed = w/'changed.txt'
    changed.write_text('\n'.join(config['functions'])+'\n')
    run('source-units', [*rt, 'link-units', '--reader', a.reader.resolve(),
        '--source', a.unit_ir.resolve(), '--image', a.image.resolve().parents[3]/'vmlinux',
        '--functions', changed, '--out', out/'units'])
    # The C fixture calls ordinary exported Linux functions. Its only role is
    # to observe both original entries and to price real, unhoisted calls.
    fixtures = ROOT/'tests/native-source'
    probe = w/'probe'; probe.mkdir(exist_ok=True)
    (probe/'probe.c').write_bytes((fixtures/config.get('probe_source', 'unit_probe.c')).read_bytes())
    for header in config.get('probe_headers', []):
        (probe/header).write_bytes((fixtures/header).read_bytes())
    defines = ['-D'+name for name in config.get('defines', [])]
    (probe/'Makefile').write_text('obj-m += rt_unit_probe.o\nrt_unit_probe-y := probe.o\nccflags-y += '+' '.join(defines)+'\n')
    run('probe-module', ['make', '-s', '-C', source, 'O='+str(build), 'LLVM=-18',
        'PAHOLE='+str(a.pahole.resolve()), 'M='+str(probe), 'modules'])
    baseline_probe = probe/'rt_unit_probe.ko'
    if config.get('baseline_probe_defines'):
        # An original private entry may use a specialized ABI. Its prepared
        # image restores C; keep the separate original probe's calls explicit.
        original_probe = w/'baseline-probe'; original_probe.mkdir()
        (original_probe/'probe.c').write_bytes((probe/'probe.c').read_bytes())
        extra = ['-D'+name for name in config['baseline_probe_defines']]
        (original_probe/'Makefile').write_text('obj-m += rt_unit_probe.o\nrt_unit_probe-y := probe.o\nccflags-y += '+' '.join(defines+extra)+'\n')
        run('baseline-probe-module', ['make', '-s', '-C', source, 'O='+str(build), 'LLVM=-18',
            'PAHOLE='+str(a.pahole.resolve()), 'M='+str(original_probe), 'modules'])
        baseline_probe = original_probe/'rt_unit_probe.ko'
    run('workload', ['cc', '-static', '-O2', *defines, fixtures/config.get('workload_source', 'unit_workload.c'), '-o', w/'unit-workload',*config.get('workload_libraries',[])])
    from runtime.link.pipeline import guest
    baseline_files = {'rt_unit_probe.ko': baseline_probe,
                      'unit-workload': w/'unit-workload', 'unit-launch.sh': fixtures/'unit_workload.sh'}
    if config.get('probe_symbols'):
        (w/'probe-symbols').write_text(''.join(parameter+' '+symbol+'\n'
            for parameter, symbol in config['probe_symbols'].items()))
        baseline_files['probe-symbols'] = w/'probe-symbols'
    native_launch = ('RT_NATIVE_GENERATION=0 /bin/busybox taskset -c 0 /bin/busybox sh /unit-launch.sh > /output/native-source.csv\n'
        'echo $? > /output/controller.rc\n')
    guest(w/'native', out/'native', build/'arch/x86/boot/bzImage',
        baseline_files,
        native_launch, 'native-source', memory_mib=2048,
        timeout_seconds=config.get('timeout_seconds',180))
    baseline_status=gzip.decompress((out/'native/native-source/controller.rc.gz').read_bytes()).decode().strip()
    if baseline_status!='0':raise RuntimeError('native baseline workload failed: '+baseline_status)
    translation_units = config.get('translation_units', [config])
    versions = []
    for value in config['values']:
        directory = w/('source'+str(value)); directory.mkdir(exist_ok=True)
        inputs = []
        for unit in translation_units:
            relative = Path(unit['translation_unit'])
            target = directory/relative
            target.parent.mkdir(parents=True, exist_ok=True)
            # Image exports can wrap the C file around its retained original.
            # Apply the source edit to Linux's body, before those export shims.
            original_source = (source/relative).with_name(relative.stem+'.native-original.c')
            original = (original_source if original_source.is_file() else source/relative).read_text()
            for edit in unit.get('edits', [unit]):
                if original.count(edit['before']) != 1:
                    raise ValueError('source edit must select one original expression')
                original = original.replace(edit['before'], edit['after'].format(value=value), 1)
            target.write_text(original)
            recipe = build/Path(unit.get('recipe', str(relative.with_name('.'+relative.stem+'.o.cmd'))))
            inputs.append(dict(source=str(target), recipe=str(recipe)))
        manifest = directory/'version.json'
        manifest.write_text(json.dumps(dict(translation_units=inputs))+'\n')
        versions.append(manifest if 'translation_units' in config else target)
    if len(versions) < 5:
        raise ValueError('two initial and at least three appended source versions required')
    units = out/'units/units.json.gz'
    extra_symbols=None
    if a.native_imports:
        from runtime.native.native_imports import extra_symbols as imported_symbols
        extra_symbols=w/'imports.symvers'
        imported_symbols(a.native_imports,a.image.resolve().parents[3]/'vmlinux.symvers',extra_symbols)

    def compile_versions(name, inputs, expected_failure=None):
        directory = w/name
        command = [*rt, 'native-build', '--build', build, '--source-tree', source,
            '--units', units, '--functions', changed,
            '--extractor', a.extractor.resolve(), '--pahole', a.pahole.resolve(),
            '--module', name, '--out', directory]
        if 'translation_units' not in config:
            command += ['--recipe', recipe]
        if a.native_ir:
            command += ['--native-ir',a.native_ir.resolve()]
        if a.native_imports:
            command += ['--imports',a.native_imports.resolve(),'--extra-symbols',extra_symbols]
        for version in inputs:
            command += ['--version' if 'translation_units' in config else '--source', version]
        run('build-'+name, command, expected_failure)
        if expected_failure and ((directory/(name+'.ko')).exists() or (directory/'functions.tsv').exists()):
            raise AssertionError('refused source generation produced a loadable manifest')
        return directory

    if config.get('build_refusals'):
        first = json.loads(versions[0].read_text())['translation_units']
        for name, inputs, reason in [('rt_missing_unit', first[:-1], 'incomplete native generation'),
                                     ('rt_duplicate_unit', first+[first[0]], 'duplicate source definition')]:
            manifest = w/(name+'.json')
            manifest.write_text(json.dumps(dict(translation_units=inputs))+'\n')
            compile_versions(name, [manifest], reason)

    initial = compile_versions('rt_linux_unit', versions[:2])
    files = ['--file', 'unit-workload='+str(w/'unit-workload'),
             '--file', 'rt_unit_probe.ko='+str(probe/'rt_unit_probe.ko')]
    if config.get('baseline_reference'):
        reference = w/'native-reference.csv'
        reference.write_bytes(gzip.decompress((out/'native/native-source/native-source.csv.gz').read_bytes()))
        files += ['--file', 'native-reference.csv='+str(reference)]
    if a.native_imports:
        (w/'native-imports.tsv').write_text(''.join((row['function'] if 'function' in row else row['variable'])+' '+row['alias']+'\n'
            for row in json.loads(a.native_imports.read_text())['imports']))
        files += ['--file','native-imports.tsv='+str(w/'native-imports.tsv')]
    if config.get('linked_probe_symbols'):
        (w/'linked-probe-symbols').write_text(''.join(parameter+' '+symbol+'\n'
            for parameter,symbol in config['linked_probe_symbols'].items()))
        files += ['--file','probe-symbols='+str(w/'linked-probe-symbols')]
    elif config.get('probe_symbols'):
        files += ['--file', 'probe-symbols='+str(w/'probe-symbols')]
    generations = []
    for index, version in enumerate(versions[2:], 3):
        name = 'rt_linux_unit_'+str(index)
        directory = compile_versions(name, [version])
        manifest = name+'.tsv'
        generations.append('/'+name+'.ko /'+manifest+'\n')
        files += ['--file', name+'.ko='+str(directory/(name+'.ko')),
                  '--file', manifest+'='+str(directory/'functions.tsv')]
    (w/'generations.tsv').write_text(''.join(generations))
    run('source-kvm', [*rt, 'native-link', '--mode', 'native-comparison',
        '--units', units, '--functions', changed, '--manifest', initial/'functions.tsv',
        '--initial-module', initial/'rt_linux_unit.ko', '--generations', w/'generations.tsv',
        '--sdk', ROOT/'kernel', '--libbpf', a.libbpf.resolve(), '--image', a.image.resolve(),
        '--controller-source', controller,
        '--work', w/'run', '--out', out/'run', '--workload', fixtures/'unit_workload.sh',
        '--rounds', str(config['rounds']), '--timeout-seconds',
        str(config.get('timeout_seconds',180)), *files])
    if a.csv:
        from runtime.native.native_report import linux_units_report
        linux_units_report(out/'run', a.csv, oracle=config.get('oracle', 'lcm'),constant=config.get('constant'))


if __name__ == '__main__':
    main()
