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
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.aot.link import link
from tools.aot.native_sections import link_arguments
from tools.aot.btf import required_ids, resolve, record_sizes


def main():
    args = sys.argv[1:]
    output = args[args.index('-o')+1] if '-o' in args else None
    selected = output == 'vmlinux.o' and '-r' in args
    config = json.loads(Path(os.environ['AOTLINK_CONFIG']).read_text()) if selected else {}
    # The link writes one fixed name per LTO stage; a file older than this
    # invocation belongs to the previous link, so the stages updated since
    # the link started are exactly this one's.
    since = time.time_ns()
    if not config.get('reuse_native'):
        with tempfile.TemporaryDirectory(prefix='aot-native-link-', dir='/var/tmp') as temporary:
            result = subprocess.run(['ld.lld-18',
                *(['--load-pass-plugin='+config['lto_pass']] if config.get('lto_pass') else []),
                *(['--save-temps', '--opt-remarks-passes', 'inline',
                   '--opt-remarks-filename', str(Path(config['native_ir']).with_suffix('.opt.yaml'))]
                  if config.get('native_ir') else []),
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
            # Keep every stage where the linker wrote it: they are build
            # outputs, and the next link overwrites them in place.
            def stage(suffix):
                produced = [path for path in Path('.').glob(output+'.*.'+suffix)
                            if path.stat().st_mtime_ns >= since]
                if len(produced) != 1:
                    raise ValueError('Native LTO did not produce its '+suffix+' input')
                return produced[0]
            shutil.copyfile(stage('opt.bc'), config['native_ir'])
            shutil.copyfile(stage('preopt.bc'),
                             Path(config['native_ir']).with_suffix('.preopt.bc'))
    if config.get('capture_native'):
        return 0
    entries = json.loads(Path(config['manifest']).read_text()) if config.get('manifest') else None
    loaded_inputs = {}
    names = required_ids(entries, loaded_inputs=loaded_inputs)
    ids = resolve(config.get('btf_ids_tool'), config.get('btf_image'), names)
    widths = record_sizes(config['btf_ids_tool'], config['btf_image']) if entries else None
    counts = link(native, output, config['tiers_csv'], census=config.get('census_csv'),
                  replacements=entries, btf_ids=ids, record_sizes=widths, decoder=config.get('x86_decoder'), loaded_inputs=loaded_inputs)
    if ids:
        counts['btf_ids'] = ids
    Path(config['counts_json']).write_text(json.dumps(counts, indent=2)+'\n')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
