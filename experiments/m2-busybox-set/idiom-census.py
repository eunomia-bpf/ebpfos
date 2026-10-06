#!/usr/bin/env python3
"""Run the read-only C++ census and report its join to completed KVM outcomes."""
import argparse
from collections import Counter
import csv
from fractions import Fraction
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import tarfile

from canonical import selection

ROOT = Path(__file__).resolve().parents[2]


def archived_table(archive, suffix):
    matches = [member for member in archive.getmembers() if member.name.endswith('/' + suffix)]
    if len(matches) != 1:
        raise ValueError(f'expected one recorded {suffix}, found {len(matches)}')
    return archive.extractfile(matches[0]).read().decode()


def crosscheck(record, outcome):
    """Compare only diagnoses that identify an idiom; keep ambiguous logs unknown."""
    if not outcome or outcome['first_failure_stage'] != 'load':
        return {'status': 'not_load_rejection'}
    failure, detail = outcome['first_failure'], outcome['detail']
    ids = set(record['idioms'])
    expected = set()
    if failure == 'native_kfunc_permission':
        # These are verifier log messages, never source/IR text.
        match = re.search(r'calling kernel function (\S+) is not allowed', detail)
        if not match:
            return {'status': 'unclassified', 'reason': 'denied callee absent from diagnostic'}
        callee = match[1]
        calls = [call for call in record['native_calls'] if call['callee'] == callee]
        return {'status': 'agreement' if calls else 'disagreement', 'callee': callee,
                'reason': 'denied callee in direct native-call census' if calls else
                          'denied callee not in direct native-call census; closure, inlining or cohort drift may explain it',
                'effects': sorted({effect for call in calls for effect in call['effects']})}
    if failure == 'typed_container_offset':
        expected = {'container_of_candidate', 'list_or_tree'}
    elif failure == 'native_readonly_access':
        expected = {'kernel_field_write', 'kernel_global_write', 'allocation_escape', 'native_effect:may_write'}
    elif failure == 'pointer_integer_operation':
        expected = {'tagged_pointer_candidate', 'container_of_candidate'}
    elif failure == 'bounds_or_loop' and ('loop' in detail.lower() or 'back-edge' in detail.lower()):
        expected = {'loop_no_static_bound'}
    else:
        return {'status': 'unclassified', 'reason': 'message does not uniquely identify a measured idiom'}
    return {'status': 'agreement' if expected & ids else 'disagreement',
            'expected_any': sorted(expected), 'observed': sorted(expected & ids),
            'reason': 'structural family association, not a causal proof'}


def greedy(records, covered_by_function=None):
    """Cover observed candidate sets; use bundles so zero single-idiom gains do not stall."""
    eligible = [r for r in records if r['outcome'].get('first_failure_stage') == 'load'
                and r['idioms']]
    covered_by_function = covered_by_function or {}
    requirements = {r['function']: frozenset(r['idioms']) -
                    set(covered_by_function.get(r['function'], [])) for r in eligible}
    handled, covered, steps = set(), {name for name, ids in requirements.items() if not ids}, []
    while len(covered) < len(requirements):
        bundles = {ids - handled for name, ids in requirements.items() if name not in covered}
        choices = []
        for bundle in bundles:
            newly = {name for name, ids in requirements.items()
                     if name not in covered and ids <= handled | bundle}
            choices.append((Fraction(len(newly), len(bundle)), len(newly),
                            -len(bundle), tuple(sorted(bundle)), newly))
        _, _, _, added, newly = max(choices, key=lambda item: item[:4])
        handled.update(added)
        covered.update(newly)
        steps.append({'added': list(added), 'handled': sorted(handled),
                      'more_functions': len(newly), 'covered': len(covered),
                      'functions': sorted(newly),
                      'first_failure_supported': sum(r['function'] in covered and
                          r['crosscheck']['status'] == 'agreement' for r in eligible)})
    return steps


