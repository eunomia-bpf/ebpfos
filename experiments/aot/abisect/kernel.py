"""Build one kernel bisect commit through the existing shared Native store."""
import argparse
import json
import os
from pathlib import Path
import subprocess

from tools.aot.rung import shared_native
from tools.eval.whole_image.rebuild_snapshot import kernel_source


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kernel-commit', required=True)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--encoder', type=Path, required=True)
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
    state = dict(kernel=dict(commit=commit, tree=tree), source=str(source),
                 config=str(args.config.resolve()), encoder=str(args.encoder.resolve()))
    (out/'source-state.json').write_text(json.dumps(state, indent=2)+'\n')
    os.environ['PAHOLE_BINARY'] = str(args.encoder.resolve())
    shared_native(source, inputs, raw, [args.config.resolve()], state,
                  args.encoder.resolve(), args.jobs)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
