"""Export and check a whole scalar leaf or field access's LLVM/ELF refinement certificate.

This invokes the shared LLVM tool and Lean before deployment. It neither
loads programs nor replaces the upstream kernel's safety verifier.
"""
import argparse
from pathlib import Path
import subprocess

from .contract import checker


def certify(ir, object_file, function, namespace, project, output, kind="scalar", *, cache_root=None):
    project, output = Path(project).resolve(), Path(output).resolve()
    command = {'scalar': '--lean-scalar', 'field': '--lean-field', 'store': '--lean-store'}[kind]
    selected = checker(cache_root) if cache_root is not None else checker()
    proof = subprocess.check_output([str(selected), command, str(Path(ir).resolve()),
                                     str(Path(object_file).resolve()), function, namespace])
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(proof)
    lake = Path('/workspaces/elan/bin/lake')
    env = None
    if lake.is_file():
        import os
        env = dict(os.environ, ELAN_HOME='/workspaces/elan')
    else:
        lake = 'lake'
    subprocess.run([str(lake), 'env', 'lean', str(output)], cwd=project, env=env, check=True)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kind', choices=['scalar', 'field', 'store'], default='scalar')
    parser.add_argument('--ir', type=Path, required=True)
    parser.add_argument('--object', type=Path, required=True)
    parser.add_argument('--function', required=True)
    parser.add_argument('--namespace', required=True)
    parser.add_argument('--project', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--cache-root', type=Path)
    args = parser.parse_args()
    certify(args.ir, args.object, args.function, args.namespace, args.project, args.output, args.kind,
            cache_root=args.cache_root)


if __name__ == '__main__':
    main()
