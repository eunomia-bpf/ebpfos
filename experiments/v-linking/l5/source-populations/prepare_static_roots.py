"""Prepare the source-derived static-population epoch KVM control."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess

from runtime.link.layout_users import discover, publication
from runtime.native.native_build import compiler_command
from tests.toolchain import build

ROOT = Path(__file__).resolve().parents[4]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['inputs', 'source', 'kernel_build', 'image', 'sdk', 'loader']:
        parser.add_argument('--'+name.replace('_', '-'), type=Path, required=True)
    args = parser.parse_args()
    inputs=args.inputs.resolve();inputs.mkdir(parents=True, exist_ok=True)
    work=inputs/'build';work.mkdir(exist_ok=True)
    module=work/'module';module.mkdir(exist_ok=True)
    def run(command, **options):
        return subprocess.run(list(map(str, command)), check=True, **options)
    memory=subprocess.check_output(['free', '-g'], text=True)
    if int(memory.splitlines()[1].split()[-1]) < 6:
        raise RuntimeError('less than 6 GB available before module preparation')
    (inputs/'memory.txt').write_text(memory)
    for name in ['type_user_layout.h', 'type_user_fixture.c', 'type_user_functions.c', 'type_user_storage.c']:
        shutil.copy2(ROOT/'runtime/tests'/name, module/name)
    for name in ['epoch_snapshot.h', 'epoch_population.h', 'epoch_capture.h', 'static_population.h']:
        shutil.copy2(ROOT/'runtime/link'/name, module/name)
    (module/'original.c').write_text('#include "type_user_functions.c"\n')
    functions=['rt_users_read', 'rt_users_add', 'rt_users_offset']
    for suffix, mode in [('v1', False), ('v2', True)]:
        (module/(suffix+'.c')).write_text(('' if not mode else '#define RT_LAYOUT_NEW 1\n')+
            ''.join('#define '+name+' '+name+'_'+suffix+'\n' for name in functions)+
            '#include "type_user_functions.c"\n'+(ROOT/'runtime/tests/type_user_offset.c').read_text())
    shutil.copy2(ROOT/'runtime/tests/type_user_offset.c', module/'offset.c')
    (module/'Makefile').write_text('obj-m += type_user_fixture.o\n'
        'type_user_fixture-y := wrapper.o original.o offset.o storage.o v1.o v2.o forward.o reverse.o\n'
        'ccflags-y += -fno-lto -DRT_USERS_SOURCE_POPULATIONS=1\n'
        '$(obj)/storage.o: $(src)/roots.bc\n\t$(CC) $(KBUILD_CFLAGS) -c $< -o $@\n'
        '$(obj)/forward.o: $(src)/forward.bc\n\t$(CC) $(KBUILD_CFLAGS) -c $< -o $@\n'
        '$(obj)/reverse.o: $(src)/reverse.bc\n\t$(CC) $(KBUILD_CFLAGS) -c $< -o $@\n')
    (module/'wrapper.c').write_text('#include "type_user_fixture.c"\n')
    make=['make', '-s', '-C', args.source.resolve(), 'O='+str(args.kernel_build.resolve()),
          'M='+str(module), 'LLVM=-18', 'RESOLVE_BTFIDS_FLAGS=',
          'LD=ld.lld-18 --threads=1', 'PAHOLE=/workspaces/v-inputs/l2-bindings/pahole', '-j2']
    run([*make, 'type_user_storage.o', 'original.o', 'offset.o', 'v1.o', 'v2.o'])
    plugin=build('migrate/layout_users.cpp', plugin=True)
    command=compiler_command(module/'.type_user_storage.o.cmd')
    original=module/'storage-source.bc'
    run([*command, '-g', '-emit-llvm', '-c', module/'type_user_storage.c', '-o', original], cwd=args.kernel_build)
    discover(module/'type_user_storage.c', command[1:], compiler=command[0], plugin=plugin,
             out=inputs/'populations.json', cwd=args.kernel_build)
    run([build('migrate/static_roots.cpp'), original, inputs/'populations.json', module/'roots.bc', inputs/'roots.json'])
    report=json.loads((inputs/'roots.json').read_text())
    if report['obligations']:
        raise RuntimeError('the focused static population has unresolved storage')
    # Conversion policies are the inherited representation-change control.
    # This test replaces its hand-written enumeration, not that policy.
    version=build('migrate/version_pass.cpp')
    pahole=Path('/workspaces/canonical/20261006-2d3e88d9f/native-encoder/pahole')
    for label in ['v1', 'v2']:
        shutil.copy2(module/(label+'.o'), inputs/(label+'.o'))
        run([pahole, '-J', inputs/(label+'.o')])
    result=run([version, '--old-btf', inputs/'v1.o', '--new-btf', inputs/'v2.o',
        '--old-type', 'rt_layout', '--new-type', 'rt_layout', '--elf', inputs/'v1.o',
        '--out', inputs/'migration.h', '--llvm-out', module/'forward.bc',
        '--reverse-llvm-out', module/'reverse.bc', '--field-widen', 'a', '--field-widen', 'b',
        '--field-remove', 'spare', '--reverse-field-default', 'spare=0'], capture_output=True, text=True)
    (inputs/'layout.json').write_text(result.stdout)
    run([*make, 'modules'])
    shutil.copy2(module/'type_user_fixture.ko', inputs/'fixture.ko')
    # The existing controller and component programs exercise exactly the same
    # transaction; no alternate journal or execution path is introduced.
    inherited=Path('/workspaces/v-inputs/l5-users')
    for path in inherited.glob('*.o'):
        if path.name.startswith(('rt_users_', 'forward-', 'reverse-', 'wrong')):
            shutil.copy2(path, inputs/path.name)
    for name in ['epoch-plan.json', 'catalog.json']:
        shutil.copy2(inherited/name, inputs/name)
    loader=args.loader.resolve()
    run(['clang-18', '-O2', '-static', '-Wall', '-Wextra', '-Werror', '-I'+str(args.sdk.resolve()/'include'),
        ROOT/'runtime/tests/type_user_check.c', loader/'runtime/link/entry_bpf.c',
        loader/'runtime/link/component_version.c', args.sdk.resolve()/'libbpf.a',
        '-lelf', '-lz', '-lzstd', '-lpthread', '-o', inputs/'controller'])
    (inputs/'config.json').write_text(json.dumps(dict(image=str(args.image.resolve()),
        compiler=subprocess.check_output(['clang-18', '--version'], text=True).splitlines()[0],
        populations=report, source='runtime/tests/type_user_storage.c',
        scope='source-derived static enumeration and existing layout epoch; representation policy and user plan are inherited controls'), indent=2)+'\n')


if __name__=='__main__':
    main()
