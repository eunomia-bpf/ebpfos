"""Prepare a verifier-first image transaction in bounded component batches."""
import argparse
import json
from pathlib import Path

from runtime.link.components import Components
from runtime.link.image_source import prepare_components
from tools.eval.whole_image.component_census import compile_catalog


def build(config, out, *, resume=False):
    config = dict(config)
    catalog = Components.open(config.pop('catalog'))
    source = config.pop('source_ir')
    jobs = config.pop('jobs', 2)
    resolver = config.pop('target_resolver', None)
    image_btf = config.pop('image_btf', None)
    out = Path(out).resolve()
    entries, native = compile_catalog(catalog, source, out, jobs=jobs, resume=resume, **config)
    return prepare_components(catalog, entries, native, out,
                              target_resolver=resolver, image_btf=image_btf)


def prepare_compiled(config, compiled, out):
    """Apply the shared link preparation to completed compiler outputs.

    Retain compiler refusals from either batches or a merged source image.
    Retry target resolution against all emitted programs.
    """
    compiled = Path(compiled).resolve()
    entries = json.loads((compiled/'programs.json').read_text())
    native = []
    parts = sorted(compiled.glob('part-*/native.json'),
                   key=lambda p: int(p.parent.name.removeprefix('part-')))
    for part in parts:
        native.extend(json.loads(part.read_text()))
    refusals = compiled/'native.json'
    if not parts and refusals.is_file():
        native = [row for row in json.loads(refusals.read_text())
                  if row['reason'] != 'native target resolution refused component']
    return prepare_components(Components.open(config['catalog']), entries, native,
                              Path(out).resolve(),
                              target_resolver=config.get('target_resolver'),
                              image_btf=config.get('image_btf'))


def recompile_compiled(config, compiled, out):
    """Rebuild the compiled side after a compiler refusal rule changes."""
    compiled, out = Path(compiled).resolve(), Path(out).resolve()
    catalog = Components.open(config['catalog'])
    programs = json.loads((compiled/'programs.json').read_text())
    selected = {p['component_id'] for p in programs}
    out.mkdir(parents=True, exist_ok=True)
    subset = out/'recompile-catalog.json'
    Components({**catalog.catalog, 'components': [c for c in catalog.list()
               if c['id'] in selected]}).write(subset)
    recipe = dict(config, catalog=str(subset))
    resolver = recipe.pop('target_resolver', None)
    image_btf = recipe.pop('image_btf', None)
    entries, native = build(recipe, out/'recompiled')
    for part in sorted(compiled.glob('part-*/native.json')):
        native.extend(json.loads(part.read_text()))
    return prepare_components(catalog, entries, native, out,
                              target_resolver=resolver, image_btf=image_btf)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', required=True, type=Path)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--resume', action='store_true')
    parser.add_argument('--compiled', type=Path,
                        help='prepare a new bundle from completed component compiler output')
    parser.add_argument('--recompile', action='store_true',
                        help='rebuild the compiled side using the configured compiler')
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    if args.compiled:
        if args.recompile:
            recompile_compiled(config, args.compiled, args.out)
        else:
            prepare_compiled(config, args.compiled, args.out)
    else:
        build(config, args.out, resume=args.resume)
