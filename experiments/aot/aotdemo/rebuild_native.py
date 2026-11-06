"""Refresh per-scope Native and selected Source inputs through the shared stores."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools import toolchain
from tools.aot.rung import shared_native
from tools.eval.whole_image.rebuild_snapshot import kernel_source


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('config', 'inputs', 'raw'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--jobs', type=int, default=2)
    parser.add_argument('--functions', nargs='+', help='prepare only these original Source bodies for the function check')
    args = parser.parse_args()
    pin = subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD:kernel'], text=True).strip()
    tree = subprocess.check_output(['git', '-C', str(ROOT/'kernel'), 'rev-parse', pin+'^{tree}'], text=True).strip()
    source = kernel_source(ROOT/'kernel', tree)
    encoder = toolchain.path('pahole')
    os.environ['PAHOLE_BINARY'] = str(encoder)
    inputs, raw = args.inputs.resolve(), args.raw.resolve()
    inputs.mkdir(parents=True, exist_ok=True)
    raw.mkdir(parents=True, exist_ok=True)
    config, work = shared_native(source, inputs, raw, [args.config.resolve()],
        {'kernel': {'tree': tree}}, encoder, args.jobs,
        encoder_command=ROOT/'scripts/pahole-globals.sh')
    if args.functions:
        from tools.aot.rung import prepare_tools
        from tools.componentizer.whole_kernel.compile_source import compile_source
        from tools.aot.census import prepare
        compiler = prepare_tools(inputs, raw/'source-tools', args.jobs, work=work)
        compilation = inputs/'source-compiled'
        compile_source(json.loads((inputs/'source-modules.json').read_text()),
            compiler, inputs/'native.vmlinux', compilation, jobs=args.jobs,
            extract_options=['--select-function='+','.join(args.functions)])
        prepare(compilation, inputs/'native.o', inputs/'source-prepared',
            compiler/'census-unit', compiler/'bpf-codegen', jobs=args.jobs,
            selection=set(args.functions))
    print(json.dumps(dict(kernel=pin, config=str(config), work=str(work))))


if __name__ == '__main__':
    main()
