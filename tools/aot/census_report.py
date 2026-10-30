"""Rank all AOT census failures by the phase that actually refused a body."""
import argparse
from collections import Counter
import csv
import gzip
import io
import json
import re
from pathlib import Path

from tools.aot.link import read_tiers


def gzrows(path):
    return list(csv.DictReader(io.StringIO(gzip.decompress(Path(path).read_bytes()).decode())))


def load_reason(text, error):
    # Native prototype distillation can report an unsupported tracing form
    # before native/trusted preparation succeeds. Rank the final refusal,
    # rather than an earlier failed attempt printed in the same object log.
    # Successful objects have no final failure delimiter. Their diagnostics
    # can precede the next object's libbpf refusal in the same batch stream.
    # A final preflight retry also starts a fresh load attempt, even when
    # libbpf fails before the kernel receives a program.
    boundary = max(text.rfind(marker) for marker in (
        'load diagnostic\t', 'trusted AOT preflight retry\t',
        'detached AOT preflight retry\t'))
    if boundary >= 0:
        text = text[boundary:].partition('\n')[2]
    if 'map is exclusively owned by another BPF program' in text:
        return 'load: program-map ownership conflict'
    if 'is not registered as a KOperation' in text:
        return 'load: stale KOperation BTF binding'
    if 'unreachable insn' in text:
        return 'load: unreachable instructions'
    if 'incompatible with vmlinux' in text or 'incompatible types, expected' in text:
        return 'load: native import prototype or layout mismatch'
    if error == '-2' and ('init_stack' in text or 'init_top_pgt' in text):
        return 'load: unavailable boot storage BTF'
    if 'failed to find BTF for extern' in text:
        return 'load: missing source import BTF'
    if 'not found in kernel or module BTFs' in text or 'not found in kernel BTF' in text:
        return 'load: missing native import BTF'
    if error == '-95' and 'variable args is unsupported' in text:
        return 'load: variadic native prefix ABI unsupported'
    return 'load: other refusal errno '+error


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
                reason = 'packaging: native cursor codec has an unsupported callable interface'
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
        for match in re.finditer(r'^load (object-\d+\.o): (-?\d+)$', stderr, re.M):
            diagnostics[match[1]] = stderr[previous:match.end()]
            previous = match.end()
        for index, (line, name) in enumerate(zip(plan, targets)):
            loaded = loads.get(name)
            if loaded is None:
                reason = 'transport: missing load receipt'
            elif loaded['load_error'] != '0':
                text = diagnostics.get(line.split('\t')[0], '')
                reason = load_reason(text, loaded['load_error'])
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
