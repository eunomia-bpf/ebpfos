from tests.compiler.ir import assert_same_ir
from tests.compiler.run_case import case_directory
import shutil
from tests.toolchain import build
#!/usr/bin/env python3
"""Source-only record facts must uniquely match the native type graph."""
import argparse
import json
import os
from pathlib import Path
import tempfile

from tools.componentizer.tests.test_btf_types import ROOT, run
from tools.componentizer.tests.test_elf_types import sections

SOURCE = r'''
struct child { unsigned long value; struct child *next; };
struct root {
#ifdef WRONG_LAYOUT
    struct child *node; unsigned long padding;
#elif defined(OTHER_LAYOUT)
    unsigned long other; struct child *node;
#else
    unsigned long padding; struct child *node;
#endif
};
typedef struct root root_alias;
#ifdef ALIAS
#define RECORD root_alias
#else
#define RECORD struct root
#endif
#ifdef NATIVE
unsigned long NATIVE(struct root *p) { return p->node->value; }
unsigned long NATIVE_ALIAS(root_alias *p) { return p->node->value; }
#else
unsigned long source_only_record(RECORD *p) { return p->node->value; }
#endif
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    args = parser.parse_args()
    with case_directory() as directory:
        out = Path(directory)
        (out / 'source.c').write_text(SOURCE)
        flags = run('llvm-config', '--cxxflags', '--ldflags', '--libs',
                    'core', 'irreader', 'bitwriter').stdout.split()
        lib = ROOT / '.build/libbpf-syscall-probe/build'
        shutil.copy2(build('tests/test_btf_type_ir.cpp'), out / 'inspect')
        for name, defines in [('native', ['-DNATIVE=native_seed', '-DNATIVE_ALIAS=alias_seed']),
                              ('other', ['-DNATIVE=native_other', '-DNATIVE_ALIAS=alias_other', '-DOTHER_LAYOUT'])]:
            run('clang', '-O1', '-g', '-c', *defines, out / 'source.c',
                '-o', out / (name + '.o'))
        run('ld', '-r', out / 'native.o', out / 'other.o', '-o', out / 'duplicate.o')
        for name in ('native', 'duplicate'):
            run('pahole', '-J', out / (name + '.o'))
        reports = []
        for image in ('native', 'duplicate'):
            for wrong, alias in ((False, False), (True, False), (False, True), (True, True)):
                run('clang', '-O1', '-g', '-emit-llvm', '-c',
                    *(['-DWRONG_LAYOUT'] if wrong else []),
                    *(['-DALIAS'] if alias else []), out / 'source.c',
                    '-o', out / 'source.bc')
                env = {**os.environ, 'EBPFOS_TYPE_BTF': str(out / (image + '.o'))}
                report = json.loads(run('opt', '-load-pass-plugin=' + str(args.plugin.resolve()),
                    '-passes=ebpfos-btf-types,verify', out / 'source.bc',
                    '-o', out / 'typed.bc', env=env).stdout)
                try:
                    run(out / 'inspect', '--check-source-records', out / 'typed.bc',
                        'unmatched' if wrong else 'matched')
                except RuntimeError as error:
                    raise RuntimeError({'image': image, 'wrong_layout': wrong, 'alias': alias,
                                        **report}) from error
                second = json.loads(run('opt', '-load-pass-plugin=' + str(args.plugin.resolve()),
                    '-passes=ebpfos-btf-types,verify', out / 'typed.bc',
                    '-o', out / 'twice.bc', env=env).stdout)
                assert second['call_parameters'] == 0, second
                assert {k:v for k,v in report.items() if k!='call_parameters'} == {k:v for k,v in second.items() if k!='call_parameters'}, (report,second)
                assert assert_same_ir(out/'typed.bc', out/'twice.bc') is None
                for variant in ('source', 'typed', 'twice'):
                    run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                        out / (variant + '.bc'), '-o', out / (variant + '.o'))
                control = sections((out / 'source.o').read_bytes())[1]
                for variant in ('typed', 'twice'):
                    candidate = sections((out / (variant + '.o')).read_bytes())[1]
                    assert all(data == candidate[name][1] for name, (header, data)
                               in control.items() if header[2] & 4)
                reports.append({'image': image, 'wrong_layout': wrong, 'alias': alias, **report})
        print(json.dumps(reports))
        print('Same-size wrong layouts skipped; distinct native records matched by full recursive graph; executable bytes unchanged')
