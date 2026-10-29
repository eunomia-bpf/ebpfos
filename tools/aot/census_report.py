"""Rank all AOT census failures by the phase that actually refused a body."""
import argparse
from collections import Counter
import csv
import gzip
import io
import json
from pathlib import Path

from tools.aot.link import read_tiers


def gzrows(path):
    return list(csv.DictReader(io.StringIO(gzip.decompress(Path(path).read_bytes()).decode())))


def report(prepared, exports, raw, output, census=None):
    classes = Counter()
    if census:
        for path in (Path(census)/'rows').glob('*.json.gz'):
            row = json.loads(gzip.decompress(path.read_bytes()))
            if not row['compiled']:
                classes['compiler: '+row['compiler_stage']] += 1
    for row in read_tiers(Path(prepared)/'preparation.csv'):
        if row['status'] != 'prepared':
            log = (Path(prepared)/row['id']/'package.log').read_text()
            if 'unavailable native import: __ebpfos_asm_role_' in log:
                reason = 'packaging: unresolved native assembly-role import'
            elif 'unrestored native cursor ABI:' in log:
                reason = 'packaging: native cursor codec has non-decoder uses'
            else:
                reason = 'compiler output packaging: '+row['status']
            classes[reason] += 1
    for folder in sorted(Path(exports).glob('batch-*')):
        run = Path(raw)/folder.name/'run'
        plan = (folder/'image.tsv').read_text().splitlines()
        targets = [line.split('\t')[2] for line in plan]
        loads = {row['function']: row for row in gzrows(run/'objects/loads.csv.gz')}
        jit = {(row['program'], row['function']): row for row in gzrows(run/'objects/objects.csv.gz')}
        finished = {(row['program'], row['function']): row
                    for row in read_tiers(folder/'objects/functions.csv')}
        stderr = gzip.decompress((run/'export.stderr.gz').read_bytes()).decode()
        diagnostics = {}
        previous = 0
        import re
        for match in re.finditer(r'^load (object-\d+\.o): (-?\d+)$', stderr, re.M):
            diagnostics[match[1]] = stderr[previous:match.end()]
            previous = match.end()
        for index, (line, name) in enumerate(zip(plan, targets)):
            loaded = loads.get(name)
            if loaded is None:
                reason = 'transport: missing load receipt'
            elif loaded['load_error'] != '0':
                text = diagnostics.get(line.split('\t')[0], '')
                if 'variable args is unsupported' in text:
                    reason = 'load: variadic native imports'
                elif 'incompatible with vmlinux' in text:
                    reason = 'load: native import prototype or layout mismatch'
                elif 'init_stack' in text or 'init_top_pgt' in text:
                    reason = 'load: retained boot storage imports'
                elif 'not found in kernel or module BTFs' in text or 'failed to find BTF for extern' in text:
                    reason = 'load: missing native import BTF'
                else:
                    reason = 'load: other refusal errno '+loaded['load_error']
            else:
                key = (f'entry-{index}', name)
                emitted = jit.get(key)
                selected = finished.get(key)
                if emitted is None:
                    reason = 'JIT: no original-body export receipt'
                elif emitted['error'] != '0':
                    reason = 'JIT: export errno '+emitted['error']
                elif selected is None:
                    reason = 'link: no matching native definition'
                elif not selected['reason']:
                    reason = 'selected'
                elif selected['reason'].startswith('objtool_or_placement:'):
                    log = folder/'objects'/(emitted['program']+'-'+emitted['index']+'.o.objtool.json')
                    text = json.loads(log.read_text())['stderr'] if log.exists() else selected['reason']
                    reason = 'objtool: BPF scalar exception fixup' if "can't find new reloc" in text else 'objtool: other refusal'
                else:
                    reason = 'link: '+selected['reason']
            classes[reason] += 1
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('w') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(['class', 'functions'])
        writer.writerows(classes.most_common())
    return classes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('prepared', 'exports', 'raw', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--census', type=Path, help='include the original uncompiled function classes')
    args = parser.parse_args()
    report(args.prepared, args.exports, args.raw, args.output, args.census)


if __name__ == '__main__':
    main()
