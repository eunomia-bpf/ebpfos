"""Prepare and exercise BTF publication in the persistent configuration tree."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools import toolchain
from tools.aot.elf import ELF
from tools.componentizer.native_set.compile_original_unit import frontend_command
from tools.componentizer.whole_kernel.compile_source import compile_source
from runtime.link.components import Components
from runtime.link.image_source import compile_components
from runtime.link.pipeline import run
from runtime.native.native_build import additional_symbols
from tools.kvm_guest import write_case_arguments


def check(out, native):
    # Only the constant-result member and its holders change; the sibling
    # method retains its native value throughout this transaction.
    (out/'selected-values.json').write_text(json.dumps([337, 49])+chr(10))
    raw = out/'kvm'/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    case = 'runtime/tests/test_generated_operations_kvm.py::test_generated_operations[constant_results]'
    config = write_case_arguments(raw/'guest-config.json', case,
        ['--inputs', str(out), '--pahole', str(ROOT/'scripts/pahole-globals.sh')])
    return subprocess.call([sys.executable, '-m', 'pytest', '--guest',
        '--kernel-image='+str(native/'native.bzImage'), '--guest-results='+str(raw),
        '--guest-config='+str(config), '--junitxml='+str(raw/'junit.xml'), '-q', case],
        cwd=ROOT)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree', type=Path, required=True,
                        help='persistent configuration tree; update Native in place with make')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--jobs', type=int, default=2)
    parser.add_argument('--check-only', action='store_true')
    parser.add_argument('--check', action='store_true', help='run the KVM function check after preparation')
    parser.add_argument('--fragment', type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    tree = args.tree.resolve()
    if not args.check_only:
        # Retained-input checks do not use the retired preparation interface.
        # Resolve the legacy dependency before any build-side operation.
        from tools.aot.rung import prepare_tools
        make = ['make', '-f', 'tools/aot/tree.mk', 'T='+str(tree),
                'JOBS='+str(args.jobs)]
        run(out, 'native-sync', [*make, 'sync'])
        if args.fragment:
            run(out, 'native-config', [tree/'kernel/scripts/kconfig/merge_config.sh',
                '-m', '-O', tree, tree/'kernel.config', args.fragment.resolve()])
            shutil.copy2(tree/'.config', tree/'kernel.config')
        run(out, 'native-build', [*make, 'native'])
        state = dict(kernel=dict(tree=subprocess.check_output(
            ['git', '-C', ROOT/'kernel', 'rev-parse', 'HEAD'], text=True).strip()),
            encoder=str(tree/'pahole'))
        sdk = dict(work=str(tree/'build'), products=str(tree/'inputs'))
    else:
        saved = json.loads((out/'producer.json').read_text())
        state, sdk = saved['state'], saved['sdk']
    source = tree/'kernel'
    state['source'] = str(source)
    build = Path(sdk['work'])
    native = Path(sdk['products'])
    encoder = Path(state['encoder'])
    library = toolchain.path('libbpf')
    run(out, 'controller', ['clang-18', '-O2', '-static', '-pthread',
        '-I'+str(ROOT/'kernel/tools/lib'), '-I'+str(library.parent.parent/'uapi'),
        '-I'+str(source/'include/uapi'),
        ROOT/'runtime/tests/generated_operations_check.c',
        ROOT/'tools/componentizer/idioms/field_authority.c',
        ROOT/'tools/componentizer/idioms/field_authority_load.c',
        ROOT/'runtime/link/component_version.c', ROOT/'runtime/link/entry_bpf.c',
        ROOT/'runtime/link/kernel_rule.c', ROOT/'runtime/link/cgroup_rule.c',
        library, '-lelf', '-lz', '-lzstd', '-o', out/'controller'])
    if args.check_only:
        return check(out, native)
    producer = out/'producer.json'
    producer.write_text(json.dumps(dict(state=state, sdk=sdk), indent=2)+chr(10))
    pin = Path('/workspaces/store/pins/function-btf-publication.json')
    pin.parent.mkdir(parents=True, exist_ok=True)
    pin.unlink(missing_ok=True)
    pin.symlink_to(producer)
    module = out/'module'
    module.mkdir(exist_ok=True)
    (module/'operations_entry_body.c').write_bytes((ROOT/'runtime/tests/operations_entry_fixture.c').read_bytes())
    (module/'Makefile').write_text(chr(10).join([
        'obj-m := operations_entry_fixture.o',
        'operations_entry_fixture-y := operations_entry_body.o',
        'ccflags-y += -DV_OPS_CONSTANT_RESULT -DV_OPS_NO_OWNER -DV_OPS_FUNCTION_VIEW_TEST', '']))
    shutil.copyfile(module/'Makefile', out/'Makefile')
    release = (build/'include/generated/utsrelease.h').read_text().split('"')[1]
    make = ['make', '-C', source, 'O='+str(build), 'LLVM=-18',
            'KERNELRELEASE='+release, 'PAHOLE='+str(ROOT/'scripts/pahole-globals.sh')]
    run(out, 'module-prepare', [*make, 'modules_prepare'],
        environment=dict(PAHOLE_BINARY=str(encoder)))
    additional = additional_symbols(build/'vmlinux.symvers',
                                    build/'Module.symvers', module/'sdk.symvers')
    run(out, 'module', [*make, 'M='+str(module),
        'KBUILD_EXTRA_SYMBOLS='+str(additional),
        'KCFLAGS=-I'+str(source/'kernel/ebpfos')+
        ' -save-temps=obj -fsave-optimization-record -foptimization-record-passes=inline', 'modules'],
        environment=dict(PAHOLE_BINARY=str(encoder)))
    shutil.copyfile(module/'operations_entry_fixture.ko', out/'fixture.ko')
    original, selected = out/'original.bc', out/'selected.bc'
    optimizer_input = out/'original.preopt.bc'
    command = '.operations_entry_body.o.cmd'
    run(out, 'original-input', [*frontend_command(module, command, optimizer_input),
        '-Xclang', '-disable-llvm-passes'], cwd=module)
    run(out, 'original-source', frontend_command(module, command, original), cwd=module)
    run(out, 'selected-source', [*frontend_command(module, command, selected),
                                '-DV_OPS_SELECTED_SOURCE'], cwd=module)
    # Discovery reads a linked model; the actual provider loaded by KVM is
    # the untouched Kbuild module. Bindings retain names and provider offsets.
    model = out/'native.elf'
    run(out, 'native-model', ['ld.lld-18', '--unresolved-symbols=ignore-all',
        '--emit-relocs', '-e', '0', '-Ttext=0xffffffffc0000000',
        out/'fixture.ko', '-o', model])
    # lld localizes hidden globals in the executable analysis model. Preserve
    # the actual provider's public/weak ABI, leaving its private symbols local.
    provider = ELF(out/'fixture.ko', load_data=False)
    public, weak = [], []
    for symbol, section in zip(provider.symbols, provider.symbol_sections):
        binding = symbol[1] >> 4
        name = provider.symbol_name(symbol)
        if section and binding in (1, 2) and name:
            public.append('--globalize-symbol='+name)
            if binding == 2:
                weak.append('--weaken-symbol='+name)
    run(out, 'model-symbols', ['llvm-objcopy-18', *public, *weak, model])
    # The linked discovery model has independent type IDs; KVM keeps the
    # original module with Kbuild's split BTF against this Native kernel.
    run(out, 'model-btf-reset', ['llvm-objcopy-18',
        '--remove-section=.BTF', '--remove-section=.BTF.base', model])
    run(out, 'model-btf', [ROOT/'scripts/pahole-globals.sh', '-J', model])
    # A single rebuilt provider supplies the model and every publication offset.
    # check-only uses that same provider rather than making another module.
    reader = toolchain.path('link-units')
    # This transaction publishes the complete text/table holders. Narrow
    # per-view caller planning would absorb the text entry into its ops table.
    catalog = Components.discover(original, model, work=out/'discovery',
        reader=reader, task_view=True,
        remarks=['--inline-input', module/'operations_entry_body.opt.yaml', optimizer_input])
    catalog.write(out/'catalog.json')
    compiler = prepare_tools(out, out/'tools', args.jobs, work=build)
    selected_components = [c for c in catalog.list()
        if 'v_ops_constant_result' in c['members']+c.get('source_functions', [])]
    members = sorted({m for c in selected_components for m in c['members']})
    compile_source(selected, compiler, model, out/'compiled', jobs=args.jobs,
                   extract_options=['--select-function='+','.join(members)])
    compile_components(catalog, None, out/'image', units=out/'compiled/compilation.json',
        linker=compiler/'linker', driver=compiler/'driver',
        packager=toolchain.path('native-component'), codegen=compiler/'bpf-codegen',
        native_image=model, image_btf=model, jobs=args.jobs,
        changed_members=['v_ops_constant_result'],
        environment={'EBPFOS_TYPE_BTF':str(model)})
    print(json.dumps(dict(inputs=str(out), native=str(native/'native.bzImage'), sdk=str(build))))
    if args.check:
        return check(out, native)


if __name__ == '__main__':
    raise SystemExit(main())
