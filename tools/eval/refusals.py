"""Inventory refusal diagnostics and match them to retained function failures.

This is a report reader, never an admission screen. Unmatched diagnostics are
unattributed, not zero affected functions. Site matches are textual evidence,
not proof that the source file was used to build a retained compiler.
"""
import argparse
import ast
from collections import Counter, defaultdict
import csv
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
import gzip
import json
import os
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
ROOTS = ('tools/componentizer', 'runtime/link', 'runtime/aot', 'tools/aot', 'tools/eval')
CPP = re.compile(r'throw\s|report_fatal_error|emitError|\b(?:refuse|reject|fail)\s*\(|'
                 r'errs\(\).*|\b(?:reason|status|error|failure|refusal)\s*=\s*"|\{"reason",|'
                 r'\breturn\s+-E[A-Z0-9_]+')
LITERAL = re.compile(r'"((?:[^"\\]|\\.)*)"|\'((?:[^\'\\]|\\.)*)\'')


from tools.eval.whole_image.running_coverage import read


def literals(text):
    values = []
    for match in LITERAL.finditer(text):
        value = match[1] if match[1] is not None else match[2]
        value = value.replace('\\n', '').replace('\\t', ' ').strip()
        if len(value) >= 8 and re.search('[a-zA-Z]', value):
            values.append(value)
    return values


def sites():
    for root in ROOTS:
        for path in sorted((ROOT/root).rglob('*')):
            if path.suffix not in {'.py', '.cpp', '.h', '.c'} or any(
                    p.startswith('test') or p in {'fixtures', '__pycache__'} for p in path.relative_to(ROOT).parts):
                continue
            text = path.read_text()
            lines = text.splitlines()
            selected = {}
            if path.suffix == '.py':
                tree = ast.parse(text)
                for node in ast.walk(tree):
                    if isinstance(node, ast.Raise) and node.exc is not None:
                        selected[node.lineno] = ast.get_source_segment(text, node)
                    elif isinstance(node, (ast.Assign, ast.AnnAssign)):
                        targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                        names = [n.id for target in targets for n in ast.walk(target) if isinstance(n, ast.Name)]
                        if {'reason', 'refusal'} & set(names):
                            selected[node.lineno] = ast.get_source_segment(text, node.value)
                    elif isinstance(node, ast.Call) and any(k.arg == 'reason' for k in node.keywords):
                        selected[node.lineno] = ast.get_source_segment(text, next(k.value for k in node.keywords if k.arg == 'reason'))
            else:
                for number, line in enumerate(lines, 1):
                    if not line.lstrip().startswith(('//', '/*', '*', '#')) and CPP.search(line):
                        if 'errs()' in line and not re.search(r'throw|return\s+[1-9]|refus|reject|violat', '\n'.join(lines[number-1:number+2]), re.I):
                            continue
                        assignment = re.search(r'\b(?:reason|status|error|failure|refusal)\s*=\s*(".*)', line)
                        if assignment:
                            line = assignment[1]
                        if literals(line):
                            selected[number] = line.strip()
                        elif ('throw ' in line or 'report_fatal_error' in line or 'emitError' in line or
                              re.search(r'\breturn\s+-E[A-Z0-9_]+', line)):
                            selected[number] = line.strip()
            for number, source in sorted(selected.items()):
                yield dict(site=str(path.relative_to(ROOT))+':'+str(number),
                           path=str(path.relative_to(ROOT)), line=number,
                           reason=' | '.join(literals(source)) or source.strip(),
                           source=' '.join(source.split()))


