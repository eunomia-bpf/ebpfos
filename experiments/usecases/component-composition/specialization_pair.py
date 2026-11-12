"""A pair.json for a specialization version, in the shape scoped.py reads.

The composition driver publishes one version per round into one cgroup and
keeps the image's own body on the other side. For a specialization version the
image's own body is the generic arm of the same chain (the identical private
chain without the assumption substitution), and the changed body is the
specialized arm. Both are already packaged by
`codegen/e2-whole-chain/source.py package`.

usage: specialization_pair.py --tree T --out FILE [--component NAME]
"""
import argparse
import json
from pathlib import Path


def arm(tree, name):
    package = tree/'inputs/usecases/specialization'/name/'package'
    files = package/'files.json'
    if not files.is_file():
        raise SystemExit('package missing for arm '+name+': '+str(files))
    return dict(release=name, functions=[], candidate=str(package),
                files=json.loads(files.read_text()))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--component', default='function:vfs_read')
    args = parser.parse_args()
    tree = args.tree.resolve()
    pair = dict(family=['file_systems'], scope='specialization', want=2,
                components=[dict(family='file_systems', holder=args.component,
                                 versions=[arm(tree, 'generic'), arm(tree, 'specialized')])])
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(pair, indent=2)+'\n')
    print(json.dumps({component['holder']: [version['release'] for version in component['versions']]
                      for component in pair['components']}))


if __name__ == '__main__':
    raise SystemExit(main())