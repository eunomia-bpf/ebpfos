"""Call compiler regression helpers from lit, with explicit test inputs."""
import contextlib
import argparse
import json
import os
from pathlib import Path
import runpy
import resource
import shutil
import sys
import tempfile

from tests.toolchain import ROOT, build, kernel_build


def artifact(specification, work):
    source = specification['source']
    options = dict(plugin=specification.get('plugin', False))
    for name in ('companions','defines'):
        if name in specification:options[name]=tuple(specification[name])
    if source == 'plan/asm_file_batch.cpp' and options['plugin']:
        options['defines'] = ('EBPFOS_ASM_BATCH_PLUGIN',)
    if source in ('discovery/discover.cpp', 'component_link/link.cpp', 'btf/field_ownership.cpp',
                  'btf/btf_versions.cpp'):
        options['companions'] = ('btf/btf_model.cpp',)
    return build(source, directory=work, **options)


@contextlib.contextmanager
def case_directory():
    work = Path(tempfile.mkdtemp(prefix='orgt-lit-case-', dir='/var/tmp'))
    try:
        yield work
    except BaseException:
        print('Failed test artifacts: ' + str(work), file=sys.stderr)
        raise
    else:
        shutil.rmtree(work)


def configured(path, *, configuration=None, runtime_tree=None):
    cases = json.loads((ROOT / 'tests/compiler/cases.json').read_text())
    case = next(row for row in cases if row['path'] == path)
    overrides = json.loads(Path(configuration).read_text()) if configuration else {}
    with case_directory() as work:
        if path in overrides:
            arguments = list(overrides[path])
            for option in case['required']:
                if option['dest'] in ('out', 'work', 'output') and option['options'] and not any(
                        name in arguments for name in option['options']):
                    arguments += [option['options'][0], str(work / option['dest'])]
        else:
            if case['external'] or case['unknown']:
                raise ValueError('compiler inputs required: ' + path + ': ' +
                                 ', '.join(case['external'] + case['unknown']))
            arguments = []
            for option in case['required']:
                spec = case['args'][option['dest']]
                if 'temporary' in spec:
                    value = work / spec['temporary']
                elif 'kernel_build' in spec:
                    value = kernel_build(runtime_tree) / spec['kernel_build']
                elif 'bundle' in spec:
                    value = work / 'tools'
                    value.mkdir(exist_ok=True)
                    for name, tool in spec['bundle'].items():
                        (value / name).symlink_to(artifact(tool, work))
                else:
                    value = artifact(spec, work)
                if option['options']:
                    arguments.append(option['options'][0])
                arguments.append(str(value))
        run(path, arguments)


def helper_command(arguments):
    """Run another registered helper through the lit adapter, preserving its process."""
    arguments = list(map(str, arguments))
    if (len(arguments) > 1 and Path(arguments[0]).name.startswith('python')
            and Path(arguments[1]).name.startswith('test')
            and Path(arguments[1]).suffix == '.py'):
        path = Path(arguments[1]).resolve().relative_to(ROOT)
        return [sys.executable, '-c',
                'import sys; from tests.compiler.run_case import run; run(sys.argv[1], sys.argv[2:])',
                str(path), *arguments[2:]]
    return arguments


def run(path, arguments=()):
    source = ROOT / path
    sys.path.insert(0, str(source.parent))
    previous = sys.argv
    sys.argv = [str(source), *map(str, arguments)]
    os.environ['TMPDIR'] = '/var/tmp'
    tempfile.tempdir = '/var/tmp'
    os.chdir(ROOT)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    try:
        module = runpy.run_path(str(source))
        result = module['main']()
        assert result in (None, 0), result
    finally:
        sys.argv = previous
    print('PASS: ' + path)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, help='JSON mapping helper paths to complete argument lists')
    parser.add_argument('--runtime-tree', type=Path)
    parser.add_argument('case', help='registered compiler helper path')
    args = parser.parse_args(argv)
    configured(args.case, configuration=args.config, runtime_tree=args.runtime_tree)


if __name__ == '__main__':
    main()
