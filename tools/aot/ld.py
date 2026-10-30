#!/usr/bin/env python3
"""Kbuild LD wrapper: replace sections before the existing objtool invocation.

The relocatable vmlinux.o link imports compiled bodies. Final native links also
place unmatched allocated inputs inside Linux's existing memory ranges. Kbuild
still supplies the linker, layout, kallsyms, BTF and boot compression.
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.aot.link import link
from tools.aot.native_sections import link_arguments
from tools.aot.btf import required_ids, resolve, record_sizes
from tools.kvm_guest import wait_for_guest_memory


def main():
    args = sys.argv[1:]
    real_ld = os.environ.get('AOTLINK_LD', 'ld.lld-18')
    output = args[args.index('-o')+1] if '-o' in args else None
    if output and (output.startswith(('.tmp_vmlinux', 'vmlinux'))):
        wait_for_guest_memory()
    selected = output == 'vmlinux.o' and '-r' in args
    config = json.loads(Path(os.environ['AOTLINK_CONFIG']).read_text()) if selected else {}
    if not config.get('reuse_native'):
        with tempfile.TemporaryDirectory(prefix='aot-native-link-', dir='/var/tmp') as temporary:
            result = subprocess.run([real_ld,
                *(['--load-pass-plugin='+config['lto_pass']] if config.get('lto_pass') else []),
                *(['--save-temps'] if config.get('native_ir') else []),
                *link_arguments(args, temporary)])
        if result.returncode:
            return result.returncode
    if not selected:
        return 0
    native = Path(config['native_object'])
    native.parent.mkdir(parents=True, exist_ok=True)
    if not config.get('reuse_native'):
        shutil.copyfile(output, native)
        if config.get('native_ir'):
            # Retain the actual configured, optimized native input for
            # compiler classes affected by source/layout drift. LLVM emits
            # this after the final LTO callbacks, before machine lowering.
            candidates = list(Path('.').glob(output+'.*.opt.bc'))
            if len(candidates) != 1:
                raise ValueError('Native LTO did not produce its optimized IR')
            shutil.copyfile(candidates[0], config['native_ir'])
            # The configured source and pre-objtool native object are now
            # retained. LLVM's other saved stages and machine temporary are
            # reproducible scratch, not inputs to later image links.
            for stage in Path('.').glob(output+'.*.bc'):
                stage.unlink()
            Path(output+'.lto.o').unlink(missing_ok=True)
    if config.get('capture_native'):
        return 0
    entries = json.loads(Path(config['manifest']).read_text()) if config.get('manifest') else None
    names = required_ids(entries)
    ids = resolve(config.get('btf_ids_tool'), config.get('btf_image'), names)
    widths = record_sizes(config['btf_ids_tool'], config['btf_image']) if entries else None
    counts = link(native, output, config['tiers_csv'], census=config.get('census_csv'),
                  replacements=entries, btf_ids=ids, record_sizes=widths, decoder=config.get('x86_decoder'))
    if ids:
        counts['btf_ids'] = ids
    Path(config['counts_json']).write_text(json.dumps(counts, indent=2)+'\n')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
