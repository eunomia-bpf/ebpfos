"""Prepare a verifier-first image transaction in bounded component batches."""
import argparse
import json
from pathlib import Path
import subprocess

from runtime.link.components import Components
from runtime.link.image import prepare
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
    (out/'programs.json').write_text(json.dumps(entries)+'\n')
    if resolver:
        command = [resolver, image_btf, str(out/'programs.json'), str(out/'catalog.json'), str(out/'targets.json')]
        (out/'targets-command.json').write_text(json.dumps(command)+'\n')
        with (out/'targets.log').open('wb') as log:
            subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True)
        entries = json.loads((out/'targets.json').read_text())['entries']
    (out/'entries.json').write_text(json.dumps(entries)+'\n')
    if entries:
        prepare(entries, out)
    return entries, native


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', required=True, type=Path)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--resume', action='store_true')
    args = parser.parse_args()
    build(json.loads(args.config.read_text()), args.out, resume=args.resume)
