"""Run the Linux arithmetic inline-unit integration check through RT."""
import argparse
import gzip
import json
import subprocess
import sys
from pathlib import Path
from runtime.pipeline import ROOT


def main(arguments=None):
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['config', 'kernel-build', 'kernel-source', 'unit-ir', 'image',
                 'reader', 'extractor', 'libbpf', 'pahole', 'work', 'out']:
        p.add_argument('--'+name, type=Path, required=True)
    p.add_argument('--csv', type=Path)
    a = p.parse_args(arguments)
    config = json.loads(a.config.read_text())
    w, out = a.work.resolve(), a.out.resolve()
    w.mkdir(parents=True, exist_ok=True); out.mkdir(parents=True, exist_ok=True)
    build, source = a.kernel_build.resolve(), a.kernel_source.resolve()

    def run(label, command):
        command = list(map(str, command))
        q = subprocess.run(command, capture_output=True)
        (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(
            argv=command, rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr))
        print(label, q.returncode, flush=True)
        if q.returncode:
            raise RuntimeError(label+': '+q.stderr.decode(errors='replace')[-2500:])

    rt = [sys.executable, ROOT/'tools/rt.py']
    controller = w/'controller-source.cpp'
    controller.write_bytes(subprocess.check_output(['git', '-C', ROOT,
        'show', 'HEAD:runtime/host/native_link.cpp']))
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
    (probe/'Makefile').write_text('obj-m += rt_unit_probe.o\nrt_unit_probe-y := probe.o\n')
    run('probe-module', ['make', '-s', '-C', source, 'O='+str(build), 'LLVM=-18',
        'PAHOLE='+str(a.pahole.resolve()), 'M='+str(probe), 'modules'])
    run('workload', ['cc', '-static', '-O2', fixtures/config.get('workload_source', 'unit_workload.c'), '-o', w/'unit-workload'])
    from runtime.pipeline import guest
    baseline_files = {'rt_unit_probe.ko': probe/'rt_unit_probe.ko',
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
    original = (source/config['translation_unit']).read_text()
    if original.count(config['before']) != 1:
        raise ValueError('source edit must select one original expression')
    versions = []
    for value in config['values']:
        directory = w/('source'+str(value)); directory.mkdir(exist_ok=True)
        target = directory/Path(config['translation_unit']).name
        target.write_text(original.replace(config['before'], config['after'].format(value=value), 1))
        versions.append(target)
    if len(versions) < 5:
        raise ValueError('two initial and at least three appended source versions required')
    units = out/'units/units.json.gz'
    recipe = build/str(Path(config['translation_unit']).with_name('.'+Path(config['translation_unit']).stem+'.o.cmd'))

    def compile_versions(name, inputs):
        directory = w/name
        command = [*rt, 'native-build', '--build', build, '--source-tree', source,
            '--recipe', recipe, '--units', units, '--functions', changed,
            '--extractor', a.extractor.resolve(), '--pahole', a.pahole.resolve(),
            '--module', name, '--out', directory]
        for version in inputs:
            command += ['--source', version]
        run('build-'+name, command)
        return directory

    initial = compile_versions('rt_linux_unit', versions[:2])
    files = ['--file', 'unit-workload='+str(w/'unit-workload'),
             '--file', 'rt_unit_probe.ko='+str(probe/'rt_unit_probe.ko')]
    if config.get('probe_symbols'):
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
        from runtime.native_report import linux_units_report
        linux_units_report(out/'run', a.csv, oracle=config.get('oracle', 'lcm'))


if __name__ == '__main__':
    main()