def design_coverage(records, designs):
    covered = {}
    rows = []
    by_name = {record['function']: record for record in records}
    for design in designs['designs']:
        functions = []
        for name in design['functions']:
            if name not in by_name:
                continue
            functions.append(name)
            covered.setdefault(name, set()).update(set(design['idioms']) &
                                                   set(by_name[name]['idioms']))
        rows.append({**design, 'current_functions': functions})
    complete = [r['function'] for r in records if r['idioms'] and
                set(r['idioms']) <= covered.get(r['function'], set())]
    prior_loads = [r['function'] for r in records if r['function'] in complete and
                   r['outcome'].get('first_failure_stage') == 'load']
    return covered, rows, complete, prior_loads


def report(census, manifest, names, outcomes, prior, raw):
    by_name = {r['function']: r for r in census['functions']}
    old = {r['function']: r for r in outcomes}
    records = []
    for name in names:
        record = dict(by_name.get(name, {'function': name, 'idioms': [], 'native_calls': []}))
        record['outcome'] = old.get(name, {})
        record['crosscheck'] = crosscheck(record, old.get(name))
        records.append(record)
    counts = Counter(idiom for r in records for idiom in r['idioms'])
    rejected = [r for r in records if r['outcome'].get('first_failure_stage') not in ('', None, 'workload')]
    loads = [r for r in records if r['outcome'].get('first_failure_stage') == 'load']
    unknown = [r['function'] for r in records if not r['outcome']]
    supported = Counter(r['crosscheck']['status'] for r in loads)
    classes = Counter((r['outcome']['first_failure'], r['crosscheck']['status']) for r in loads)
    designs = json.loads(Path(__file__).with_name('design-coverage.json').read_text())
    covered, design_rows, complete, prior_loads = design_coverage(records, designs)
    steps = greedy(records, covered)
    summary = {'cohort': manifest['cohort'], 'cohort_functions': len(names),
               'census_functions': len(by_name), 'missing_ir': census['missing'],
               'outcome_cohort': prior['canonical_cohort'], 'outcome_revision': prior['revision'],
               'joined': len(names) - len(unknown), 'unmeasured': unknown,
               'excluded_prior': sorted(set(old) - set(names)),
               'rejected': len(rejected), 'load_rejected': len(loads),
               'idiom_counts': dict(counts), 'crosscheck': dict(supported),
               'coverage_model_functions': sum(bool(r['idioms']) for r in loads),
               'coverage_model': 'All observed idioms of a load-rejected function are candidate blockers. No idiom is assumed generally handled. Coverage is not an admission forecast.',
               'latest_completed': {k: prior[k] for k in ['compiler_emitted', 'stock_loaded', 'running']}}
    summary['proven_design_coverage'] = {'functions': complete,
                                       'previous_load_rejections': prior_loads}
    (raw / 'design-coverage.json').write_text(json.dumps(designs, indent=2) + '\n')
    (raw / 'joined-idioms.json').write_text(json.dumps(records, indent=2) + '\n')
    (raw / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    (raw / 'greedy.json').write_text(json.dumps(steps, indent=2) + '\n')
    with (raw / 'per-function.tsv').open('w') as stream:
        writer = csv.writer(stream, delimiter='\t', lineterminator='\n')
        writer.writerow(['function', 'outcome_stage', 'first_failure', 'idioms', 'crosscheck'])
        for r in records:
            writer.writerow([r['function'], r['outcome'].get('first_failure_stage', 'unmeasured'),
                             r['outcome'].get('first_failure', ''), ','.join(r['idioms']),
                             r['crosscheck']['status']])
    compared = supported['agreement'] + supported['disagreement']
    agreement = f"{supported['agreement']}/{compared} ({100 * supported['agreement'] / compared:.1f}%)" if compared else 'unmeasured'
    lines = ['# Kernel idiom census', '',
        f"Current canonical cohort: **{len(names)} functions**, `{manifest['cohort']}`; LLVM 18.1.3, original matching linked IR. The C++ pass reads IR and preserves all analyses; it emits no code or authority.", '',
        f"Latest completed KVM oracle: **{prior['running']} running /{prior['cohort_size']}**, {prior['compiler_emitted']} emitted /{prior['stock_loaded']} admitted, `{prior['revision']}`. Its previous-cohort outcomes join **{len(names) - len(unknown)}/{len(names)}** current names; {len(unknown)} new roots are unmeasured, {len(summary['excluded_prior'])} old roots excluded. This is a name projection across kernel/cohort changes, not a new admission result.", '',
        f"Raw: `results/{raw.name}.tar.gz` (`census.json`, `joined-idioms.json`, `per-function.tsv`, `greedy.json`, recorded KVM outcomes). The interrupted broad round was stopped for the design phase; no fresh composed count is inferred.", '',
        '## Detection and limits', '',
        '- Lock acquire/release, IRQ/BH variants, allocation/free, references, RCU and user copies: named API families and LLVM inlined debug scopes. Allocation also uses `allocsize`; pointer-result uses are followed through casts, GEP pointer bases, PHIs and selected values to stores, returns and call arguments. A select condition or GEP index alone does not carry the allocated value. Sinks are observed flows, not proven ownership transfers.',
        '- Reference families include `refcount_*`, `kref_*`, per-CPU references, `file_ref_*`, page/folio counts, and namespace reference/active-reference helpers. Count reads and initialization also use the idiom. An ordinary atomic counter alone is not classified as a reference; the labels do not infer an acquired reference, success, saturation behavior or lifetime.',
        '- Lists/trees: `list_head`, `hlist_node`, `rb_node` GEP types and API families. Container-of: negative constant GEP offsets, including array retreat candidates. Pointer traversals are struct-field pointer loads inside loops. Macro/type erasure can hide sites; candidates can include unrelated idioms.',
        '- Per-CPU: explicit x86 GS memory operands, per-CPU globals/offset loads and API/debug scopes. RCU pointer loads: volatile pointer loads with read-side API/scope evidence in the same function; a protected region is **not** proven. Exception-table accesses are user-copy candidates and may be kernel probes.',
        '- Tagged pointers: bitwise arithmetic with SSA `ptrtoint` ancestry or on an integer carrier later converted by `inttoptr`. The latter includes a stored tag tested before subtracting it from the same carrier. Select predicates, constants and GEP indexes do not propagate address evidence; integer flags alone are excluded. Integer address/index masking can still be a candidate. Loops: ScalarEvolution has no constant maximum backedge count. A symbolic bound may still exist; a constant bound does not imply verifier admission.',
        '- Kernel-field/global writes: stores, atomics, memory intrinsics and inline-assembly indirect outputs identified by LLVM parsed constraints. Struct GEP destinations and globals are recorded separately; globals include per-CPU storage such as `__preempt_count`. Direct stack objects are excluded. Input-only operands and memory clobbers do not identify a write destination. Unknown/untyped destinations and hidden assembly stores can still be missed. This does not infer write authority.',
        '- Native-call effects: matching-image native symbols; callee own-body memory effects, inlined API debug scopes and immediate named API calls. An inlined scope records use of an API family, not an executed operation or a paired region. `may_write` includes calls with unknown effects; callee bodies beyond that immediate native import are not traversed. This is not a transitive effect or non-sleeping proof. Indirect targets remain explicit.', '',
        '## Per-idiom function counts', '',
        '| Idiom | All current roots | Rejected at any build/load stage | Rejected at load |',
        '| --- | ---: | ---: | ---: |']
    for idiom, count in sorted(counts.items(), key=lambda item: (-item[1], item[0])):
        lines.append(f"| `{idiom}` | {count} | {sum(idiom in r['idioms'] for r in rejected)} | {sum(idiom in r['idioms'] for r in loads)} |")
    lines += ['', '## Agreement with actual first verifier failures', '',
        f"Supported structural association: **{agreement}** comparable load rejections. **{supported['unclassified']}** other load diagnoses do not identify a unique measured idiom and are excluded from that denominator. Atomic/store log endings are incomplete diagnostics. Agreement is not proof of the cause or of detector completeness.", '',
        'Native permission checks require the exact denied callee in the census direct-native-call list. Container offsets require container/list evidence; readonly writes require a field/global/escape/mutating-call site; pointer-integer failures require pointer tagging/container evidence. Other messages remain unclassified. Cohort drift, imported closures and erased source evidence can cause disagreement.', '',
        '| First verifier failure | Agreement | Disagreement | Unclassified |',
        '| --- | ---: | ---: | ---: |']
    for failure in sorted({key[0] for key in classes}):
        lines.append(f"| `{failure}` | {classes[failure, 'agreement']} | {classes[failure, 'disagreement']} | {classes[failure, 'unclassified']} |")
    lines += ['', '### Disagreements to inspect', '',
        'All mismatches are retained here. The existing `typed_container_offset` group also includes indexed fields and positive offsets, beyond the negative-offset/list detector. Pointer math can occur in imported callees or use arithmetic without a measured tag/container form. Resolved indirect calls can name native targets absent from this direct-call census. These are measurement limitations to investigate, not evidence that a verifier design already handles them.', '',
        '| First failure | Current roots without matching evidence |', '| --- | --- |']
    for failure in sorted({r['outcome']['first_failure'] for r in loads if r['crosscheck']['status'] == 'disagreement'}):
        mismatches = [r['function'] for r in loads if r['outcome']['first_failure'] == failure and r['crosscheck']['status'] == 'disagreement']
        lines.append(f"| `{failure}` | {', '.join('`' + name + '`' for name in mismatches)} |")
    lines += ['', '## Designs with completed paired pilots', '',
        'Coverage is scoped to the source bodies actually admitted and exercised. A narrow read/predicate design does not handle an entire census family. These separate pilot runs do not change the whole-cohort headline.', '',
        '| Proven subset | Current functions with all observed idioms covered | Scope / evidence |',
        '| --- | --- | --- |']
    for design in design_rows:
        lines.append(f"| {design['design']} | {', '.join('`' + n + '`' for n in design['current_functions'] if n in complete)} | {design['scope']} [{Path(design['evidence']).stem}](../../{design['evidence']}) |")
    lines += ['', f"Recomputed complete observed-set coverage: **{len(complete)} current functions**, including **{len(prior_loads)} recorded prior load rejections**. The latter are separate pilot outcomes, not a rerun of the whole cohort.", '',
        *designs['unproven'], '', '## Greedy design coverage', '',
        f"Eligible: **{summary['coverage_model_functions']}** current-name roots with a recorded load rejection and at least one observed idiom. Compilation barriers and unmeasured roots are excluded. Each function requires its entire observed candidate set; no universally handled set is inferred from admitted examples.", '',
        'Conditional model: **handle idiom set S → N more functions have every recorded candidate idiom handled**. Start with only the scoped pilot coverage above; S is the cumulative union of the added idioms through that row. This ranks coverage, **not predicted passes**: missing idioms, authority, signature constraints and other verifier obligations can still block a function. Bundles maximize additional covered functions per added idiom (unit design cost); a real design may cost more. The raw greedy table retains each newly covered function.', '',
        '| Round | Added idiom set | More functions | Cumulative covered | Covered with first-failure support |',
        '| --- | --- | ---: | ---: | ---: |']
    if prior_loads:
        lines.append(f"| 0 | Scoped proven pilots above | {len(prior_loads)} | {len(prior_loads)} | {sum(r['function'] in prior_loads and r['crosscheck']['status'] == 'agreement' for r in loads)} |")
    for index, step in enumerate(steps, 1):
        lines.append(f"| {index} | {', '.join('`' + i + '`' for i in step['added'])} | {step['more_functions']} | {step['covered']} | {step['first_failure_supported']} |")
    lines += ['', '## Allocation result locations', '',
        'Direct allocator-call SSA flows are listed below; debug-scope-only inlined allocator detections have no recoverable allocator-result SSA value in this report. Sinks name the accessed struct and index path, stack storage, global, return, or receiving call. They do not establish lifetime or transfer of ownership. An empty sink list means no observed sink, not a proven lack of escape.', '',
        '| Function | Allocator | Observed result sinks |', '| --- | --- | --- |']
    for r in records:
        for allocation in r.get('allocation_sinks', []):
            lines.append(f"| `{r['function']}` | `{allocation['callee']}` | {', '.join('`' + sink + '`' for sink in allocation['sinks']) or 'None detected'} |")
    lines += ['', '## Per-function idiom sets: rejected roots', '',
        'Every joined root rejected before workload is listed below. `joined-idioms.json` retains instruction sites, source locations, native callees/effects, allocation sinks and loop SCEVs. Workload-only unexercised roots are not verifier rejections.', '',
        '| Function | First stage / failure | Observed idiom set |', '| --- | --- | --- |']
    for r in rejected:
        outcome = r['outcome']
        reason = (outcome['first_failure_stage'] + '/' + outcome['first_failure']).replace('|', '/').replace('\n', ' ')[:180]
        lines.append(f"| `{r['function']}` | {reason} | {', '.join('`' + i + '`' for i in r['idioms']) or 'None detected'} |")
    lines += ['', '## Unmeasured current roots', '', ', '.join('`' + name + '`' for name in unknown) or 'None.', '',
              'No whole-cohort rerun or rollout is claimed. Scoped pilot execution is recorded above; arena compat isolates, not verifies.', '']
    return summary, '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--canonical-manifest', type=Path, default=Path(__file__).with_name('canonical.json'))
    parser.add_argument('--outcomes-archive', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--build', type=Path, default=ROOT / '.build/m2-idiom-census')
    parser.add_argument('--reuse-census', action='store_true')
    parser.add_argument('--publish', action='store_true')
    args = parser.parse_args()
    manifest, names = selection(args.canonical_manifest)
    raw = args.out.resolve(); raw.mkdir(parents=True, exist_ok=True)
    with tarfile.open(args.outcomes_archive) as archive:
        outcome_text = archived_table(archive, 'report/end-to-end.tsv')
        prior = json.loads(archived_table(archive, 'report/summary.json'))
    outcomes = list(csv.DictReader(outcome_text.splitlines(), delimiter='\t'))
    (raw / 'latest-end-to-end.tsv').write_text(outcome_text)
    (raw / 'latest-summary.json').write_text(json.dumps(prior, indent=2) + '\n')
    (raw / 'canonical.json').write_text(json.dumps(manifest, indent=2) + '\n')
    if not args.reuse_census:
        args.build.mkdir(parents=True, exist_ok=True)
        plugin = args.build.resolve() / 'census.so'
        flags = shlex.split(subprocess.check_output(['llvm-config-18', '--cxxflags', '--ldflags', '--libs', 'core', 'analysis', 'passes'], text=True))
        command = ['clang++-18', '-fPIC', '-shared', str(ROOT / 'tools/componentizer/idioms/census.cpp'), '-o', str(plugin), *flags, '-Wl,-z,defs']
        with (raw / 'build.log').open('w') as log:
            subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True)
        (raw / 'selection.txt').write_text('\n'.join(names) + '\n')
        env = {**os.environ, 'EBPFOS_IDIOM_COHORT': str(raw / 'selection.txt'),
               'EBPFOS_IDIOM_NATIVE_SYMBOLS': manifest['native_addresses'],
               'EBPFOS_IDIOM_OUT': str(raw / 'census.json')}
        command = ['opt-18', '-load-pass-plugin=' + str(plugin), '-passes=ebpfos-idiom-census', '-disable-output', manifest['ir']]
        (raw / 'census-command.json').write_text(json.dumps(command, indent=2) + '\n')
        with (raw / 'census.log').open('w') as log:
            subprocess.run(command, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
    census = json.loads((raw / 'census.json').read_text())
    summary, markdown = report(census, manifest, names, outcomes, prior, raw)
    (raw / 'IDIOMS.md').write_text(markdown)
    if args.publish:
        Path(__file__).with_name('IDIOMS.md').write_text(markdown)
    print(json.dumps({k: summary[k] for k in ['cohort_functions', 'census_functions', 'joined', 'unmeasured', 'load_rejected', 'crosscheck']}))


if __name__ == '__main__':
    main()
