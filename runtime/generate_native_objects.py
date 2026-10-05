#!/usr/bin/env python3
"""Emit typed native object accessors after checking the matching image's BTF.

The LLVM pass supplies aggregate names and sizes. Native linkage and BTF are
checked here; the kernel linker resolves the actual object, never a copied
initializer or a baked address. This grants reads, not owned-field writes.
"""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] /
                       'tools/componentizer/function_route'))
from generate import parse_btf


def generate(bindings, types, symbols):
    kernel = ['/* Generated typed native object bindings. */',
              '#include <linux/bpf.h>', '#include <linux/btf_ids.h>',
              '#include <linux/init.h>', '#include <linux/module.h>',
              '__bpf_kfunc_start_defs();']
    bpf = ['#include "vmlinux.h"']
    for binding in bindings:
        symbol, kind, name, size, helper = (binding[key] for key in
            ('symbol', 'kind', 'type', 'size', 'helper'))
        if (kind not in ('struct', 'union') or
                any(not re.fullmatch(r'[A-Za-z_]\w*', value)
                    for value in (symbol, name, helper)) or
                helper != 'bpf_ebpfos_function_global_' + symbol):
            raise ValueError('invalid native object binding')
        matches = [t for t in types.values() if t[0] == kind.upper() and t[1] == name]
        # The same C type can have multiple BTF IDs (e.g. type tags).
        # No numeric ID is invented here: the kernel compiler emits the
        # accessor's real return type, and the verifier checks its field reads.
        if not matches or any(int(re.search(r'size=(\d+)', t[2])[1]) != size
                              for t in matches):
            raise ValueError(f'{symbol}: native BTF aggregate layout does not match IR')
        if symbols.get(symbol) not in ('B', 'D', 'R', 'S', 'G'):
            raise ValueError(f'{symbol}: object is not externally linked in matching image')
        ctype = f'{kind} {name}'
        kernel += [f'extern {ctype} {symbol};',
                   f'__bpf_kfunc const {ctype} *{helper}(void)',
                   '{', f'\treturn &{symbol};', '}']
        bpf += [f'extern const {ctype} *{helper}(void)',
                '    __attribute__((section(".ksyms")));',
                # Keep the declaration and its BTF while LLVM links source IR.
                f'const {ctype} *ebpfos_native_ref_{symbol}(void) {{ return {helper}(); }}']
    kernel += ['__bpf_kfunc_end_defs();', 'BTF_KFUNCS_START(ebpfos_native_object_ids)']
    kernel += [f'BTF_ID_FLAGS(func, {b["helper"]})' for b in bindings]
    kernel += ['BTF_KFUNCS_END(ebpfos_native_object_ids)',
               'static int ebpfos_native_object_filter(const struct bpf_prog *prog, u32 id)',
               '{', '\tif (!btf_id_set8_contains(&ebpfos_native_object_ids, id)) return 0;',
               '\treturn !prog || !prog->aux || !prog->aux->ebpfos_component ||',
               '\t       prog->type != BPF_PROG_TYPE_RAW_TRACEPOINT || prog->sleepable;', '}',
               'static const struct btf_kfunc_id_set ebpfos_native_object_set = {',
               '\t.owner = THIS_MODULE, .set = &ebpfos_native_object_ids,',
               '\t.filter = ebpfos_native_object_filter,', '};',
               'static int __init ebpfos_native_object_init(void)', '{',
               '\treturn register_btf_kfunc_id_set(BPF_PROG_TYPE_RAW_TRACEPOINT,',
               '\t                                  &ebpfos_native_object_set);', '}',
               'late_initcall(ebpfos_native_object_init);']
    return '\n'.join(kernel) + '\n', '\n'.join(bpf) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('bindings', 'vmlinux', 'system-map', 'kernel-output', 'bpf-output'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--bpftool', default='bpftool')
    args = parser.parse_args()
    types = parse_btf(subprocess.check_output(
        [args.bpftool, 'btf', 'dump', 'file', str(args.vmlinux), 'format', 'raw'], text=True))
    symbols = {name: kind for _, kind, name in
               (line.split() for line in args.system_map.read_text().splitlines())}
    kernel, bpf = generate(json.loads(args.bindings.read_text()), types, symbols)
    args.kernel_output.write_text(kernel)
    args.bpf_output.write_text(bpf)


if __name__ == '__main__':
    main()
