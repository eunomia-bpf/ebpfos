"""Build one kernel bisect commit through the existing shared Native store."""
import argparse
import json
import os
from pathlib import Path
import subprocess

from tools import toolchain
from tools.aot.rung import ROOT, shared_native
from tools.eval.whole_image.rebuild_snapshot import kernel_source


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kernel-commit', required=True)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--jobs', type=int, default=16)
    args = parser.parse_args()
    repository = Path('/workspaces/repository/kernel')
    commit = subprocess.check_output(['git', '-C', str(repository), 'rev-parse',
                                     args.kernel_commit+'^{commit}'], text=True).strip()
    tree = subprocess.check_output(['git', '-C', str(repository), 'rev-parse',
                                   commit+'^{tree}'], text=True).strip()
    source = kernel_source(repository, tree)
    out = args.output.resolve()
    inputs, raw = out/'inputs', out/'build'
    inputs.mkdir(parents=True, exist_ok=True)
    raw.mkdir(parents=True, exist_ok=True)
    encoder = out/'pahole'
    toolchain.install('pahole', encoder)
    state = dict(kernel=dict(commit=commit, tree=tree), source=str(source),
                 config=str(args.config.resolve()), encoder=str(encoder))
    (out/'source-state.json').write_text(json.dumps(state, indent=2)+'\n')
    os.environ['PAHOLE_BINARY'] = str(encoder)
    _, work = shared_native(source, inputs, raw, [args.config.resolve()], state,
                  encoder, args.jobs, encoder_command=ROOT/'scripts/pahole-globals.sh')
    objtool = inputs/'objtool'
    objtool.unlink(missing_ok=True)
    objtool.symlink_to(work/'tools/objtool/objtool')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