def events(config):
    """Yield complete recorded failures, preserving the source-function scope."""
    for cohort, paths in config.get('native', {}).items():
        for path in paths:
            path = Path(path)
            if not path.exists():
                continue
            for row in json.loads(read(path)):
                # Discovery contains optional table-analysis barriers and
                # source-name keys. Those are not the component's refusal.
                text = json.dumps({key: row[key] for key in ('reason', 'targets') if key in row}, sort_keys=True)
                logs = Path(row.get('logs', ''))
                if row.get('reason') == 'source extraction refused component' and logs.is_file():
                    body = read(logs)
                    ordinal = row.get('census_local_index')
                    marker = 'COMPONENT '+str(ordinal)+' ' if ordinal is not None else None
                    if marker and marker in body:
                        text += body.split(marker, 1)[1].split('\nCOMPONENT ', 1)[0]
                elif row.get('command') and logs.is_dir():
                    for recipe in logs.glob('*.json'):
                        try:
                            if json.loads(read(recipe)) == row['command']:
                                log = recipe.with_suffix('.log')
                                if log.is_file():
                                    text += read(log)
                        except (OSError, ValueError):
                            pass
                reasons = {row['reason']} if row.get('reason') else set()
                reasons.update(t['reason'] for t in row.get('targets', []) if t.get('reason'))
                yield cohort, set(row['members']), text, str(path), reasons
    for cohort, folders in config.get('components', {}).items():
        for folder in folders:
            for path in sorted(Path(folder).glob('components/*.json.gz')):
                row = json.loads(read(path))
                if row.get('failure'):
                    yield cohort, set(row['members']), json.dumps(row['failure']), str(path), set()
    for cohort, paths in config.get('compilation', {}).items():
        for source in paths:
            for row in json.loads(read(source)):
                failure = row.get('failure')
                if failure:
                    yield cohort, set(row['members']), json.dumps(failure), str(source), set()
    for cohort, spec in config.get('w2_runtime', {}).items():
        from tools.eval.whole_image.running_coverage import native_loader_diagnostics
        diagnostics = native_loader_diagnostics(spec)
        for row in json.loads(read(spec['tiers']))['functions']:
            for copy in row['copies']:
                load = copy.get('load')
                if not load or load['tier'] != row['tier']:
                    continue
                source = spec['tiers']
                if row['tier'] == 'native':
                    text = load.get('native_rejection') or load.get('verifier_log') or ''
                    recorded = diagnostics.get(load['target'])
                    if recorded and recorded['error'] == load.get('native_error'):
                        text, source = recorded['diagnostic'], recorded['evidence']
                else:
                    text = load.get('rejection') or ''
                if text:
                    yield cohort, {row['function']}, text, source, set()
    for cohort, folders in config.get('aot', {}).items():
        for folder in folders:
            for path in sorted(Path(folder).glob('batch-*/objects/functions.csv')):
                for row in csv.DictReader(path.open()):
                    if row.get('reason'):
                        yield cohort, {row['function']}, row['reason'], str(path), {row['reason']}
    for cohort, paths in config.get('decisions', {}).items():
        for source in paths:
            for row in csv.DictReader(Path(source).open()):
                if row.get('reason'):
                    yield cohort, {row['function']}, row['reason'], str(source), {row['reason']}
    for cohort, folders in config.get('aot_raw', {}).items():
        for folder in folders:
            for path in sorted(Path(folder).glob('batch-*/run/objects/loads.csv.gz')):
                stderr = path.parent.parent/'export.stderr.gz'
                body = read(stderr) if stderr.exists() else ''
                diagnostics, previous = [], 0
                for match in re.finditer(r'^load (object-\d+\.o): (-?\d+)$', body, re.M):
                    diagnostics.append(body[previous:match.end()])
                    previous = match.end()
                failures = [r for r in csv.DictReader(read(path).splitlines()) if r.get('load_error') != '0']
                for ordinal, row in enumerate(failures):
                    text = diagnostics[ordinal] if len(failures) == len(diagnostics) else ''
                    yield cohort, {row['function']}, text+json.dumps(row), str(path), set()
                exports = path.with_name('objects.csv.gz')
                if exports.exists():
                    for row in csv.DictReader(read(exports).splitlines()):
                        if row['error'] != '0':
                            yield cohort, {row['function']}, 'jit_errno_'+row['error'], str(exports), {'jit_errno_'+row['error']}


def disposition(row):
    path, text = row['path'], row['reason'].lower()
    if row.get('classification'):
        return row['classification'], row['action'], row['design_reason']
    if text.startswith(('usage:', 'trusted-component [--catalog]', 'native-targets image_btf',
                        'census-unit lowered_bc', 'component-rebuild-inventory ')):
        return 'diagnostic', 'retain', 'Command usage for absent or malformed invocation; no supplied compiled function is selected or refused here.'
    if path in {'tools/aot/census_report.py', 'runtime/link/image_native.py',
                'tools/componentizer/whole_kernel/global_ref_audit.cpp',
                'tools/componentizer/whole_kernel/extern_use_audit.cpp',
                'tools/eval/whole_image/report.py'}:
        return 'diagnostic', 'retain', 'This reader reports recorded objects or failures. It does not feed an eligibility selection into compilation, program loading or image linking.'
    if path == 'tools/aot/jit.py' and 'unsupported native function placement' in text:
        return 'policy', 'removed', 'Native ELF section placement belongs to Kbuild and objtool.'
    if path == 'tools/aot/manifest.py' and ('no native function' in text or 'ambiguous native function' in text):
        return 'duplicated', 'removed', 'The final ELF linker binds definitions; absent native text permits a new JIT definition.'
    if path == 'tools/componentizer/whole_kernel/native_targets.cpp' and 'native btf entry' in text:
        return 'necessary', 'retain', 'A live entry transaction must identify the original function being replaced. AOT has no such target requirement.'
    if path == 'tools/aot/export.py' and 'source/image kernel configurations differ' in text:
        return 'necessary', 'retain', 'A1 observed a boot failure from mismatched source/image member offsets; see tools/aot/test_export.py.'
    if path == 'tools/componentizer/native_set/kernel_global_storage_pass.cpp' and 'live linux allocation lacks real kernel storage' in text:
        return 'necessary', 'retain', 'P4: unbound mutable Linux storage must not silently become a private BPF map. The compiler must preserve the original allocation; see typed_kernel_globals.h:unboundKernelStorage.'
    if path == 'tools/componentizer/idioms/percpu_symbol_types.h' and 'initializer violates field obligation' in text:
        return 'diagnostic', 'retain fact boundary', 'Optional stronger per-CPU field binding needs a real initializer witness. This diagnostic continues without that binding; the independently checked current_task producer remains available. It is not itself a terminal function refusal, and a textual match must not be counted as its sole cause.'
    if path == 'tools/componentizer/plan/x86_ir_pass.cpp' and 'layout mismatch' in text:
        return 'necessary', 'retain', 'P4: lifted instructions must retain the source storage width and layout; metadata mismatch cannot authorize different machine effects.'
    if path == 'runtime/link/image_source.py' and text == 'compiler refused component':
        return 'necessary', 'retain', 'Records the actual failing compiler command and diagnostic; this wrapper does not predict emission or replace a verifier verdict.'
    # A lexical hit does not establish reachability from the production entry,
    # or that a failed optional lowering refuses the function. Keep that review
    # explicit; never auto-label every compiler check safe to retain or delete.
    return 'unreviewed', 'pending', 'Requires call-path and safety-property review; no necessity or removal claim from a keyword match.'


