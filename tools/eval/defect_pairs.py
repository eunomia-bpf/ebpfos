"""Recover and replay the retained real-fix manifest on current tree inputs.

Historical parent/fix files are not the lost patch-projected configured IR.
Optional projection uses the actual recorded patch with zero fuzz. Admission
loads both versions normally, without attaching or invoking either one.
Run under the owning persistent tree lock, through the existing job queue.
"""
import argparse
import csv
import gzip
import json
import io
import os
from pathlib import Path
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = Path(__file__).resolve().parents[2]
HERE = ROOT/'experiments/usecases/uc2-agent-self-change/real-bugs'
sys.path.insert(0, str(ROOT))
# Verifier traces are CSV fields; keep the producer's complete diagnostics.
csv.field_size_limit(sys.maxsize)


def retained_plan(tree, inputs=None):
    """Plan normal loads from saved objects; never enter recovery/compilation."""
    tree = tree.resolve()
    inputs = Path(inputs).resolve() if inputs else tree/'inputs/real-fixes'
    pairs = list(csv.DictReader((HERE/'pairs.csv').open()))
    packages = []
    for path in sorted(inputs.rglob('files.json')) if inputs.exists() else []:
        known = json.loads(path.read_text())
        plan = Path(known.get('image.tsv', path.parent/'image.tsv'))
        if not plan.is_file():
            packages.append(dict(files=str(path), functions=[], version=None, plan_status='unavailable'))
            continue
        parts = path.relative_to(inputs).parts
        version = next((v for p in parts for v in ('old', 'new') if p == v or p.startswith(v+'-')), None)
        functions = sorted({line.split('\t')[2] for line in plan.read_text().splitlines() if line})
        packages.append(dict(files=str(path), functions=functions, version=version, plan_status='retained'))
    rows = []
    for pair in pairs:
        for version in ('old', 'new'):
            matches = [p for p in packages if p['version'] == version and pair['function'] in p['functions']
                       and pair['commit'] in p['files']]
            rows.append(dict(pair=pair['pair'], function=pair['function'], commit=pair['commit'],
                version=version, files=[p['files'] for p in matches],
                status='normal-load inputs present' if matches else 'retained objects not yet observed'))
    return dict(inputs=str(inputs), requested_pairs=len(pairs), halves=rows, packages=packages,
        compile=False, scope='Load existing objects on final kernel; missing objects/verdicts stay unknown. No git recovery, projection, producer or source compilation.')


def retention_inputs(tree, destination):
    """Keep compiled objects, loader maps and their data, without copying sources."""
    tree, destination = tree.resolve(), destination.resolve()
    source = tree/'inputs/real-fixes'
    paths = sorted(path for path in source.rglob('*') if path.is_file())
    maps = {path:json.loads(path.read_text()) for path in paths if path.name == 'files.json'}
    files = {path.resolve() for path in paths if path.suffix == '.o'}
    for path, mapping in maps.items():
        files.update(Path(value).resolve() for value in mapping.values())
        files.update(p.resolve() for p in (path.parent/'pools.json',) if p.is_file())
    # These are the recorded outcomes behind missing old/new halves, not
    # another source tree or another compilation input.
    files.update(path.resolve() for path in paths if path.name == 'result.json')
    files.update(source/name for name in ('current-replay.json','current-pairs.csv',
                 'projections.json','recovery.json') if (source/name).is_file())
    def target(path):
        path = path.resolve()
        if path.is_relative_to(source):
            return destination/'real-fixes'/path.relative_to(source)
        if path.is_relative_to(tree):
            return destination/'dependencies'/path.relative_to(tree)
        return destination/'dependencies/external'/str(path).lstrip('/')
    return source,maps,files,target


def retain_inputs(tree, destination, *, dry_run=False):
    source,maps,files,target = retention_inputs(tree,destination)
    summary = dict(source=str(source),destination=str(destination.resolve()),
        loader_maps=len(maps),compiled_objects=sum(path.suffix == '.o' for path in files),
        data_files=len(files),source_bytes=sum(path.stat().st_size for path in files),
        compile=False,copy=not dry_run)
    if dry_run:
        return summary
    def copy(path):
        output = target(path)
        output.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(path,output)
    with ThreadPoolExecutor(max_workers=os.cpu_count() or 1) as workers:
        list(workers.map(copy,sorted(files)))
    # Rebase every loader reference; the archive remains usable after the
    # image restore replaces inputs/. Original source maps stay untouched.
    for path,mapping in maps.items():
        output = target(path)
        output.parent.mkdir(parents=True,exist_ok=True)
        output.write_text(json.dumps({key:str(target(Path(value))) for key,value in mapping.items()},indent=2)+'\n')
    destination.mkdir(parents=True,exist_ok=True)
    (destination/'retention.json').write_text(json.dumps(summary,indent=2)+'\n')
    return summary


def retained_load_requests(plan):
    """One producer map per old/new translation-unit variant, for all pairs."""
    requests = []
    for half in plan['halves']:
        groups = {}
        for name in half['files']:
            path = Path(name)
            parts = path.relative_to(plan['inputs']).parts
            version = next(index for index,part in enumerate(parts)
                           if part == half['version'] or part.startswith(half['version']+'-'))
            variant = '/'.join(parts[:version+1])
            groups.setdefault(variant,[]).append(path)
        for variant,paths in sorted(groups.items()):
            # The producer's export map is its normal-load input. Package and
            # prepared maps are retained alternatives when export is absent.
            path = min(paths,key=lambda p:(0 if p.parent.name == 'export' else
                                          1 if p.parent.name == 'package' else 2,str(p)))
            requests.append(dict(pair=half['pair'],commit=half['commit'],version=half['version'],
                variant=variant,functions=[half['function']],files=str(path)))
    return requests


def report_retained(config):
    """Join saved census rows to every requested pair and producer variant."""
    from collections import Counter, defaultdict
    from tools.common import write_csv
    spec = json.loads(config.read_text())
    plan = json.loads(Path(spec['retained_plan']).read_text())
    origins = json.loads(Path(spec['origins']).read_text())
    census = Path(spec['census'])
    from tools.common import census_diagnostics
    diagnostics = census_diagnostics(census)
    indexed = defaultdict(list)
    for row in diagnostics:
        indexed[(row['object'], row['program'], row['function'])].append(row)
    entries, grouped = [], defaultdict(list)
    for origin in origins:
        key = origin['object'], origin['program'], origin['function']
        for row in indexed.get(key) or [dict(status='unrecorded')]:
            item = {name: origin[name] for name in
                    ('pair', 'commit', 'function', 'version', 'variant', 'object', 'program')}
            item.update(status=row['status'], load_error=row.get('load_error'),
                        first_error_class=row.get('first_error_class'),
                        first_diagnostic=(row.get('first_diagnostic') or '')[:500],
                        log_truncated=row.get('log_truncated'), census=str(census))
            entries.append(item)
            grouped[(str(origin['pair']), origin['version'])].append(item)
    slots = []
    for half in plan['halves']:
        rows = grouped[(str(half['pair']), half['version'])]
        statuses = sorted({row['status'] for row in rows})
        slots.append(dict(pair=half['pair'], function=half['function'], commit=half['commit'],
                          version=half['version'], entry_variants=len(rows),
                          status=statuses[0] if len(statuses)==1 else 'mixed' if statuses else 'unrecorded',
                          recorded_statuses=';'.join(statuses), retained_inputs=int(bool(half['files']))))
    paired = defaultdict(dict)
    for slot in slots:
        paired[str(slot['pair'])][slot['version']] = slot
    pairs = []
    for pair, versions in paired.items():
        row = dict(pair=pair, function=versions['old']['function'], commit=versions['old']['commit'])
        for version in ('old', 'new'):
            row[version+'_status'] = versions[version]['status']
            row[version+'_recorded_statuses'] = versions[version]['recorded_statuses']
            row[version+'_entry_variants'] = versions[version]['entry_variants']
        row['defect_attribution'] = 'unestablished'
        pairs.append(row)
    counts = []
    for unit, rows in (('entry_variant', entries), ('version_slot', slots)):
        for version in ('old', 'new'):
            for status, count in sorted(Counter(r['status'] for r in rows if r['version']==version).items()):
                counts.append(dict(unit=unit, version=version, status=status, count=count))
    out = Path(spec['out']); out.mkdir(parents=True, exist_ok=True)
    for name, rows in (('entries', entries), ('slots', slots), ('pairs', pairs), ('results', counts)):
        write_csv(out/(name+'.csv'), rows)
    summary = dict(requested_pairs=plan['requested_pairs'], version_slots=len(slots),
                   retained_slots=sum(row['retained_inputs'] for row in slots),
                   entry_variants=len(entries), census_rows=len(diagnostics),
                   unmatched_diagnostics=sum(key not in {(r['object'], r['program'], r['function'])
                                                          for r in origins} for key in indexed),
                   counts=counts, census=str(census),
                   scope='Saved normal loads only; infrastructure, incomplete and unrecorded remain unknown. '
                         'Entry variants and requested version slots have separate denominators; '
                         'different old/new failure counts do not establish defect-selective rejection.')
    (out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary))


