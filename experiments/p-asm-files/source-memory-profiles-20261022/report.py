#!/usr/bin/env python3
"""Extract the source-contract census and delivered-compiler replay."""
from pathlib import Path
import csv
import json
import subprocess

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / 'results/p-source-memory-profiles-20261022'
OUT = Path(__file__).resolve().parent
rows = []


def add(kind, function='', before='', after='', detail='', evidence=''):
    rows.append(dict(kind=kind, function=function, before=before, after=after,
                     detail=detail, evidence=evidence))


summary = json.loads((RAW / 'measurement-summary.json').read_text())
assert summary['gains'] == summary['losses'] == []
for key in ['closure_complete', 'named']:
    add('whole_image', key, summary['metrics']['before'][key],
        summary['metrics']['after'][key], evidence='measurement-summary.json')
    add('baseline_refresh', key, summary['metrics']['retained'][key],
        summary['metrics']['before'][key])
add('whole_image', 'compiled_units', 15341, 15341, '20,965 original image functions')
add('candidate_scope', detail='An isolated C++ writable-record proof candidate accepts a dynamic memory length only when existing LLVM value, guard and induction ranges establish a nonnegative maximum. Original memory operations and guards stay unchanged. No proof changes in either census; candidate never installed.')


def census(pattern):
    result = {}
    for path in sorted(RAW.glob(pattern)):
        for line in path.read_text().splitlines():
            cells = line.split('\t')
            assert len(cells) == 7
            key = tuple(cells[:3])
            assert key not in result
            result[key] = cells
    return result


for kind, before, after, expected in [
        ('retained_writer_formal', 'census-?.tsv', 'candidate-census-?.tsv', 505),
        ('source_writer_formal', 'source-before.tsv', 'source-after.tsv', 257)]:
    a, b = census(before), census(after)
    assert a == b and len(a) == expected
    add('census', kind, len(a), len(b),
        'Read-only C++ LLVM analysis; zero changed writable-record proofs')
    for key, value in sorted(a.items()):
        add(kind, key[1], value[5], b[key][5],
            'unit=' + key[0] + ';argument=' + key[2] + ';extent=' + value[3] +
            ';required=' + value[4] + ';retained_extent=' + value[6],
            before + ';' + after)
add('census', 'retained_units_read', after=15341)
add('source_census_scope', detail='491 distinct numeric writer-body names selected from the retained bank; 257 writer-formal observations in the original-source preparation image. This sample is not a census of every original-source formal.')

identity = json.loads((RAW / 'source-identity.json').read_text())
assert {x['function'] for x in identity} == {'xxh64_update', 'xxh64_reset', 'xxh64_digest'}
for x in identity:
    assert x['rc'] == 0
    # llvm-diff can succeed for an absent name. Check the actual definitions.
    for path in x['command'][1:3]:
        symbols = subprocess.check_output(['llvm-nm-18', '--defined-only', path], text=True)
        assert any(line.split()[-1:] == [x['function']] for line in symbols.splitlines())
    add('canonical_source_identity', x['function'], after='same definition',
        detail='Extracted canonical linked-ir.bc definition agrees with the source preparation definition; LLVM instruction comparison, not execution.', evidence='source-identity.json')
for x in json.loads((RAW / 'fresh-summary.json').read_text()):
    assert x['stage'] == 'compiled'
    add('original_source_recompile', x['function'], after=x['stage'],
        detail='Delivered compiler and ordinary canonical pipeline; no argument annotation erased', evidence='fresh-summary.json;fresh/' + x['function'])
for arm, expected in [('before', 11), ('after', 8)]:
    paired = json.loads((RAW / arm / 'verdicts.json').read_text())
    assert len(paired) == 16
    for x in paired:
        add('paired_root_' + arm, x['function'], after=x.get('load_verifier_message') or
            x.get('verifier_message') or x.get('verifier_note') or x['verification'],
            detail='id=' + str(x['id']), evidence=arm + '/verdicts.json')
    fresh = len(list((RAW / arm / 'partial').glob('*.json')))
    assert fresh == expected
    add('fresh_kvm_loads', arm, after=fresh, detail='Other verdicts reused only for identical complete ELF and field authority', evidence='verify.log')
    for stop, count in summary['metrics'][arm]['stops'].items():
        add('paired_first_stop_' + arm, stop, after=count)
    add('program_loads', arm, after=summary['metrics'][arm]['program_loads'])
add('paired_relinks', after=16, detail='All compiled roots reaching the three recompiled units; 25 total reaching roots. Thirteen loadable objects and three link refusals per arm.')
code = json.loads((RAW / 'code-identity.json').read_text())
assert len(code) == 13 and all(x['source_text_equal'] for x in code)
for x in code:
    add('source_text_identity', str(x['id']), after=x['source_text_equal'],
        detail=json.dumps(x['changed_sections']), evidence='code-identity.json')
for key, value in json.loads((RAW / 'evidence-delta.json').read_text()).items():
    assert value == []
    add('evidence_delta', key, after=0)
scope = json.loads((RAW / 'refusal-scope.json').read_text())
assert len(scope['typed']) == 158
assert sum(x['own_body_verdict'] == 'not_checked' for x in scope['typed']) == 157
for label, count in scope['frontier'][:20]:
    add('closed_source_frontier', label, after=count, evidence='refusal-scope.json')
for x in scope['typed']:
    add('typed_pointer_refusal', x['function'], after=x['own_body_verdict'],
        detail=x['message'], evidence='refusal-scope.json')
add('interpretation', detail='157 of 158 map-value/typed-pointer refusals have no checked own body. Do not count these test-entry refusals as checked body rejections or turn a byte buffer into a typed object. Scalar provenance, real typed inputs, write/lifetime contracts and retry progress remain open.')
add('validation_scope', detail='Admission only. No new compiler rule installed, native/eBPF execution, differential test or semantic proof claimed.')
add('coverage_kernel', 'Linux 7.1.8 #10', detail='Canonical image retains legacy MAX_SUBPROGS=2048 versus upstream 256. No budget changed; upstream-stock admission remains open.')
add('publication', after='blocked', detail='Existing empty .git/index.lock; not removed. One separate analysis commit/push queued.')
with (OUT / 'comparison.csv').open('w', newline='') as stream:
    writer = csv.DictWriter(stream, fieldnames=['kind', 'function', 'before', 'after', 'detail', 'evidence'], lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
assert (OUT / 'comparison.csv').stat().st_size <= 1_000_000
(OUT / 'analysis.md').write_text('**No compiler fix was verified; whole-image gain is zero**, retaining 3,403 admitted bodies, 3,236 complete closures and 15,341/20,965 compiled units. Fresh compilation of three canonical checksum definitions reproduces their contracts; 16 paired relinks and 19 fresh KVM loads leave every verdict unchanged, with identical source code in all 13 loadable object pairs. A C++ dynamic-length record candidate changes none of 505 retained or 257 original-source writer-formal proofs and stays outside product code. Of 158 typed-pointer refusals, 157 have no checked own body; supplying byte buffers cannot satisfy those typed entries. The leading 165 scalar-address stops and input/write/lifetime/progress obligations remain. This is admission evidence only, using Linux 7.1.8 #10’s legacy subprogram limit; upstream-stock admission remains open. Raw: `results/p-source-memory-profiles-20261022/`. The existing git index lock blocks the separate analysis commit/push. [CSV](comparison.csv).\n')
print(len(rows), 'rows;', (OUT / 'comparison.csv').stat().st_size, 'bytes')
