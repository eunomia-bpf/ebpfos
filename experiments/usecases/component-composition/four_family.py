"""Assemble the four-family composition pair from per-family pairs.

C1 asks for file-system, network, driver and scheduling components in one
boot. `pair.py` builds one family at a time (it walks releases and compiles
each candidate), so the four-family pair is assembled here from those outputs
rather than by a fourth walk that would recompile everything.

Two traps this script exists to avoid, both found by hand on 2026-11-13:

1. A pair's `files.json` at the version level is not always the package.
   `versions.py` writes one that can name a single object and can point both
   versions at the same prepared directory. The package is the `prepared/`
   directory, and this script resolves it and asserts the plan is there.
2. The driver family's `candidate` path sits two levels above its package
   (`.../candidate/drivers/block/loop.c/prepared`), while the other families
   point at the package itself. Both shapes are resolved here.

usage: four_family.py --tree T --out DIR --scheduler P --file-systems P \\
           --network P --driver P
"""
import argparse
import json
import sys
from pathlib import Path


def package(version):
    """The prepared directory holding the plan, from either path shape."""
    candidate = Path(version['candidate'])
    if (candidate / 'files.json').is_file() and 'image.tsv' in json.loads(
            (candidate / 'files.json').read_text()):
        return candidate
    found = sorted(candidate.glob('*/**/prepared/image.tsv'))
    if not found:
        found = sorted(candidate.glob('*/prepared/image.tsv'))
    if not found:
        raise SystemExit('no prepared package under %s' % candidate)
    return found[0].parent


def component(pair_path, family, holder=None):
    """One component of a pair, by family or by holder name.

    A pair may hold several families (agent-net6 holds three), so the holder
    selects the component instead of taking the first.
    """
    pair = json.loads(Path(pair_path).read_text())
    sources = pair.get('components') or [pair]
    source = next((item for item in sources
                   if holder is None or item['holder'] == holder), None)
    if source is None:
        raise SystemExit('%s holds no component %s; it holds %s'
                         % (pair_path, holder, [item['holder'] for item in sources]))
    versions = [dict(version, candidate=str(package(version)))
                for version in source['versions']]
    if len(versions) != 2:
        raise SystemExit('%s has %d versions; the pair needs two'
                         % (pair_path, len(versions)))
    for version in versions:
        manifest = json.loads((Path(version['candidate']) / 'files.json').read_text())
        missing = [name for name, path in manifest.items() if not Path(path).is_file()]
        if missing or 'image.tsv' not in manifest:
            raise SystemExit('%s lacks a usable package: missing %s, plan %s'
                             % (version['candidate'], missing,
                                'image.tsv' in manifest))
    return dict(family=family, holder=source['holder'], versions=versions)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--scheduler', type=Path, required=True)
    parser.add_argument('--file-systems', type=Path, required=True)
    parser.add_argument('--network', type=Path, required=True)
    parser.add_argument('--driver', type=Path, required=True)
    for name in ('scheduler', 'file_systems', 'network', 'drivers'):
        parser.add_argument('--' + name.replace('_', '-') + '-holder',
                            help='holder to take from that pair (default: its first)')
    args = parser.parse_args()
    components = [component(args.scheduler, 'scheduler', args.scheduler_holder),
                  component(args.file_systems, 'file_systems', args.file_systems_holder),
                  component(args.network, 'network', args.network_holder),
                  component(args.driver, 'drivers', args.drivers_holder)]
    args.out.mkdir(parents=True, exist_ok=True)
    pair = dict(family=[c['family'] for c in components], components=components)
    (args.out / 'pair.json').write_text(json.dumps(pair, indent=1) + '\n')
    print(json.dumps(dict(components=[(c['family'], c['holder']) for c in components],
                          out=str(args.out / 'pair.json'))))
    return 0


if __name__ == '__main__':
    sys.exit(main())