def load_gap_inventory(record: Path, out: Path):
    """Inventory unresolved version slots without rerunning a cohort."""
    from collections import Counter, defaultdict
    import re

    pairs = list(csv.DictReader((record / "pairs.csv").open()))
    entries = defaultdict(list)
    for row in csv.DictReader((record / "entries.csv").open()):
        entries[row["pair"], row["version"]].append(row)
    rows = []
    selected = []
    for pair in pairs:
        if pair["old_status"] in {"verified", "rejected"} and pair["new_status"] in {"verified", "rejected"}:
            continue
        selected.append(pair)
        for version in ("old", "new"):
            variants = entries[pair["pair"], version]
            if not variants:
                variants = [dict(status="unrecorded", load_error="", first_diagnostic="", object="", program="", census="")]
            for entry in variants:
                status = entry["status"]
                diagnostic = entry["first_diagnostic"]
                symbol = re.search(r"(?:symbol|target|type)[ =:'\"]+([\w.$]+)", diagnostic)
                symbol = symbol.group(1) if symbol else ""
                if status in {"verified", "rejected"}:
                    gap = "NONE"
                elif status == "unrecorded":
                    gap = "NO_VERSION_RECORD"
                elif status == "incomplete":
                    gap = "LOAD_INCOMPLETE"
                elif not diagnostic:
                    gap = "LOAD_DIAGNOSTIC_MISSING"
                elif ".str" in diagnostic:
                    gap = "STRING_LITERAL"
                elif "symbol" in diagnostic:
                    gap = "NATIVE_OR_PROVIDER_SYMBOL"
                elif "call" in diagnostic.lower():
                    gap = "CALL_FORM"
                elif "type" in diagnostic.lower() or "btf" in diagnostic.lower():
                    gap = "TYPE_CORRESPONDENCE"
                else:
                    gap = "LOAD_DIAGNOSTIC_OTHER"
                rows.append(dict(pair=pair["pair"], commit=pair["commit"], function=pair["function"],
                                 version=version, status=status, load_error=entry["load_error"],
                                 gap=gap, symbol=symbol, object=entry["object"],
                                 program=entry["program"], evidence=entry["census"]))
    out.mkdir(parents=True, exist_ok=True)
    for name, values in (("load-gaps.csv", rows), ("unresolved-pairs.csv", selected)):
        with (out / name).open("w") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(values[0]))
            writer.writeheader()
            writer.writerows(values)
    totals = Counter(row["gap"] for row in rows)
    with (out / "load-gap-counts.csv").open("w") as stream:
        writer = csv.writer(stream)
        writer.writerow(("gap", "entry_variants", "version_slots", "pairs"))
        for gap, count in sorted(totals.items()):
            subset = [row for row in rows if row["gap"] == gap]
            writer.writerow((gap, count, len({(row["pair"], row["version"]) for row in subset}),
                             len({row["pair"] for row in subset})))
    return dict(pairs=len(selected), versions=len({(row["pair"], row["version"]) for row in rows}),
                entry_variants=len(rows), gaps=dict(totals))


