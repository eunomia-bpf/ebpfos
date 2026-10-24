#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Extract source-preserving suffix-loop coverage and KVM differential results."""
from pathlib import Path
import collections
import csv
import gzip
import json
import re

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / 'results/p-buffer-suffix-index-20261021'
OUT = Path(__file__).resolve().parent


def read(name):
    return json.loads((RAW / name).read_text())


def main():
    measured = read('measurement-summary.json')
    metrics = measured['metrics']
    assert metrics['retained'] == dict(closure_complete=3227, named=3384)
    assert metrics['before']['closure_complete'] == 3227
    assert metrics['before']['named'] == 3381
    assert metrics['after']['closure_complete'] == 3231
    assert metrics['after']['named'] == 3385
    assert metrics['before']['program_loads'] == 0
    assert metrics['after']['program_loads'] == 4
    assert not measured['losses']
    assert measured['gains'] == ['match_hex', 'match_int', 'match_number', 'match_octal']
    comparison = read('source-comparison.json')
    assert len(comparison) == 1 and comparison[0]['function'] == 'match_number'
    assert comparison[0]['before_retained_identical']
    assert comparison[0]['before_object_retained_identical']
    assert not comparison[0]['paired_unit_identical']
    assert len((RAW / 'units.tsv').read_text().splitlines()) == 15341
    census = list(csv.reader((RAW / 'census.tsv').open(), delimiter='\t'))
    assert len(census) == 2
    normal = read('normal-link-check.json')
    assert all(normal[k] for k in ['original_retained_unit_bank', 'same_linked_object',
                                   'normalized_in_normal_linker'])
    assert read('normalize-final-build.json')['binary_unchanged']
    retained = read('retained-artifacts.json')
    assert len(retained) == 540 and all((RAW / name).is_file() for name in retained)
    controls = read('controls-metadata-final/summary.json')
    assert controls['controls'] == 34 and controls['native_semantic_pairs'] == 600
    assert controls['store_metadata_preserved'] and controls['idempotent']
    existing = (RAW / 'existing-memory-loops.log').read_text()
    assert len(re.findall(r'^(?:set|copy|move)\w* PASS$', existing, re.M)) == 20
    assert 'host_byte_semantics PASS' in existing and 'BPF_CODEGEN_PASS' in existing
    assert '60000 native memset comparisons:' in (RAW / 'existing-asm-memset.log').read_text()
    suffix_failure = (RAW / 'existing-buffer-suffix.log').read_bytes()
    assert suffix_failure == (RAW / 'existing-buffer-suffix-before.log').read_bytes()
    assert b'AssertionError' in suffix_failure and b'BUFFER_SUFFIX_SET complete' in suffix_failure
    receipts = read('receipt-audit.json')
    assert all(x['complete_receipts'] == 4 and not x['missing'] for x in receipts.values())
    fixtures = read('fixture-names.json')
    graphs = read('graph-summary.json')
    assert len(fixtures) == 36
    executed = [x for x in graphs if x['mode'] == 'l1' and x['arm'] == 'after']
    assert len(executed) == 36 and sum(x['cases'] for x in executed) == 6912
    assert all(x['rc'] == 0 and x['return_and_all_bytes_equal'] and
               x['object_bytes'] == 84 for x in executed)
    assert all(x['rc'] == (0 if x['arm'] == 'after' else 6) for x in graphs)
    before = {x['function']: x for x in read('before/verdicts.json')}
    after = {x['function']: x for x in read('after/verdicts.json')}
    image = {x['function']: x for x in read('before-image-state.json')}
    assert before.keys() == after.keys() == set(measured['gains'])
    rows = []

    def add(kind, name, old='', new='', detail='', evidence=''):
        rows.append(dict(kind=kind, name=name, before=old, after=new,
                         detail=detail, evidence=evidence))

    for name, old, new in [
        ('original_image_functions', 20965, 20965), ('compiled_originals', 15341, 15341),
        ('complete_closures', 3227, 3231), ('named_admitted_retained', 3384, 3385),
        ('named_admitted_fresh_comparison', 3381, 3385), ('complete_closure_losses', 0, 0),
        ('paired_relinks', 4, 4), ('successful_program_loads', 0, 4),
        ('complete_canonical_load_receipts', 4, 4), ('source_recompilations', 0, 0),
        ('changed_compiled_IR_units', 0, 1), ('IR_pattern_candidates', 2, 2),
        ('native_L1_differential_cases', 0, 6912), ('private_bytes_observed_per_case', 84, 84),
        ('compiler_control_cases', 0, 34), ('host_native_comparison_pairs', 0, 600),
        ('normal_pipeline_integration_relinks', 0, 1), ('verifier_budget_changes', 0, 0),
        ('retained_fixture_artifacts', '', 540), ('existing_memory_loop_shape_controls', '', 20),
        ('existing_memset_native_comparisons', '', 60000),
    ]:
        add('metric', name, old, new)
    add('scope', 'fresh_baseline', 3384, 3381,
        'Fresh relinking rechecks the three wrappers with their private helper and reproduces its stack failure. The candidate recovers those three checks and adds the helper; complete closures have no baseline loss.',
        'before/verdicts.json;measurement-summary.json;retired-unmatched-checks.json')
    add('scope', 'exact_retained_input', 1, 1,
        'Before uses the retained unit and object exactly. The C++ finalizer normalizes LLVM IR, preserving the function interface, source calls and write declarations. No bytecode rewrite.',
        'source-comparison.json;normal-link-check.json')
    add('scope', 'native_const_data', '_ctype', '_ctype',
        'Separate native executables retain the original canonical functions and original kernel character table; no replacement function or table.',
        'graphs/match_int/native-extract-command.json')
    add('existing_test', 'argument_buffer_suffix', 'fails', 'same failure',
        'Existing test expects guarded_left to lower; both plugins lower suffix and complete only. Assertions remain unchanged.',
        'existing-buffer-suffix-before.log;existing-buffer-suffix.log')
    add('existing_test', 'memory_loops', '', 'pass',
        'Twenty shape controls, host byte semantics and late O2 BPF code generation pass.',
        'existing-memory-loops.log')
    add('existing_test', 'assembly_memset', '', 'pass',
        '60,000 separate source/lowered native comparisons; guard bytes, value truncation, zero lengths, tails and alignment.',
        'existing-asm-memset.log')
    add('scope', 'compiler', 'LLVM 18.1.3', 'LLVM 18.1.3',
        'BPF v3; standard 512-byte stack; no kernel changes.', 'build-metadata-final.log')
    add('scope', 'stock_admission', '', '',
        'Canonical coverage image retains legacy MAX_SUBPROGS=2048 versus upstream 256. Configured coverage does not establish upstream-stock admission. Canonical fixtures are load-only; execution uses the separate strict-L1 image.',
        'graph-canonical/command.json;graph-l1/command.json')
    for mode in ['native', 'canonical', 'l1']:
        text = (RAW / ('graph-' + mode) / 'serial.log').read_text(errors='replace')
        identity = re.findall(r'Linux \(none\)[^\r\n]+', text)
        assert identity, mode
        add('image', mode, '', identity[0], evidence='graph-' + mode + '/serial.log')
    for name in measured['gains']:
        old, new = before[name], after[name]
        assert old['rc'] != 0 and new['rc'] == 0
        add('closure_gain', name, 0, 1,
            json.dumps(dict(id=old['id'], before_rc=old['rc'], after_rc=new['rc'],
                            before_message=old.get('verifier_message', ''),
                            after_message=new.get('verifier_message', ''))),
            f"before/link/{old['id']};after/link/{old['id']};before/verdicts.json;after/verdicts.json")
    for ident, root, function, extent in census:
        log = (RAW / 'after' / root / 'normalize.log').read_text()
        changed = 'loops=1' in log
        add('census', root, 1, int(changed),
            json.dumps(dict(id=int(ident), function=function, complete_local_extent=int(extent))),
            'census.tsv;after/' + root + '/normalize.log')
    for kind in ['direct', 'expanded']:
        text = (RAW / 'controls-metadata-final' / (kind + '.log')).read_text()
        for name, verdict in re.findall(r'^(suffix_\w+)\t([01])$', text, re.M):
            add('control', kind + ':' + name, '', verdict,
                'Four exact windows accepted; thirteen shapes excluded. Both representations retain all 24 output bytes and source store metadata.',
                'controls-metadata-final/' + kind + '.log')
    native_diffs = 0
    for label in fixtures:
        folder = RAW / 'graphs' / label
        count = len((folder / 'requests').read_text().splitlines())
        assert count == 192
        length = int(label.rsplit('_', 1)[1])
        source = label.split('_length_', 1)[0]
        diffs = list(folder.glob('native-unchanged-*.log'))
        assert len(diffs) >= 7
        assert all(not p.read_bytes() for p in diffs)
        native_diffs += len(diffs)
        for arm in ['before', 'after']:
            for member in (folder / 'members').read_text().splitlines()[1:]:
                state = image[member]
                saved = folder / (arm + '-executed-' + member + '.bc.gz')
                unit = RAW / arm / 'units' / (str(state['id']) + '.bc.gz')
                assert gzip.decompress(saved.read_bytes()) == gzip.decompress(unit.read_bytes())
        for result in [x for x in graphs if x['function'] == label]:
            add('differential', label + ':' + result['mode'] + ':' + result['arm'],
                '', result['cases'],
                json.dumps(dict(source_function=source, substring_length=length,
                                requests=count, **result)),
                'graph-' + result['mode'] + '/' + label + '-' + result['arm'] + '.execution')
    add('metric', 'unchanged_native_function_comparisons', '', native_diffs)
    for name in ['prepared-input-preview', 'canonical-input-preview', 'zero-change-preview']:
        add('excluded_diagnostic', name, '', '', (RAW / name / 'scope.txt').read_text().strip(),
            name + '/scope.txt')
    with (OUT / 'comparison.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=['kind', 'name', 'before', 'after', 'detail', 'evidence'])
        writer.writeheader()
        writer.writerows(rows)
    assert (OUT / 'comparison.csv').stat().st_size <= 1_000_000
    (OUT / 'analysis.md').write_text(
        'Fixed local suffix clears now use one array index and the original array end, '
        'removing the stack-offset rejection in `match_number` and completing its three '
        'parser callers: **3,227 → 3,231 complete closures (+4)** and **3,384 → 3,385 retained '
        'admitted bodies (+1)**; fresh relinking also recovers three wrapper checks. A C++ '
        'scan of 15,341 compiled originals finds two candidate loops; one satisfies the '
        'rewrite proof. All **6,912 private-buffer native/eBPF KVM comparisons**, 34 compiler '
        'controls and 600 host comparison pairs pass. Eight canonical load records retain '
        'four before refusals and four after admissions; normal linkage from the original '
        'unit bank produces the same accepted ELF. Raw: `results/p-buffer-suffix-index-20261021/`. '
        'Uses LLVM 18.1.3 with unchanged kernel images and verifier budgets; the coverage image '
        'retains its legacy subprogram budget, so upstream-stock admission remains open. '
        'The existing argument-buffer suffix test fails identically before and after. '
        '[CSV](comparison.csv).\n')
    print(json.dumps(dict(rows=len(rows), bytes=(OUT / 'comparison.csv').stat().st_size,
                          closure_gain=4, retained_named_gain=1, KVM_pairs=6912,
                          native_body_comparisons=native_diffs), sort_keys=True))


if __name__ == '__main__':
    main()