def write(path, rows):
    with Path(path).open('w') as stream:
        writer = csv.DictWriter(stream, list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def inventory(config, output):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    rows = list(sites())
    reviews = {(r['path'], r['reason']): r for r in config.get('site_reviews', [])}
    for row in rows:
        review = reviews.get((row['path'], row['reason']))
        if review:
            row.update({key: value for key, value in review.items()
                        if key not in {'path', 'reason'}})
    # Include the exact deleted screens beside current sites. Config owns
    # their source revision and wording, rather than inventing current lines.
    rows.extend(config.get('removed_sites', []))
    rows.extend(config.get('additional_sites', []))
    index_by_needle, index_by_exact = defaultdict(set), defaultdict(set)
    for index, row in enumerate(rows):
        for recorded in row.get('recorded_reasons', []):
            index_by_exact[recorded].add(index)
        for needle in row['reason'].split(' | '):
            index_by_exact[needle].add(index)
            # Short words and schema keys match unrelated verifier text. A
            # match must carry a diagnostic phrase, not just a shared token.
            if len(needle) >= 24 and ' ' in needle:
                index_by_needle[needle].add(index)
    print('source scan complete', flush=True)
    hits, evidence = defaultdict(set), defaultdict(set)
    for ordinal, (cohort, names, text, source, reasons) in enumerate(events(config)):
        for reason in reasons:
            for index in index_by_exact[reason]:
                hits[index, cohort].update(names)
                evidence[index, cohort].add(source)
        for needle in index_by_needle:
            if needle not in text:
                continue
            for index in index_by_needle[needle]:
                hits[index, cohort].update(names)
                evidence[index, cohort].add(source)
        if ordinal % 1000 == 0:
            print('read failure record '+str(ordinal), flush=True)
    for index, row in enumerate(rows):
        for cohort, names in row.get('observed_functions', {}).items():
            hits[index, cohort].update(names)
    members, records = [], []
    for index, row in enumerate(rows):
        category, action, property_ = disposition(row)
        record = dict(site=row['site'], reason=row['reason'], classification=category,
                      action=action, role=row.get('role', 'potential source diagnostic'),
                      design_reason=property_)
        for cohort in ['W2', 'component-census', 'AOT']:
            names = sorted(hits[index, cohort])
            record[cohort+'_functions'] = (';'.join(names) if len(names) < 16 else
                                            '@affected-functions.csv:site='+row['site']+';cohort='+cohort) if names else 'unattributed'
            record[cohort+'_count'] = len(names) if names else ''
            for name in names:
                members.append(dict(site=row['site'], cohort=cohort, function=name))
        records.append(record)
    write(output/'inventory.csv', records)
    if members:
        # Keep each extract under the repository's CSV size limit.
        from tools.aot.link import write_tiers
        write_tiers(output/'affected-functions.csv', members)
    return records


def refusal_histogram(tree, output, trusted=None, *, census=None):
    """Every refused definition of the image, grouped by the verifier's own class.

    The export keeps each refused program's terminating diagnostic and the shared
    classifier's class on it (tools/aot/export.py). This reads those records:
    it runs no compiler, verifier or guest, and it names the message that
    occurred most often in each class, so a fix starts from the largest class.

    With `trusted` (the names whose final body is trusted, from the image's own
    placement table), the unit is the definition: a rejected exported entry of
    a definition that ends verified another way is not a trusted definition, so
    the classes add up to the trusted count instead of the entry count.
    """
    tree, output = Path(tree), Path(output)
    if not census and any(tree.glob('raw/verification-kvm/batch-*/run/objects/loads.csv.gz')):
        rows, entries, _ = trusted_classes(tree, output, trusted=trusted)
        return rows, entries
    entries, refused_names = Counter(), set()
    by_class = defaultdict(Counter)
    examples = defaultdict(list)
    def records():
        if census:
            for row in csv.DictReader((Path(census)/'entries.csv').open()):
                yield dict(function=row['function'], tier={'verified': 'verified', 'rejected': 'trusted'}.get(row['status'], 'unknown'),
                           verifier_rejection=dict(cause=row['first_diagnostic'], **{'class': row['first_error_class']})
                           if row['status'] == 'rejected' else None)
        else:
            for path in sorted(tree.glob('inputs/export/batch-*/objects/manifest.json')):
                yield from json.loads(read(path))
    for entry in records():
        entries[entry.get('tier', 'unknown')] += 1
        rejection = entry.get('verifier_rejection')
        if not rejection:
            continue
        # One definition can be exported as several programs (an entry and
        # its body). Count the definition once per class, as the numbers do.
        name = entry['function'].split('__batch_')[0]
        if trusted is not None and name not in trusted:
            continue
        if name in refused_names:
            continue
        refused_names.add(name)
        cause = (rejection.get('cause') or '').splitlines()
        first = cause[0].strip() if cause else ''
        by_class[rejection.get('class') or 'unrecorded'][first] += 1
        if len(examples[rejection.get('class') or 'unrecorded']) < 3:
            examples[rejection.get('class') or 'unrecorded'].append(name)
    rows = []
    for name, messages in sorted(by_class.items(), key=lambda item: -sum(item[1].values())):
        rows.append(dict(**{'class': name, 'definitions': sum(messages.values())},
                         top_cause=messages.most_common(1)[0][0] if messages else '',
                         causes=len(messages), examples='; '.join(examples[name])))
    write(output, rows) if rows else None
    return rows, entries


def cells(value):
    return str(value).replace('|', '\\|').replace('\n', ' ')


def trusted_definitions(tree, rung=None):
    """Names whose final body in the configuration's image are trusted.

    The report must be the one for this tree's own configuration: several
    configurations publish into the same results tree, so the newest report
    anywhere can belong to another configuration's image. The tree names its
    configuration in inputs/measurement.json.
    """
    from tools.aot.link import read_tiers
    from tools.aot.tree import configuration_rung
    if rung is None:
        rung = configuration_rung(tree)
    # The tree keeps its own runs; a measurement may also have published into
    # the checkout, which is where a configuration's results folder lives.
    folders = [Path(tree)/'measure/rungs'/rung, ROOT/'experiments/measure/rungs'/rung] if rung else []
    reports = [path for folder in folders for path in folder.glob('*/stages/aot-boot.csv')]
    if reports:
        from datetime import datetime
        def measured_at(path):
            receipt = path.parent.parent/'result.json'
            timestamp = json.loads(receipt.read_text()).get('timestamp') if receipt.is_file() else None
            return datetime.fromisoformat(timestamp).timestamp() if timestamp else path.stat().st_mtime
        # Historical republication changes file times, not the measured image.
        # Compare both publication locations by the command's original time.
        path = max(reports, key=measured_at)
        return {row['function'] for row in read_tiers(path)
                if row.get('record') == 'function' and row['tier'] == 'trusted'}
    return None


def histogram_table(rows, entries):
    lines = ['| Class | Refused definitions | Distinct causes | Most frequent cause | Examples |',
             '|---|---:|---:|---|---|']
    for row in rows:
        lines.append('| '+' | '.join(cells(row[key]) for key in
                                      ('class', 'definitions', 'causes', 'top_cause', 'examples'))+' |')
    if not rows:
        lines.append('| — | None recorded | — | — | — |')
    lines += ['', 'Recorded entries by tier: '+' '.join(name+' '+str(count)
                                                         for name, count in sorted(entries.items()))+'.']
    return lines


def classify_loads(path):
    """(tier counts, [(function, terminating cause)]) of one loads record.

    A worker process re-imports this module, so the CSV field limit (a verifier
    log is one field well past the default 128 KiB) is set here too.
    """
    from tools.eval.whole_image.verifier_diagnostics import verifier_failure
    from tools.aot.export import csv_rows
    csv.field_size_limit(1 << 30)
    local_entries, found = Counter(), []
    # Verifier logs are quoted multiline CSV fields. splitlines() strips
    # their separators before csv can reconstruct the field, joining the
    # rejection and statistics into one giant, incorrectly classified line.
    for row in csv_rows(path):
        local_entries[row['tier']] += 1
        if row['tier'] != 'trusted':
            continue
        log = row.get('rejection', '')
        cause, _ = verifier_failure(log) if log else ('unrecorded verifier rejection', None)
        found.append((row['function'], cause))
    return local_entries, found


def trusted_classes(tree, output, trusted=None):
    """Classify every trusted body from its own verifier log, not the export note.

    The export keeps the first line its pattern matched, which for a symbol
    whose name contains "invalid" (d_invalidate, invalidate_disk) or for a log
    with an option note ahead of the real line is not the line that ended
    verification. So each trusted body's class is re-extracted here from the
    retained loads record, and the recorded cause is compared with it: a
    mismatch is reported rather than silently preferred.
    """
    from tools.eval.whole_image.verifier_diagnostics import ADMISSION, classify
    # A verifier log is one CSV field and exceeds the default 128 KiB limit.
    csv.field_size_limit(1 << 30)
    tree, output = Path(tree), Path(output)
    recorded = {}
    for path in sorted(tree.glob('inputs/export/batch-*/objects/manifest.json')):
        for entry in json.loads(read(path)):
            rejection = entry.get('verifier_rejection')
            if rejection:
                recorded[entry['function']] = (rejection.get('cause') or '').strip()
    matches = Counter()
    by_class, examples = defaultdict(Counter), defaultdict(list)
    if trusted is None:
        trusted = trusted_definitions(tree)
    seen, entries = set(), Counter()
    folders = sorted(tree.glob('raw/verification-kvm/batch-*/run/objects/loads.csv.gz'))
    # Every verifier log is independent. Each file is read and classified on
    # a worker; the results merge in file order, so the table never depends
    # on completion order.
    # A process, not a thread: the classification is Python-level regex work
    # and holds the interpreter lock, so threads kept one core busy.
    with ProcessPoolExecutor(max_workers=min(os.cpu_count() or 8, max(1, len(folders))),
                             mp_context=get_context('spawn')) as pool:
        results = list(pool.map(classify_loads, folders, chunksize=1))
    for local_entries, found in results:
        entries.update(local_entries)
        for name, cause in found:
            if trusted is not None and name not in trusted:
                continue
            if name in seen:
                continue
            seen.add(name)
            category = classify(cause)
            by_class[category][cause] += 1
            if len(examples[category]) < 3:
                examples[category].append(name)
            # A recorded cause that is still an option note came from an
            # export whose extractor kept the admission line ahead of the
            # terminating one; the log's own line is the classification.
            recorded_cause = recorded.get(name)
            matches['agree' if recorded_cause == cause else
                    'absent' if recorded_cause is None else
                    'admission_note' if ADMISSION.search(recorded_cause) else 'differ'] += 1
    # A private body's diagnostic belongs to its containing load. Preserve
    # that recorded cause for definitions with no independent entry attempt.
    for name in sorted((trusted or set()) - seen):
        cause = recorded.get(name) or 'no terminating verifier diagnostic'
        category = classify(cause)
        by_class[category][cause] += 1
        if len(examples[category]) < 3:
            examples[category].append(name)
        matches['manifest_only' if name in recorded else 'absent'] += 1
    rows = []
    for name, causes in sorted(by_class.items(), key=lambda item: -sum(item[1].values())):
        rows.append(dict(**{'class': name, 'definitions': sum(causes.values())},
                         top_cause=causes.most_common(1)[0][0] if causes else '',
                         causes=len(causes), examples='; '.join(examples[name])))
    write(output, rows) if rows else None
    return rows, entries, matches


def assembly_template_rows(document, definitions):
    """Source forms overlap; each definition has one combined-form signature."""
    templates, memberships, opcodes, failures = [], defaultdict(list), defaultdict(set), set()
    forms = sorted(document['templates'], key=lambda row:
                   (row['asm'], row['constraints'], row['opcodes'], row['status']))
    for form in forms:
        names = sorted(set(form['function_names']) & definitions)
        if not names:
            continue
        label = 'template-%05d' % (len(templates)+1)
        templates.append(dict(template=label, assembly=form['asm'], constraints=form['constraints'],
            mc_opcodes=json.dumps(form['opcodes']), status=form['status'], definitions=len(names),
            sites=sum(form['function_sites'][name] for name in names), examples='; '.join(names[:3])))
        for name in names:
            memberships[name].append(label)
            opcodes[name].update(form['opcodes'])
            if form['status'] != 'decoded':
                failures.add(name)
    rows, groups = [], defaultdict(list)
    for name in sorted(definitions):
        status = ('partial_decode' if name in failures else 'decoded') if memberships[name] else 'no_source_form'
        row = dict(function=name, templates='; '.join(memberships[name]),
                   mc_opcodes='; '.join(sorted(opcodes[name])), status=status)
        rows.append(row)
        groups[(row['templates'], row['mc_opcodes'], status)].append(name)
    signatures = [dict(templates=key[0], mc_opcodes=key[1], status=key[2],
                       definitions=len(names), examples='; '.join(names[:3]))
                  for key, names in sorted(groups.items(), key=lambda item: (-len(item[1]), item[0]))]
    return templates, rows, signatures


def assembly_template_report(tree, inventory, census, output, *, compilation=None):
    """Join actual MC forms to a completed census or retained compiled Source."""
    if compilation is not None:
        entries = []
        definitions = {row['function'] for row in json.loads(compilation.read_text())
                       if row['stage'] == 'compiled'}
    else:
        trusted = trusted_definitions(tree)
        with (census/'entries.csv').open(newline='') as stream:
            entries = [row for row in csv.DictReader(stream)
                       if row['native_sequence'] == 'True' and row['function'] in trusted]
        definitions = {row['function'] for row in entries}
    document = json.loads(inventory.read_text())
    templates, rows, signatures = assembly_template_rows(document, definitions)
    template_ranks, opcode_ranks = assembly_family_ranking(templates, rows, entries)
    families = sorted([dict(family=row['opcode'], definitions=len(names))
                       for row in document.get('families', [])
                       if (names := set(row['function_names']) & definitions)],
                      key=lambda row: (-row['definitions'], row['family']))
    output.mkdir(parents=True, exist_ok=True)
    from tools.aot.link import write_tiers
    for name, values, fields in [
            ('templates', templates, ['template','assembly','constraints','mc_opcodes','status','definitions','sites','examples']),
            ('definitions', rows, ['function','templates','mc_opcodes','status']),
            ('signatures', signatures, ['templates','mc_opcodes','status','definitions','examples']),
            ('template-ranking', template_ranks, ['template','mc_opcodes','incident_definitions','sole_family_candidates','final_unspec_candidates']),
            ('opcode-ranking', opcode_ranks, ['opcode','incident_definitions','sole_family_candidates','final_unspec_candidates'])]:
        write_tiers(output/(name+'.csv'), values, fieldnames=fields)
    write_tiers(output/'family-ranking.csv', families, fieldnames=['family','definitions'])
    receipt = dict(tree=str(tree), inventory=str(inventory), census=str(census) if census else None,
        compilation=str(compilation) if compilation is not None else None,
        **({'compiled_definitions': len(definitions)} if compilation is not None else
           {'trusted_native_sequence_definitions': len(definitions)}), template_groups=len(templates),
        combined_signatures=len(signatures), no_source_form=sum(row['status']=='no_source_form' for row in rows),
        partial_decode=sum(row['status']=='partial_decode' for row in rows),
        final_unspec_rejections=len({row['function'] for row in entries if 'bpf_unspec#0' in row['first_diagnostic']}),
        unique_expansions=document['unique_expansions'], decode_workers=document['decode_workers'],
        scope='original retained source inline-assembly forms and MC opcodes; no admission, lowering or proof; templates and families can overlap, signatures partition definitions')
    (output/'receipt.json').write_text(json.dumps(receipt, indent=2)+'\n')
    lines = ['# Native-sequence source templates and MC opcodes', '',
        ('Compiled Source definitions: ' if compilation is not None else
         'Trusted definitions with retained native-sequence markers: ')+str(len(definitions))+'. '
        'Source forms describe their own inline assembly; a form is not a proof that it causes the marker or the final rejection. '
        'One definition can appear in several template rows. The combined signatures count every definition exactly once, '
        'including missing source forms and incomplete MC decoding. The ranking tables order single-family candidates: '
        'all decoded nonempty source forms belong to that template or opcode. Empty compiler barriers do not add a machine opcode. '
        'Candidates are upper bounds from source incidence, not admissions or proof that an emitted native marker uses that opcode. '
        'The final-unspec column restricts those candidates to the recorded final marker diagnostic.', '',
        'Full templates, constraints, opcodes, memberships and signatures are in the paginated CSV tables beside this report.', '',
        '| Template | Definitions | Source sites | MC opcodes | Status |', '|---|---:|---:|---|---|']
    for row in sorted(templates, key=lambda row: (-row['definitions'],row['template']))[:30]:
        lines.append('| {template} | {definitions} | {sites} | {mc_opcodes} | {status} |'.format(**row))
    lines += ['', 'Family ranking counts distinct compiled definitions per MC family; families overlap. '
              'These are proof priorities, not verified gains.', '',
              'Source inventory: `'+str(inventory)+'`.',
              'Compilation: `'+str(compilation)+'`.' if compilation is not None else
              'Marker cohort: `'+str(census/'entries.csv')+'`.']
    (output/'analysis.md').write_text('\n'.join(lines)+'\n')
    print(json.dumps(receipt), flush=True)
    return receipt


def assembly_family_ranking(templates, definitions, entries):
    """Rank exclusive source families separately from overlapping incidence."""
    by_template = {row['template']: row for row in templates}
    unspec = {row['function'] for row in entries if 'bpf_unspec#0' in row['first_diagnostic']}
    template_incidence, opcode_incidence = Counter(), Counter()
    template_candidates, opcode_candidates = Counter(), Counter()
    template_unspec, opcode_unspec = Counter(), Counter()
    for row in definitions:
        labels = row['templates'].split('; ') if row['templates'] else []
        opcodes = row['mc_opcodes'].split('; ') if row['mc_opcodes'] else []
        template_incidence.update(labels)
        opcode_incidence.update(opcodes)
        if row['status'] != 'decoded':
            continue
        nonempty = [label for label in labels if json.loads(by_template[label]['mc_opcodes'])]
        if len(nonempty) == 1:
            template_candidates.update(nonempty)
            if row['function'] in unspec:
                template_unspec.update(nonempty)
        if len(opcodes) == 1:
            opcode_candidates.update(opcodes)
            if row['function'] in unspec:
                opcode_unspec.update(opcodes)
    def rank(incidence, candidates, final, key):
        return sorted([dict(**{key: name}, incident_definitions=count,
                            sole_family_candidates=candidates[name], final_unspec_candidates=final[name])
                       for name, count in incidence.items()],
                      key=lambda row: (-row['sole_family_candidates'], -row['incident_definitions'], row[key]))
    forms = rank(template_incidence, template_candidates, template_unspec, 'template')
    for row in forms:
        row['mc_opcodes'] = by_template[row['template']]['mc_opcodes']
    return forms, rank(opcode_incidence, opcode_candidates, opcode_unspec, 'opcode')


def native_call_site(log, pc, offset, functions, markers):
    """Compare function-relative instruction positions before and after loading."""
    from tools.eval.whole_image.subprograms import START, source_name

    missing = dict(logged_function='', relative_pc='', same_relative_pc='')
    starts = list(START.finditer(log))
    if not starts or not pc.isdecimal():
        return missing
    start = starts[-1]
    name = source_name(start[1])
    body = log[start.end():]
    entry = re.match(r'\n(\d+):', body)
    if not name or not entry or not re.search(
            rf'^{pc}: \(85\) call (?:unknown|bpf_unspec)#{offset}\b', body, re.M):
        return missing
    relative = int(pc) - int(entry[1])
    if relative < 0:
        return missing
    symbols = [(section, at, size) for _, symbol, section, at, size in functions if symbol == name]
    same = ''
    if len(symbols) == 1:
        section, at, size = symbols[0]
        same = relative * 8 < size and (section, at + relative * 8) in markers
    return dict(logged_function=name, relative_pc=relative, same_relative_pc=same)


def native_record_report(census, prepared, output):
    """Rank actual retained native records named by first load diagnostics.

    This is diagnostic attribution, not an admission rule. A printed helper
    number is attributed only when it addresses a complete retained record.
    """
    from concurrent.futures import ThreadPoolExecutor
    from functools import lru_cache
    import struct
    import subprocess
    from tools.aot.elf import ELF
    from tools.common import retained_json

    def identity(row):
        return row['object'], row['program'], row['function'], row['first_diagnostic']

    @lru_cache(maxsize=1)
    def logs(batch):
        try:
            rows = retained_json(census/batch/'objects', 'verifications.json')
        except FileNotFoundError:
            return {}
        return {identity(row): row['diagnostic'] for row in rows
                if row.get('diagnostic') and not row.get('log_truncated')}

    output.mkdir(parents=True, exist_ok=True)
    entries = list(csv.DictReader((census/'entries.csv').open()))
    files = json.loads((prepared/'files.json').read_text())
    unmatched = Counter()
    records = []
    definitions = []
    newer_objects = 0
    census_time = (census/'entries.csv').stat().st_mtime
    for row in entries:
        diagnostic = row['first_diagnostic']
        match = re.search(r'(?:unknown|bpf_unspec)#(\d+)', diagnostic)
        if row['status'] != 'rejected' or not match:
            continue
        offset = int(match[1])
        try:
            path = Path(files[row['object']])
            newer_objects += path.stat().st_mtime > census_time
            try:
                program = ELF(path, machine=247)
            except StopIteration:
                program = ELF(path, machine=247, load_symbols=False)
            blob = next(section.data for section in program.sections if section.name == '.bpf.native')
            size = struct.unpack_from('<I', blob, offset+4)[0]
            first, length = struct.unpack_from('<II', blob, offset+16)
            if size < 64 or offset+size > len(blob) or first+length > size:
                raise ValueError('diagnostic offset is not a complete native record')
            native = ELF(blob[offset+first:offset+first+length], load_symbols=False)
            text = next(section.data for section in native.sections if section.name == '.text')
            masks = struct.unpack_from('<HHHH', blob, offset+40)
            metadata = tuple(section.name for section in native.sections
                             if section.header[2] & 2 and section.name != '.text')
            markers = {(index, at) for index, section in enumerate(program.sections) if section.header[2] & 4
                       for at in range(0, len(section.data)-7, 8)
                       if section.data[at] == 0x85 and section.data[at+1] >> 4 == 5 and
                       struct.unpack_from('<i', section.data, at+4)[0] == offset}
            log = logs(row['batch']).get(identity(row), '') if row.get('batch') else ''
            functions = program.functions() if hasattr(program, 'symbols') else ()
            site = native_call_site(log, row.get('instruction', ''), offset, functions, markers)
            records.append((text, masks, metadata))
            definitions.append(dict(function=row['function'], object=str(path), offset=offset,
                                    current_native_markers=len(markers), text=text, **site,
                                    read_mask=masks[0], write_mask=masks[1],
                                    clobber_mask=masks[2], scratch_mask=masks[3],
                                    allocated_metadata='; '.join(metadata)))
        except (KeyError, StopIteration, ValueError, struct.error) as error:
            unmatched[type(error).__name__+': '+str(error)] += 1

    def decode(text):
        result = subprocess.run(['llvm-mc-18', '--triple=x86_64', '--disassemble', '--show-inst'],
            input=' '.join(hex(byte) for byte in text), text=True, capture_output=True)
        operations = re.findall(r'<MCInst #\d+ (\w+)', result.stdout)
        assembly = '; '.join(line.split('# <MCInst', 1)[0].strip()
                             for line in result.stdout.splitlines() if '# <MCInst' in line)
        return text, (('; '.join(operations), assembly) if result.returncode == 0 and operations
                      else ('undecoded: '+result.stderr.strip(), ''))

    with ThreadPoolExecutor(max_workers=os.cpu_count() or 1) as workers:
        decoded = dict(workers.map(decode, dict.fromkeys(text for text, _, _ in records)))
    groups = Counter((decoded[text][0], masks, metadata) for text, masks, metadata in records)
    with (output/'native-records.csv').open('w', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(['candidate_definitions', 'mc_opcodes', 'read_mask', 'write_mask',
                         'clobber_mask', 'scratch_mask', 'allocated_metadata'])
        for (operations, masks, metadata), count in groups.most_common():
            writer.writerow([count, operations, *masks, '; '.join(metadata)])
    with (output/'native-record-definitions.csv').open('w', newline='') as stream:
        fields = ['function', 'object', 'offset', 'current_native_markers', 'mc_opcodes',
                  'assembly', 'read_mask', 'write_mask', 'clobber_mask', 'scratch_mask',
                  'allocated_metadata', 'logged_function', 'relative_pc', 'same_relative_pc']
        writer = csv.DictWriter(stream, fields, lineterminator='\n')
        writer.writeheader()
        for row in definitions:
            operations, assembly = decoded[row.pop('text')]
            writer.writerow(dict(row, mc_opcodes=operations, assembly=assembly))
    receipt = dict(census=str(census), prepared=str(prepared), matching_record_candidates=len(records),
                   same_relative_pc=sum(row['same_relative_pc'] is True for row in definitions),
                   referenced_objects_newer_than_census=newer_objects,
                   unmatched_diagnostics=dict(unmatched), operation_classes=len(groups),
                   scope='Positions compare the logged call with the marker in the current function. '
                         'Loading can shift instructions. Blank comparisons lack usable evidence. '
                         'Coincidence establishes neither loaded bytes nor admission.')
    (output/'receipt.json').write_text(json.dumps(receipt, indent=2)+'\n')
    print(json.dumps(receipt), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, help='site-review config for the inventory')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--tree', type=Path,
                        help='persistent tree: report image loads, or the explicit --census normal loads')
    parser.add_argument('--inline-mc-report', type=Path, help='existing LLVM MC inventory, grouped by source template')
    parser.add_argument('--compilation', type=Path, help='rank retained compiled Source without waiting for load verdicts')
    parser.add_argument('--census', type=Path, help='retained normal census: refusal outcomes or native-sequence cohort')
    parser.add_argument('--native-records', type=Path, help='prepared files.json directory for actual refused native records')
    args = parser.parse_args()
    if args.native_records:
        native_record_report(args.census, args.native_records, args.out)
        return
    if args.inline_mc_report:
        assembly_template_report(args.tree, args.inline_mc_report, args.census, args.out,
                                 compilation=args.compilation)
        return
    if args.tree:
        if args.census:
            rows, entries = refusal_histogram(args.tree, args.out, census=args.census)
            source = ('Normal-load census: `'+str(args.census/'entries.csv')+'`. '
                      'Only completed verifier rejections enter the refusal table; '
                      'incomplete and infrastructure outcomes retain unknown tier.\n\n')
        else:
            rows, entries, matches = trusted_classes(args.tree, args.out)
            source = ('Raw multiline load diagnostics take precedence over retained '
                      'export summaries.\n\n')
        table = '\n'.join(histogram_table(rows, entries))+'\n'
        args.out.with_suffix('.md').write_text(
            '# Refused definitions by final verifier diagnostic\n\n'
            'Trusted definitions: '+str(sum(row['definitions'] for row in rows))+'. '
            'Each definition is counted once. '+source+table)
        print(table, end='')
        if not args.census:
            print('recorded cause: '+' '.join('%s %d' % item for item in sorted(matches.items())))
        return
    inventory(json.loads(args.config.read_text()), args.out)


if __name__ == '__main__':
    main()