def producer_load_plan(pairs, components, out, tree=None):
    """Index producer halves without executing or rebuilding a component."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    rows = list(csv.DictReader(Path(pairs).open()))
    versions, requests = [], []
    native, native_names = '', None
    if tree is not None:
        native = str(Path(tree) / 'inputs/native.vmlinux')
        symbols = subprocess.run(['nm', '--defined-only', native],
                                 capture_output=True, text=True)
        if symbols.returncode == 0:
            native_names = {line.split()[-1] for line in symbols.stdout.splitlines()
                            if len(line.split()) >= 2}
    for row in rows:
        folder = Path(components) / row['commit'] / row['source'].replace('/', '_')
        record = folder / 'preparation.json'
        prepared = json.loads(record.read_text()) if record.is_file() else {}
        halves = {half['version']: half for half in prepared.get('halves', [])}
        for version in ('old', 'new'):
            half = halves.get(version, {})
            files = folder / version / 'package/files.json'
            state = half.get('status', 'pending')
            code = {'produced': 'PRODUCED', 'pending': 'PENDING',
                    'no emitted entry': 'NO_EMITTED_ENTRY'}.get(state, 'PRODUCER_ERROR')
            emitted = {entry.get('target', entry.get('program'))
                       for entry in half.get('entries', [])}
            if code == 'PRODUCED' and row['function'] not in emitted:
                code = 'NO_EMITTED_ENTRY'
            producer_stage, producer_result = '', ''
            index = Path(half.get('output', folder / version)) / 'component/extracted/functions-0.tsv'
            if code == 'NO_EMITTED_ENTRY' and index.is_file():
                with index.open() as stream:
                    functions = list(csv.DictReader(stream, delimiter='\t'))
                for function in functions:
                    if function['function'] != row['function']:
                        continue
                    result = index.parent.parent / 'compiled' / function['id'] / 'result.json'
                    if result.is_file():
                        diagnostic = json.loads(result.read_text())
                        producer_stage = diagnostic.get('stage', '')
                        producer_result = str(result)
                        if diagnostic.get('error'):
                            code = producer_stage.upper() + '_ERROR'
            if half.get('error_type') == 'FileNotFoundError':
                code = 'MISSING_PRODUCER_INPUT'
            versions.append(dict(pair=row['pair'], commit=row['commit'],
                                 function=row['function'], version=version,
                                 status=code, error_type=half.get('error_type', ''),
                                 producer_stage=producer_stage, producer_result=producer_result,
                                 native=native, native_function_present=('' if native_names is None
                                                                       else int(row['function'] in native_names)),
                                 preparation=str(record), files=str(files)))
            identity = 'DF%03d-%s' % (int(row['pair']), version)
            requests.append(dict(id=identity, baseline=identity,
                                 family='upstream-fix-pair', pair=int(row['pair']),
                                 commit=row['commit'], version=version,
                                 functions=[row['function']],
                                 files=half.get('files', '') if code == 'PRODUCED' else ''))
    with (out / 'producer-versions.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, lineterminator='\n', fieldnames=list(versions[0]) if versions else
                                ['pair', 'commit', 'function', 'version', 'status',
                                 'error_type', 'producer_stage', 'producer_result',
                                 'native', 'native_function_present',
                                 'preparation', 'files'])
        writer.writeheader()
        writer.writerows(versions)
    (out / 'component-site-config.json').write_text(json.dumps(
        dict(kernel='kernel', requests=requests), indent=2) + '\n')
    counts = {}
    for row in versions:
        counts[row['status']] = counts.get(row['status'], 0) + 1
    print(json.dumps(counts, sort_keys=True))
    return versions


def retained_fix_text(tree, commit, relative):
    path = Path(tree) / 'inputs/real-fixes' / commit / relative
    compressed = Path(str(path) + '.gz')
    if compressed.is_file():
        return gzip.decompress(compressed.read_bytes()).decode()
    if path.is_file():
        return path.read_text()
    return None


def retained_fix_patch(tree, commit, source):
    import re

    text = retained_fix_text(tree, commit, 'change.patch')
    if text is None:
        return None
    header = f'diff --git a/{source} b/{source}\n'
    return ''.join(section for section in re.split(r'(?=^diff --git )', text,
                                                   flags=re.MULTILINE)
                   if section.startswith(header))


def retained_fix_hunks(patch):
    import re

    groups = []
    current = None
    before = after = 0

    def finish():
        nonlocal current
        if current is not None:
            a, b, old_count, new_count = current
            groups.append((a if old_count else max(0, a - 1), old_count,
                           b if new_count else max(0, b - 1), new_count))
            current = None

    for line in patch.splitlines():
        match = re.match(r'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@', line)
        if match:
            finish()
            before, after = int(match.group(1)), int(match.group(3))
        elif line.startswith(' '):
            finish()
            before += 1
            after += 1
        elif line.startswith('-') and not line.startswith('---'):
            if current is None:
                current = [before, after, 0, 0]
            current[2] += 1
            before += 1
        elif line.startswith('+') and not line.startswith('+++'):
            if current is None:
                current = [before, after, 0, 0]
            current[3] += 1
            after += 1
        elif line.startswith('diff --git '):
            finish()
    finish()
    return groups


def source_line_correspondence(compiled, historical, line):
    import difflib

    if compiled == historical:
        return line, 'EXACT_FILE'
    current = compiled.splitlines(keepends=True)
    previous = historical.splitlines(keepends=True)
    for block in difflib.SequenceMatcher(None, current, previous,
                                       autojunk=False).get_matching_blocks():
        if block.a <= line - 1 < block.a + block.size:
            text = ''.join(current[block.a:block.a + block.size])
            if compiled.count(text) == historical.count(text) == 1:
                return block.b + line - block.a, 'MATCHED_LINES'
    return None, 'TYPE_CORRESPONDENCE'


def defect_replay_report(replays, record, out, dry_run=False, tree=None):
    tree = Path(tree or '/workspaces/store/trees/edit-loop-native')
    """Join retained verdicts with direct replays and report changed-line locations."""
    import re
    from concurrent.futures import ThreadPoolExecutor
    from verifier.tools.componentizer.effects import sites

    record, out = Path(record), Path(out)
    version_map_path = record / "retained-version-correspondence.csv"
    version_map = {row["files"]: row["source_version"] for row in csv.DictReader(version_map_path.open())} if version_map_path.is_file() else {}
    baseline = record.parent / "real-bugs/final-isolation-20261122"
    pairs = list(csv.DictReader((baseline / "pairs.csv").open()))
    producer = list(csv.DictReader((record / "producer-versions.csv").open()))
    selected = {row["pair"] for row in producer}
    versions = {}
    retained_versions = {}
    for entry in csv.DictReader((baseline / 'entries.csv').open()):
        retained_versions.setdefault((entry['pair'], entry['version']), []).append(entry)
    for replay in replays:
        for row in sites.collect(Path(replay))["versions"]:
            origin = row["origin"]
            source_version = version_map.get(origin.get("files"))
            if source_version:
                origin = dict(origin, recorded_version=origin["version"], version=source_version)
                row = dict(row, origin=origin)
            versions[(str(origin["pair"]), origin["version"])] = row
    kernel = Path("kernel").resolve()

    

    def gaps(row):
        key = (row["pair"], row["version"])
        version = versions.get(key)
        result = dict(pair=row["pair"], commit=row["commit"], function=row["function"],
                      version=row["version"], producer_status=row["status"],
                      verdict=version.get("verdict", "incomplete") if version else "inputs_unavailable",
                      load_error=version.get("load_error") if version else None,
                      gap="NONE", symbol="", evidence=row["preparation"])
        if row["status"] != "PRODUCED":
            result["gap"] = {"NO_EMITTED_ENTRY": "SOURCE_ENTRY", "CODEGEN_ERROR": "CODEGEN"}.get(
                row["status"], "TYPE_CORRESPONDENCE")
            log = Path(row["preparation"]).parent / row["version"] / "component/frontend.log"
            if log.is_file():
                for line in log.read_text(errors="replace").splitlines():
                    if "error:" in line:
                        match = re.search(r"(?:identifier|type name|named|of|function) '([^']+)'", line)
                        result["symbol"] = match.group(1) if match else ""
                        result["evidence"] = str(log)
                        break
            if row['status'] == 'CODEGEN_ERROR':
                compiled = (Path(row['preparation']).parent / row['version'] /
                            'component' / 'compiled')
                for error_file in sorted(compiled.glob('*/result.json')):
                    diagnostic = json.loads(error_file.read_text()).get('error', '')
                    match = re.search(r'call to (?:function )?[\x27\x22]?([A-Za-z_][\w.$]*)',
                                      diagnostic)
                    if match:
                        result.update(symbol=match.group(1), evidence=str(error_file))
                        break
        elif version and version.get("verdict") not in ("verified", "rejected"):
            rows = json.loads(Path(version["verdict_file"]).read_text()) if Path(version["verdict_file"]).is_file() else []
            origin = version["origin"]
            attempt = next((r for r in rows if all(r.get(k) == origin.get(k)
                           for k in ("object", "program", "function"))), {})
            diagnostic = attempt.get("first_diagnostic") or attempt.get("diagnostic", "")
            match = re.search(r"symbol ['\"]?([A-Za-z0-9_.$]+)", diagnostic)
            result["symbol"] = match.group(1) if match else ""
            result["gap"] = ("STRING_LITERAL" if ".str" in diagnostic else
                             "NATIVE_OR_PROVIDER_SYMBOL" if "symbol" in diagnostic else
                             "CALL_FORM" if "call" in diagnostic.lower() else
                             "TYPE_CORRESPONDENCE" if any(x in diagnostic.lower() for x in ("type", "btf")) else
                             "RUNNER_INCOMPLETE" if version.get("verdict") == "incomplete" else
                             "LOAD_DIAGNOSTIC_OTHER")
            result["evidence"] = version["verdict_file"]
        elif version is None:
            result["gap"] = "NO_VERSION_RECORD"
        provider = (version or {}).get("native_provider", "")
        if provider:
            result.update(gap="NATIVE_OR_PROVIDER_SYMBOL", symbol=provider)
        if result["gap"] == "LOAD_DIAGNOSTIC_OTHER":
            guest_log = Path(result["evidence"]).parent.parent / "guest/run/kernel.log.gz"
            if guest_log.is_file():
                with gzip.open(guest_log, "rt", errors="replace") as stream:
                    if any("Out of memory:" in line or "Killed process" in line for line in stream):
                        result["gap"] = "GUEST_OOM"
        return result

    gap_rows = list(map(gaps, producer))
    by_gap = {(r["pair"], r["version"]): r for r in gap_rows}

    def pair_result(pair):
        row = {k: pair[k] for k in ("pair", "commit", "function")}
        for side in ("old", "new"):
            value = versions.get((pair["pair"], side))
            row[side + "_verdict"] = (value["verdict"] if value else
                                      "inputs_unavailable" if pair["pair"] in selected else pair[side + "_status"])
            row[side + "_load_error"] = value.get("load_error", "") if value else ""
            row[side + "_evidence"] = value["verdict_file"] if value else str(baseline / "entries.csv")
            if value is None:
                codes = {entry['load_error'] for entry in
                         retained_versions.get((pair['pair'], side), [])
                         if entry['status'] == row[side + '_verdict']}
                if len(codes) == 1:
                    row[side + '_load_error'] = codes.pop()
            row[side + "_load_gap"] = by_gap.get((str(pair["pair"]), side), {}).get("gap", "NONE")
            legacy = retained_versions.get((str(pair["pair"]), side), [])
            scope = (value or {}).get("refusal_scope")
            if not scope:
                scopes = {sites.refusal_scope(entry.get("first_diagnostic", ""), None) for entry in legacy}
                scope = "PROGRAM" if scopes == {"PROGRAM"} else "UNAVAILABLE"
            row[side + "_refusal_scope"] = scope if row[side + "_verdict"] == "rejected" else "NONE"
        row.update(refused_function="", refused_instruction="", source_file="", compiled_line="",
                   old_line="", old_hunk_start="", old_hunk_count="", new_hunk_start="",
                   new_hunk_count="", changed_hunk="", correspondence="NOT_REFUSED")
        if row["old_refusal_scope"] == "PROGRAM":
            row["correspondence"] = "PROGRAM_LEVEL_REFUSAL"
            return row
        before = versions.get((pair["pair"], "old"))
        if not before or before.get("verdict") != "rejected":
            if row["old_verdict"] == "rejected":
                row["correspondence"] = "RETAINED_LOG_UNAVAILABLE"
            return row
        attempts = json.loads(Path(before["verdict_file"]).read_text())
        origin = before["origin"]
        attempt = next(r for r in attempts if all(r.get(k) == origin.get(k)
                       for k in ("object", "program", "function")))
        instruction = attempt.get("instruction")
        row["refused_instruction"] = instruction if instruction is not None else ""
        active = re.findall(r"Validating ([A-Za-z0-9_.$]+)\(\) func#", attempt.get("diagnostic", ""))
        function = active[-1] if active else pair["function"]
        row["refused_function"] = function
        row["correspondence"] = "NO_INSTRUCTION_LOCATION"
        if instruction is None:
            return row
        functions, raw = sites.program_inputs(before)
        refusal = sites.refusal_location(functions, int(instruction))
        locations = []
        if refusal:
            function = refusal["function"]
            row["refused_function"] = function
            locations = [refusal["source"]]
        coordinates = {(x.get("file"), x.get("line")) for x in locations}
        if len(coordinates) != 1:
            return row
        file, line = coordinates.pop()
        if not file or not line:
            return row
        file = file.removeprefix("/ebpfos/source/").removeprefix(str(kernel) + "/").removeprefix(str(tree / "kernel") + "/")
        row.update(source_file=file, compiled_line=line, correspondence="TYPE_CORRESPONDENCE")
        patch = retained_fix_patch(tree, pair['commit'], file)
        if patch is None:
            return row
        if not patch:
            row.update(changed_hunk=0, correspondence='FILE_UNCHANGED')
            return row
        old = retained_fix_text(tree, pair['commit'], 'old/' + file)
        if old is None:
            return row
        production = by_gap.get((pair["pair"], "old"))
        # The overlay records the actual historical translation unit used by the producer.
        input_path = kernel / file
        overlays = []
        origin_files = before.get("origin", {}).get("files")
        if origin_files:
            overlays.append(Path(origin_files).parent.parent / "source-overlay.json")
        if production:
            preparation = Path(production["evidence"])
            original = next((r for r in producer if r["pair"] == pair["pair"] and r["version"] == "old"), None)
            if original:
                overlays.append(Path(original["preparation"]).parent / "old/source-overlay.json")
        for overlay in overlays:
            if overlay.is_file():
                for root in json.loads(overlay.read_text()).get("roots", []):
                    if str(Path(root.get("name", "")).resolve()) == str(input_path.resolve()):
                        input_path = Path(root["external-contents"])
        if not input_path.is_file():
            return row
        old_line, correspondence = source_line_correspondence(
            input_path.read_text(), old, int(row['compiled_line']))
        if old_line is None:
            return row
        row.update(old_line=old_line, changed_hunk=0, correspondence=correspondence)
        
        for old_start, old_count, new_start, new_count in retained_fix_hunks(patch):
            a, b, c, d = int(old_start), int(old_count or 1), int(new_start), int(new_count or 1)
            if a <= line < a + b:
                row.update(old_hunk_start=a, old_hunk_count=b, new_hunk_start=c,
                           new_hunk_count=d, changed_hunk=1)
                break
        return row

    with ThreadPoolExecutor(max_workers=4) as pool:
        pair_rows = list(pool.map(pair_result, pairs))
    counts = []
    for gap in sorted({r["gap"] for r in gap_rows}):
        members = [r for r in gap_rows if r["gap"] == gap]
        counts.append(dict(gap=gap, version_slots=len(members), pairs=len({r["pair"] for r in members})))
    summary = dict(pairs=len(pair_rows), version_slots=len(gap_rows),
                   fully_decided=sum(r["old_verdict"] in {"verified", "rejected"} and r["new_verdict"] in {"verified", "rejected"} and r["old_load_gap"] == "NONE" and r["new_load_gap"] == "NONE" for r in pair_rows),
                   changed_hunk_pairs=sum(r["changed_hunk"] == 1 for r in pair_rows),
                   correspondence_open=sum(((r['old_verdict'] == 'rejected' and r['changed_hunk'] == '') and r['old_refusal_scope'] != 'PROGRAM' for r in pair_rows)), verdict_pairs=sum(r["old_verdict"] in ("verified", "rejected") and
                                     r["new_verdict"] in ("verified", "rejected") for r in pair_rows), program_level_refusals=sum(r["old_refusal_scope"] == "PROGRAM" for r in pair_rows))
    if not dry_run:
        out.mkdir(parents=True, exist_ok=True)
        for name, rows in (("version-load-gaps.csv", gap_rows), ("version-load-gap-counts.csv", counts),
                           ("pair-verdicts.csv", pair_rows)):
            with (out / name).open("w") as stream:
                writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
        (out / "verdict-summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    if not dry_run:
        summary_path = record / "pre-fix-hunk-count.csv"
        with summary_path.open(newline="") as source:
            totals = next(csv.DictReader(source))
        incomplete = [row for row in pair_rows
                      if row["old_load_gap"] != "NONE" or row["new_load_gap"] != "NONE"]
        open_codes = {"RETAINED_LOG_UNAVAILABLE", "NO_INSTRUCTION_LOCATION",
                      "TYPE_CORRESPONDENCE"}
        unresolved = [row for row in pair_rows
                      if row in incomplete or row["correspondence"] in open_codes]
        totals.update(
            old_rejected=sum(row["old_verdict"] == "rejected" for row in pair_rows),
            old_verified=sum(row["old_verdict"] == "verified" for row in pair_rows),
            old_verdict_open=sum(row["old_verdict"] not in {"rejected", "verified"}
                                 for row in pair_rows),
            pre_refusal_hunk_matches_confirmed=sum(str(row["changed_hunk"]) == "1" for row in pair_rows),
            pre_refusal_hunk_nonmatches_confirmed=sum(str(row["changed_hunk"]) == "0" for row in pair_rows),
            pre_refusal_location_open=summary["correspondence_open"],
            retained_log_unavailable=sum(row["correspondence"] == "RETAINED_LOG_UNAVAILABLE"
                                         for row in pair_rows),
            instruction_index_unavailable=sum(row["correspondence"] == "NO_INSTRUCTION_LOCATION"
                                               and not row["refused_instruction"] for row in pair_rows),
            source_position_unavailable=sum(row["correspondence"] == "NO_INSTRUCTION_LOCATION"
                                             and bool(row["refused_instruction"]) for row in pair_rows),
            unresolved_pairs=len(unresolved),
            final_count=summary["changed_hunk_pairs"],
            final_count_available=int(not summary["correspondence_open"] and not incomplete),
            final_count_scope="CONFIRMED_MATCHES_ONLY",
            all_correspondences_resolved=int(not summary["correspondence_open"] and not incomplete),
            raw_verdict_pairs=summary["verdict_pairs"],
            load_complete_pairs=summary["fully_decided"],
            load_incomplete_pairs=len(incomplete),
            program_level_refusals=summary["program_level_refusals"],
        )
        with summary_path.open("w", newline="") as target:
            writer = csv.DictWriter(target, fieldnames=list(totals))
            writer.writeheader()
            writer.writerow(totals)
        open_path = record / "open-correspondences.csv"
        with open_path.open(newline="") as source:
            reader = csv.DictReader(source)
            fields = reader.fieldnames
            previous = {row["pair"]: row for row in reader}
        open_rows = []
        for row in unresolved:
            entry = previous.get(row["pair"], dict.fromkeys(fields, ""))
            entry.update({name: row[name] for name in fields if name in row})
            entry.update(cause=row["old_load_gap"] if row["old_load_gap"] != "NONE"
                         else row["correspondence"],
                         new_cause=row["new_load_gap"], detail=row["correspondence"],
                         evidence=row["old_evidence"])
            open_rows.append(entry)
        with open_path.open("w", newline="") as target:
            writer = csv.DictWriter(target, fieldnames=fields)
            writer.writeheader()
            writer.writerows(open_rows)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--retained-plan', action='store_true', help='inventory old/new saved object plans without recovery or compilation')
    parser.add_argument('--plan-out', type=Path)
    parser.add_argument('--retained-root', type=Path, help='inventory a previously copied raw/real-fixes directory')
    parser.add_argument('--retain-to', type=Path, help='copy compiled objects and loader inputs here before the image restore')
    parser.add_argument('--loads-out', type=Path, help='join retained old/new load plans as data without compiling or loading')
    parser.add_argument('--report-retained', type=Path, help='join retained census outcomes using this report configuration')
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--summarize-only', action='store_true', help='extract current load causes without compiling or loading again')
    parser.add_argument('--project', action='store_true', help='project actual patches on the current configured source')
    parser.add_argument('--scope-commit', help='derive post-fix component closure using the shared source reader')
    parser.add_argument('--prepare-scope', action='store_true', help='compile every discovered live post-fix holder entry for a later normal-load publication')
    parser.add_argument('--publish-scope', action='store_true', help='publish the post-fix holder package for a selected cgroup and exercise fork controls')
    parser.add_argument('--admit-all', action='store_true', help='attempt all projected fixes on the current configuration')
    parser.add_argument('--admit-commit', help='normally load both versions of one retained fix; never execute either')
    parser.add_argument("--load-gap-record", type=Path)
    parser.add_argument("--load-gap-out", type=Path)
    parser.add_argument('--producer-pairs', type=Path)
    parser.add_argument('--producer-components', type=Path)
    parser.add_argument('--producer-out', type=Path)
    parser.add_argument("--defect-replay", type=Path, nargs="+")
    parser.add_argument("--defect-record", type=Path, default=Path("experiments/usecases/uc2-agent-self-change/defect-pairs-20261128"))
    parser.add_argument("--defect-out", type=Path)
    args = parser.parse_args()
    if args.defect_replay:
        summary = defect_replay_report(args.defect_replay, args.defect_record, args.defect_out or args.defect_record, args.dry_run, tree=args.tree)
        print(json.dumps(summary))
        return
    if args.producer_pairs:
        producer_load_plan(args.producer_pairs, args.producer_components, args.producer_out, args.tree)
        return 0
    if args.load_gap_record is not None:
        print(json.dumps(load_gap_inventory(args.load_gap_record, args.load_gap_out)))
        return
    if args.report_retained:
        if args.dry_run:
            print(json.dumps(dict(report=str(args.report_retained), build=False, guest=False)))
        else:
            report_retained(args.report_retained)
        return
    if args.retained_plan:
        retention = retain_inputs(args.tree,args.retain_to,dry_run=args.dry_run) if args.retain_to else None
        root = args.retained_root or (args.retain_to/'real-fixes' if args.retain_to and not args.dry_run else None)
        plan = retained_plan(args.tree,root)
        if retention:
            plan['retention'] = retention
        if args.loads_out:
            from tools.aot.prepare import combine_load_files
            requests = retained_load_requests(plan)
            plan['load_plans'] = combine_load_files(requests,args.loads_out,dry_run=args.dry_run)
            plan['load_requests'] = requests
        if args.plan_out and not args.dry_run:
            args.plan_out.parent.mkdir(parents=True, exist_ok=True)
            args.plan_out.write_text(json.dumps(plan, indent=2)+'\n')
        print(json.dumps(plan))
        return
    output = args.tree.resolve()/'inputs/real-fixes'
    output.mkdir(parents=True, exist_ok=True)
    pairs = list(csv.DictReader((HERE/'pairs.csv').open()))
    if args.summarize_only:
        summarize(output, pairs, json.loads((output/'projections.json').read_text()),
                  json.loads((output/'current-replay.json').read_text()))
        return
    commits = list(dict.fromkeys(row['commit'] for row in pairs))
    commands = []

    def git(*arguments):
        command = ['git', '-C', str(ROOT/'kernel'), *arguments]
        result = subprocess.run(command, capture_output=True)
        commands.append(dict(argv=command, returncode=result.returncode,
                             stderr=result.stderr.decode(errors='replace')))
        (output/'commands.json.gz').write_bytes(gzip.compress(
            json.dumps(commands, indent=2).encode(), mtime=0))
        return result

    missing = [commit for commit in commits
               if git('cat-file', '-e', commit+'^{commit}').returncode]
    if missing:
        # Fetch objects into the existing kernel repository without changing
        # its branch, index, working source or recorded submodule pointer.
        result = git('fetch', '--no-tags', '--no-write-fetch-head', '--depth=2',
                     'origin', *missing)
        print('historical object fetch returncode', result.returncode, flush=True)
    sources, recovered = {}, []
    for commit in commits:
        folder = output/commit
        folder.mkdir(exist_ok=True)
        parent = git('rev-parse', commit+'^')
        if parent.returncode:
            sources[commit] = dict(status='unavailable', reason=parent.stderr.decode(errors='replace'))
            continue
        parent = parent.stdout.decode().strip()
        patch = git('diff', '--binary', parent, commit)
        names = git('diff', '--name-only', '-z', parent, commit)
        if patch.returncode or names.returncode:
            sources[commit] = dict(status='unavailable', reason='git diff failed')
            continue
        (folder/'change.patch.gz').write_bytes(gzip.compress(patch.stdout, mtime=0))
        files = []
        for encoded in names.stdout.split(bytes([0])):
            if not encoded:
                continue
            name = encoded.decode()
            versions = {}
            for label, revision in [('old', parent), ('new', commit)]:
                result = git('show', revision+':'+name)
                if result.returncode:
                    versions[label] = dict(status='absent', returncode=result.returncode)
                    continue
                target = folder/label/(name+'.gz')
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(gzip.compress(result.stdout, mtime=0))
                versions[label] = dict(status='recovered', file=str(target), bytes=len(result.stdout))
            files.append(dict(path=name, **versions))
        sources[commit] = dict(status='recovered', parent=parent, files=files)
        print('recovered', commit, len(files), 'changed paths', flush=True)
    for pair in pairs:
        source = sources[pair['commit']]
        recovered.append(dict(pair=int(pair['pair']), commit=pair['commit'],
            function=pair['function'], bug_kind=pair['bug_kind'],
            historical_source_status=source['status'],
            historical_parent=source.get('parent'),
            archived_source_applicability=pair['source_applicability'],
            archived_source_footprint_complete=pair['source_footprint_complete'],
            archived_root_directly_changed=pair['root_directly_changed']))
    result = dict(input_kind='historical parent/fix changed files from git',
        archived_configured_IR_recovered=False, pairs=recovered, commits=sources,
        function_pairs=len(pairs), recovered_function_pairs=sum(
            row['historical_source_status']=='recovered' for row in recovered),
        limits='No compile, static-admission, bug-catch, binding or execution result. '
               'Changed files do not supply configured headers, selected holder '
               'roots outside the patch, or the lost archived projection.')
    (output/'recovery.json').write_text(json.dumps(result, indent=2)+chr(10))
    print(json.dumps({key:result[key] for key in
        ['function_pairs','recovered_function_pairs','archived_configured_IR_recovered']}))
    if args.project or args.admit_commit or args.admit_all or args.scope_commit:
        projections = project(args.tree.resolve(), output, result)
        selected = commits if args.admit_all else [next(c for c in commits if c.startswith(args.admit_commit))] if args.admit_commit else []
        history = output/'current-replay.json'
        outcomes = json.loads(history.read_text()) if history.exists() else []
        outcomes = [row for row in outcomes if row['commit'] not in selected]
        for commit in selected:
            if projections[commit]['status']=='projected':
                try:
                    admit(args.tree.resolve(), output, commit, projections[commit], recovered)
                    outcomes.append(dict(commit=commit, stage='completed'))
                except Exception as error:
                    outcomes.append(dict(commit=commit, stage='replay_failed', error=str(error)))
            else:
                outcomes.append(dict(commit=commit, stage='paired_source_unavailable'))
            (output/'current-replay.json').write_text(json.dumps(outcomes, indent=2)+chr(10))
        if selected:
            summarize(output, pairs, projections, outcomes)
        if args.scope_commit:
            commit = next(c for c in commits if c.startswith(args.scope_commit))
            plan_scope(args.tree.resolve(), output, commit, prepare=args.prepare_scope or args.publish_scope)
            if args.publish_scope:
                publish_scope(args.tree.resolve(), output, commit)



def project(tree, output, recovery):
    from tools.aot.outputs import write_if_changed
    from runtime.link.source_projection import project_files
    # tree/kernel is the producer's materialized source, not a git checkout.
    kernel = json.loads((tree/'sync.json').read_text())['head']
    records = {}
    for commit, historical in recovery['commits'].items():
        folder = output/commit/'projection'
        folder.mkdir(exist_ok=True)
        record = folder/'projection.json'
        previous = json.loads(record.read_text()) if record.exists() else {}
        if previous.get('kernel') == kernel:
            records[commit] = previous
            continue
        patch = output/commit/'change.patch'
        write_if_changed(patch, gzip.decompress((output/commit/'change.patch.gz').read_bytes()).decode())
        files = [row['path'] for row in historical.get('files', [])]
        current = dict(kernel=kernel, **project_files(
            {name:tree/'kernel'/name for name in files},patch,folder))
        write_if_changed(record, json.dumps(current, indent=2)+chr(10))
        records[commit] = current
    write_if_changed(output/'projections.json', json.dumps(records, indent=2)+chr(10))
    print('current-context projections', sum(r['status']=='projected' for r in records.values()),
          'of', len(records), 'fixes', flush=True)
    return records


def admit(tree, output, commit, projection, pairs):
    from runtime.link.source_proposal import prepare as compile_proposal
    from runtime.link.image import prepare
    from tools.kvm_guest import guest
    folder = output/commit/'current-admission'
    folder.mkdir(exist_ok=True)
    functions = [r['function'] for r in pairs if r['commit']==commit]
    rows, files, launch = [], {'image-export':tree/'inputs/exporter/image_export'}, []
    for version in ['old', 'new']:
        roots = []
        for name in projection['files']:
            if not name.endswith('.c'):
                continue
            path = Path(name)
            recipe = path.parent/('.'+path.with_suffix('.o').name+'.cmd')
            label = version+'-'+str(len(rows))
            work = folder/label
            work.mkdir(exist_ok=True)
            row = dict(commit=commit, version=version, source=name, functions=functions)
            rows.append(row)
            overlay = work/'source-overlay.json'
            from tools.aot.outputs import write_if_changed
            write_if_changed(overlay, json.dumps(dict(version=0, roots=[dict(type='file',
                name=str(tree/'kernel'/changed), **{'external-contents':str(output/commit/'projection'/version/changed),
                'use-external-name':False}) for changed in projection['files']
                if (output/commit/'projection'/version/changed).is_file()])))
            try:
                entries = compile_proposal(tree, recipe, functions, work, overlay=overlay)
                entries = [{**entry, 'tier':'verified'} for entry in entries]
                prepare(entries, work/'package')
                row.update(stage='packaged', targets=[entry['target'] for entry in entries])
                roots.extend(row['targets'])
                if entries:
                    for artifact in (work/'package').iterdir():
                        if artifact.is_file():
                            files[label+'/'+artifact.name] = artifact
                    launch += ['cd /'+label,
                        '/image-export image.tsv /output/'+label+' > /output/'+label+'.stdout 2> /output/'+label+'.stderr',
                        'echo $? > /output/'+label+'.rc']
                    row['guest_label'] = label
            except Exception as error:
                row.update(stage='compile_or_package_failed', error=str(error))
        rows.append(dict(version=version, selected_roots=sorted(set(roots)),
                         roots_not_packaged=sorted(set(functions)-set(roots))))
    # Load an actual producer control before and after the matrix. No
    # candidate is attached or called by this guest.
    entries = json.loads((tree/'inputs/prepared/entries.json').read_text())
    control = next(entry for entry in entries if entry['target']=='hex_to_bin')
    prepare([{**control, 'tier':'verified'}], folder/'control')
    for artifact in (folder/'control').iterdir():
        if artifact.is_file():files['control/'+artifact.name] = artifact
    def positive(label):
        return ['cd /control', '/image-export image.tsv /output/'+label+
                ' > /output/'+label+'.stdout 2> /output/'+label+'.stderr',
                'echo $? > /output/'+label+'.rc']
    script = chr(10).join(['set +e', *positive('control-before'), *launch,
                            *positive('control-after'), 'echo COMPLETE > /output/complete', ''])
    subprocess.run(['bash', '-n'], input=script, text=True, check=True)
    (folder/'launch.sh').write_text(script)
    guest(folder/'staging', folder/'raw', tree/'inputs/native.bzImage', files, script,
          'admission', memory_mib=2048, retire_staging=True)
    raw = folder/'raw/admission'
    for row in rows:
        if 'guest_label' not in row:continue
        label = row['guest_label']
        row['export_rc'] = int(gzip.decompress((raw/(label+'.rc.gz')).read_bytes()).decode())
        for suffix in ['loads.csv','objects.csv']:
            path = raw/(label+'/'+suffix+'.gz')
            if path.exists():row[suffix] = gzip.decompress(path.read_bytes()).decode()
    controls = {label:int(gzip.decompress((raw/(label+'.rc.gz')).read_bytes()).decode())
                for label in ['control-before','control-after']}
    result = dict(commit=commit, functions=functions, projection=projection,
        repository_commit=subprocess.check_output(['git','-C',ROOT,'rev-parse','HEAD'],text=True).strip(),
        observations=rows, controls=controls,
        counts=json.loads((tree/'inputs/counts.json').read_text()),
        export_receipt=json.loads((tree/'inputs/export/receipt.json').read_text()),
        producer_state=json.loads((tree/'raw/source-state.json').read_text()),
        published_or_executed_bug_versions=0,
        scope='Current-context projection; normal verifier loads only. '
              'No defect attribution, scope binding, execution or rollback claim.')
    (folder/'result.json').write_text(json.dumps(result, indent=2)+chr(10))
    print('normal-admission controls', controls, flush=True)
    for row in rows:
        print({k:v for k,v in row.items() if k not in ['loads.csv','objects.csv']}, flush=True)


def summarize(output, pairs, projections, outcomes):
    """Keep every retained pair, including source/recipe/guest failures."""
    from tools.eval.whole_image.verifier_diagnostics import classify, verifier_failure
    stages = {row['commit']:row['stage'] for row in outcomes}
    table = []
    for pair in pairs:
        commit, function = pair['commit'], pair['function']
        result = output/commit/'current-admission/result.json'
        # A failed rerun can leave the previous result on disk. Keep that raw
        # evidence, but never attribute its loads to the failed attempt.
        data = json.loads(result.read_text()) if (
            stages.get(commit)=='completed' and result.exists()) else {}
        row = {key:pair[key] for key in ['pair','commit','function','bug_kind']}
        row['projection'] = projections[commit]['status']
        row['replay'] = stages.get(commit, 'not_attempted')
        row['repository_commit'] = data.get('repository_commit', '')
        row['producer_kernel'] = data.get('projection', {}).get('kernel', '')
        for version in ['old','new']:
            attempts = [attempt for observation in data.get('observations', [])
                if observation.get('version')==version
                for attempt in csv.DictReader(io.StringIO(observation.get('loads.csv','')))
                if attempt['function']==function]
            passed = sum(attempt['tier']=='verified' for attempt in attempts)
            if attempts:
                status = 'admitted' if passed==len(attempts) else 'partial_admission' if passed else 'load_failed'
            else:
                status = 'no_load_attempt' if data else row['replay']
            row[version+'_status'] = status
            row[version+'_load_attempts'] = len(attempts)
            row[version+'_normal_passes'] = passed
            row[version+'_load_errors'] = ';'.join(a['load_error'] for a in attempts)
            row[version+'_load_tiers'] = ';'.join(sorted({a['tier'] for a in attempts}))
            row[version+'_verified_errors'] = ';'.join(a.get('verified_error','') for a in attempts)
            causes, classes = set(), set()
            for attempt in attempts:
                if attempt['tier']=='verified':
                    continue
                text = attempt.get('rejection', '')
                if int(attempt.get('verified_error') or 0):
                    cause, instruction = verifier_failure(text) if text else ('unrecorded verifier rejection', None)
                    classes.add(classify(cause) if text else 'unrecorded_verifier_rejection')
                    causes.add(cause)
                else:
                    classes.add('load_pipeline')
                    causes.add(text or 'load error '+attempt['load_error'])
            if not attempts:
                observations = [observation for observation in data.get('observations', [])
                                if observation.get('version')==version]
                errors = {observation['error'] for observation in observations if observation.get('error')}
                classes.add('compile_or_package' if errors else 'no_load_attempt')
                causes.update(errors)
                if not errors:
                    causes.add(row['replay'] if not data else 'no packaged load for selected root')
            row[version+'_failure_classes'] = ';'.join(sorted(classes))
            row[version+'_failure_causes'] = '; '.join(sorted(causes))
        old, new = row['old_status'], row['new_status']
        row['pair_outcome'] = ('both_admitted' if old==new=='admitted' else
            'old_load_failed_new_admitted' if old=='load_failed' and new=='admitted' else
            'old_admitted_new_load_failed' if old=='admitted' and new=='load_failed' else
            'both_load_failed' if old==new=='load_failed' else 'incomplete')
        row['defect_attribution'] = 'unestablished'
        row['raw'] = str(result.parent)
        table.append(row)
    stream = io.StringIO()
    writer = csv.DictWriter(stream, list(table[0]), lineterminator=chr(10))
    writer.writeheader();writer.writerows(table)
    from tools.aot.outputs import write_if_changed
    write_if_changed(output/'current-pairs.csv', stream.getvalue())
    print('pair outcomes', {outcome:sum(r['pair_outcome']==outcome for r in table)
          for outcome in sorted({r['pair_outcome'] for r in table})}, flush=True)
    from collections import Counter
    failures = Counter(label for row in table for version in ['old','new']
                       for label in row[version+'_failure_classes'].split(';') if label)
    print('pair-version failure classes',dict(failures.most_common()),flush=True)
    both = [row for row in table if row['pair_outcome']=='both_load_failed']
    # One pair can have different terminal causes on its two versions. Rank
    # distinct pairs per class, then show the associated version denominator;
    # never turn a generic load refusal into a defect-selective catch.
    pair_classes = Counter(label for row in both
        for label in set((row['old_failure_classes']+';'+row['new_failure_classes']).split(';')) if label)
    print('both-load-failed ranking', json.dumps([
        dict(failure_class=label, pairs=count, versions=sum(
            label in row[version+'_failure_classes'].split(';')
            for row in both for version in ['old','new']))
        for label,count in pair_classes.most_common()]), flush=True)
    for label,_ in pair_classes.most_common():
        causes = Counter(row[version+'_failure_causes'] for row in both
            for version in ['old','new'] if label in row[version+'_failure_classes'].split(';'))
        print('both-load-failed causes',label,json.dumps(causes.most_common()),flush=True)

    for row in table:
        if row['pair_outcome'] in ['old_load_failed_new_admitted','old_admitted_new_load_failed']:
            print('unattributed asymmetry',json.dumps({key:value for key,value in row.items()
                if key in ['commit','function','pair_outcome'] or key.endswith(('_failure_causes','_failure_classes'))}),flush=True)


def plan_scope(tree, output, commit, *, prepare=False):
    """Discover all post-fix holders before a scoped publication attempt."""
    from runtime.link.components import Components
    folder = output/commit/'current-admission'
    data = json.loads((folder/'result.json').read_text())
    proposals = [row for row in data['observations']
                 if row.get('version')=='new' and row.get('targets')]
    sources = [folder/row['guest_label']/'source.bc' for row in proposals]
    try:
        source = sources[0]
    except IndexError:
        raise RuntimeError('Post-fix packaging produced no source plan: '+json.dumps([
            row for row in data['observations'] if row.get('version')=='new'])) from None
    work = folder/'scope'
    catalog = Components.discover(source, tree/'inputs/native.vmlinux', work=work,
        reader=tree/'compiler/link-units', changed_members=data['functions'], after_initmem=True,
        source_modules=sources[1:], task_view=True)
    catalog.write(work/'components.json.gz')
    selected = [component for component in catalog.list() if set(data['functions']).intersection(
                component['members']+component.get('source_functions', []))]
    report = dict(commit=commit, functions=data['functions'],
        source=str(source), catalog=str(work/'components.json.gz'), components=selected,
        scope='Post-fix component/inline-holder discovery only; no publication or execution result.')
    (work/'plan.json').write_text(json.dumps(report,indent=2)+chr(10))
    print('post-fix component closure',len(selected),'components',
          sum(len(component['members']) for component in selected),'member instances',flush=True)
    print(json.dumps([dict(id=c['id'],members=c['members'],entry_points=c['entry_points'],
                          native_only_holders=c.get('native_only_holders',[])) for c in selected]),flush=True)
    if prepare:
        from runtime.link.source_proposal import prepare as compile_proposal
        from runtime.link.image import prepare as package, source_copies
        roots = sorted({entry for component in selected for entry in component['entry_points']})
        members = sorted({member for component in selected if component['entry_points']
                          for member in component['members']})
        entries, compilations = [], []
        for index, proposal in enumerate(proposals):
            path = Path(proposal['source'])
            recipe = path.parent/('.'+path.with_suffix('.o').name+'.cmd')
            products = work/('proposal-'+str(index))
            entries.extend(compile_proposal(tree, recipe, members, products,
                overlay=folder/proposal['guest_label']/'source-overlay.json', targets=roots))
            compilations.extend(json.loads((products/'compiled/compilation.json').read_text()))
        # The shared join carries the actual inline-owner observations and
        # binding targets. Retired init members stay in the discovery report.
        entries = source_copies(entries, catalog.catalog)
        entries = [{**entry, 'tier':'verified'} for entry in entries]
        package(entries, work/'package')
        result = dict(commit=commit, roots=roots, compilation=compilations,
            entries=entries, components=selected,
            counts=json.loads((tree/'inputs/counts.json').read_text()),
            export_receipt=json.loads((tree/'inputs/export/receipt.json').read_text()),
            producer_state=json.loads((tree/'raw/source-state.json').read_text()),
            scope='Post-fix holder package only. Normal admission, scoped execution and rollback have not run.')
        (work/'preparation.json').write_text(json.dumps(result,indent=2)+chr(10))
        print('post-fix holder preparation',json.dumps(dict(roots=roots,
            targets=[entry['target'] for entry in entries],
            compilation=[dict(function=r['function'],stage=r['stage']) for r in compilations])),flush=True)



def publish_scope(tree, output, commit):
    """Exercise a real post-fix package; no pre-fix body is ever published."""
    from tools.kvm_guest import guest
    work = output/commit/'current-admission/scope'
    prepared = json.loads((work/'preparation.json').read_text())
    subprocess.run(['make','-f',str(ROOT/'runtime/measure/Makefile'),
                    'T='+str(tree),'all'],cwd=ROOT,check=True)
    files = {'image-link':tree/'toolchain/llvm-bpf/bin/image-link',
             'low-level':tree/'inputs/workloads/low-level'}
    for path in (work/'package').iterdir():
        if path.is_file():files['candidate/'+path.name] = path
    script = chr(10).join([
        'set +e', '/bin/busybox ln -s busybox /bin/sh',
        '/bin/busybox mkdir -p /sys/fs/cgroup',
        '/bin/busybox mount -t cgroup2 none /sys/fs/cgroup 2> /output/setup.stderr',
        'setup=$?; echo "$setup" > /output/setup.rc',
        'if [ "$setup" != 0 ]; then exit 0; fi',
        '/bin/busybox mkdir /sys/fs/cgroup/selected /sys/fs/cgroup/peer',
        '/low-level fork-syscall-cost > /output/baseline.csv 2> /output/baseline.stderr',
        'echo $? > /output/baseline.rc',
        '(echo 0 > /sys/fs/cgroup/peer/cgroup.procs; /low-level fork-syscall-cost > /output/peer.csv 2> /output/peer.stderr; echo $? > /output/peer.rc) &',
        'peer=$!',
        '/image-link --result /output/publication.json --cgroup /sys/fs/cgroup/selected /candidate/image.tsv -- /low-level fork-syscall-cost > /output/selected.stdout 2> /output/selected.stderr',
        'echo $? > /output/selected.rc', 'wait "$peer"',
        '/low-level fork-syscall-cost > /output/restored.csv 2> /output/restored.stderr',
        'echo $? > /output/restored.rc',
        '/bin/busybox dmesg > /output/kernel.log', ''])
    subprocess.run(['bash','-n'],input=script,text=True,check=True)
    (work/'publish.sh').write_text(script)
    raw = tree/'raw/real-fixes'/('scope-'+commit[:12])
    raw.mkdir(parents=True,exist_ok=True)
    guest(work/'staging',raw,tree/'inputs/native.bzImage',files,script,'scope',
          memory_mib=2048,retire_staging=True)
    def read(name):
        return gzip.decompress((raw/'scope'/(name+'.gz')).read_bytes()).decode()
    setup = int(read('setup.rc'))
    result = dict(commit=commit,
        repository_commit=subprocess.check_output(['git','-C',ROOT,'rev-parse','HEAD'],text=True).strip(),
        kernel_image=str(tree/'inputs/native.bzImage'), setup_returncode=setup,
        configuration={name:('CONFIG_'+name+'=y') in (tree/'build/.config').read_text().splitlines()
                       for name in ['CGROUPS','EBPFOS_PTVIEW']},
        preparation=prepared,raw=str(raw),published_pre_fix_versions=0,
        scope='Post-fix scoped transaction and fork workload controls on the matching Native producer image. '
              'No whole-AOT, defect-catch, exact program-PC or general noninterference proof.')
    if setup == 0:
        result['returncodes'] = {label:int(read(label+'.rc'))
            for label in ['baseline','peer','selected','restored']}
        result['publication'] = json.loads(read('publication.json'))
        result['workloads'] = {}
        for label in ['baseline','peer','selected','restored']:
            text = read('selected.stdout' if label=='selected' else label+'.csv')
            result['workloads'][label] = [line.split(',')[:3] for line in text.splitlines()
                                          if line.startswith('fork-syscall-cost,')]
    else:
        result['setup_stderr'] = read('setup.stderr')
    (work/'publication-result.json').write_text(json.dumps(result,indent=2)+chr(10))
    print('post-fix scoped result',json.dumps({k:v for k,v in result.items()
          if k not in ['preparation','publication']}),flush=True)
    assert setup == 0, result.get('setup_stderr')
    assert all(code == 0 for code in result['returncodes'].values()), result['returncodes']
    publication = result['publication']
    expected = sum(entry.get('text_target',True) for entry in prepared['entries'])
    assert expected > 0 and publication['linked_entries'] == publication['restored_entries'] == expected, publication
    assert publication['loaded_programs']['verified'] > 0 and publication['loaded_programs']['trusted'] == 0, publication
    assert result['workloads']['baseline'] and all(rows == result['workloads']['baseline']
        for rows in result['workloads'].values()), result['workloads']


if __name__ == '__main__':
    main()
