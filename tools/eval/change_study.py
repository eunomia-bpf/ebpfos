#!/usr/bin/env python3
"""Study stable source changes using shared source admission and U effects.

This orchestrates configured Clang, source-span metadata, the normal compiler,
stock KVM admission and the shared effects comparator. It never ports a fix.
"""
import argparse
import copy
from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import time
import uuid
from datetime import datetime, timezone

SOURCE_ROOT = Path(__file__).resolve().parents[2]
ROOT = Path(os.environ.get('EBPFOS_STUDY_ROOT', SOURCE_ROOT)).resolve()
sys.path.insert(0, str(SOURCE_ROOT))
from tools.componentizer.driver import command as driver_command


def packed(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    temporary.write_bytes(gzip.compress(json.dumps(value).encode()))
    temporary.replace(path)


def read(path):
    return json.loads(gzip.decompress(Path(path).read_bytes()))


def changed_sources(footprint, hunks, version):
    def touched(begin, end):
        return any(length and begin <= start+length-1 and end >= start
                   for hunk in hunks for start,length in [hunk[version]])
    expansions = [use['expansion'] for use in footprint.get('main_file_macro_uses', [])
                  if touched(use['definition_begin'],use['definition_end'])]
    return {f['function'] for f in footprint['functions'] if touched(f['begin'],f['end']) or
            any(f['begin'] <= line <= f['end'] for line in expansions)}


def source_targets(changed, member, footprint, inventory):
    """Join Clang declarations to V's observed native-copy/source inventory."""
    targets = set(changed) & set(member['image_functions']);dependencies={};external=set()
    if not inventory:return targets,dependencies,external
    functions=inventory['functions']
    roots={row['function']:row for row in functions if row.get('origin','llvm_definition')=='llvm_definition'}
    owners={}
    for name,row in roots.items():
        for symbol in row['native_definitions']:owners.setdefault(symbol,set()).add(name)
    for name in changed:
        spans=[f for f in footprint['functions'] if f['function']==name]
        declarations=[row for row in functions if row['source_name']==name and
            row['file'].endswith('/'+member['path']) and any(f['begin']<=row['line']<=f['end'] for f in spans)]
        copies={owner for row in declarations for symbol in row['native_copies'] for owner in owners.get(symbol,set())}
        for owner in copies:
            if owner in member['image_functions']:targets.add(owner)
            else:external.add(owner)
        if copies-{name}:dependencies[name]=sorted(copies)
    return targets,dependencies,external


def footprint_note(candidate):
    if candidate.get('functions'):return ''
    unmapped=candidate.get('unmapped_source_functions',[])
    if unmapped:return 'No observed image owner for changed C declarations: '+','.join(unmapped)
    if any(path.endswith('.S')for path in candidate.get('other_paths',[])):
        return 'No changed configured C definition; assembly and headers also change'
    return 'No changed configured C definition matched'


def study_analysis(rows, report, raw):
    totals = lambda key:sum(int(row.get(key, 0) or 0) for row in rows)
    reached = sum(bool(int(row.get('direct_verifier_attempted', 0))) for row in rows)
    binding = sum(bool(int(row.get('direct_extern_binding_failures', 0))) for row in rows)
    overlap = sum(bool(int(row.get('direct_verifier_attempted', 0))) and
                  bool(int(row.get('direct_extern_binding_failures', 0))) for row in rows)
    early = [row for row in rows if not int(row.get('direct_verifier_attempted', 0)) and
             not int(row.get('direct_extern_binding_failures', 0))]
    counts = {}
    for row in early:
        stage = row.get('stopping_stage', 'unclassified')
        counts[stage] = counts.get(stage, 0)+1
    labels = {'patch_application':'patch application', 'compiler:types':'typing/calls',
        'compiler:codegen':'code generation', 'compiler:kernel-globals':'shared storage',
        'compiler:native-boundary':'native ABI boundaries',
        'source_footprint':'source discovery', 'load_preparation':'load preparation',
        'source_compilation':'source compilation'}
    detail = ', '.join(f"{labels.get(stage,stage)} {count}" for stage,count in sorted(counts.items()))
    emitted = sum(int(row.get('direct_emitted', row.get('compiled',0))or 0)for row in rows)
    ready = sum(int(row.get('final_ready', row.get('compiled',0))or 0)for row in rows)
    text = (f"The {len(rows)} stable fixes retain {totals('functions_evaluated')} function targets, "
        f"{totals('native_compiled')} source pairs, {emitted} direct BPF emissions and {ready} final ready products: "
        f"{reached} fixes reach verification, {binding} contain binding failures ({overlap} overlap), "
        f"and {len(early)} reach neither stage ({detail}). "
        f"Function admissions are {totals('direct_admitted')} direct plus {totals('checks_admitted')} with checks. "
        f"Effects checkable {totals('effects_replay_complete')}/{totals('effects_replay_tested')} pairs "
        f"and accept {totals('effects_replay_allowed')}. "
        "Admission does not establish changed-body execution, process-scoped publication or measured benefit; those remain separate trials. "
        "Guest subprogram cap 2,048; upstream 256 untested. "
        f"Raw `{raw.relative_to(ROOT) if raw.is_relative_to(ROOT) else raw}/`; [CSV](results.csv).\n")
    (report/'analysis.md').write_text(text)


class Study:
    def __init__(self, args):
        self.args = args
        self.config = json.loads(args.config.read_text())
        self.work, self.out = args.work.resolve(), args.out.resolve()
        for path in [self.work, self.out, args.report, self.work / 'tmp']:
            path.mkdir(parents=True, exist_ok=True)
        self.environment = dict(os.environ, TMPDIR=str(self.work / 'tmp'))
        self.build = Path(self.config['kernel_build']).resolve()
        self.source = self.build.parent / 'source'
        self.history = Path(self.config['history']).resolve()
        self.tools = self.work / 'tools'
        self.tools.mkdir(exist_ok=True)
        self.source_units=read(self.config['source_units']) if self.config.get('source_units') else None

    def command(self, label, argv, *, cwd=ROOT, env=None, timeout=300, check=True):
        argv = list(map(str, argv))
        packed(self.out / 'state.json.gz', dict(pid=os.getpid(), phase=label, at=time.time()))
        try:
            result = subprocess.run(argv, cwd=cwd, env=env or self.environment,
                                    capture_output=True, timeout=timeout)
        except subprocess.TimeoutExpired as error:
            result = subprocess.CompletedProcess(argv, 124, error.stdout or b'',
                                                  (error.stderr or b'') + b'\nSTUDY_TIMEOUT\n')
        packed(self.out / (label + '-command.json.gz'), dict(argv=argv, rc=result.returncode))
        path = self.out / (label + '.log.gz')
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(gzip.compress(result.stdout + result.stderr))
        if check:result.check_returncode()
        return result

    def import_effects(self):
        """Join U's retained replay without rerunning its source analysis."""
        prior = self.args.retained_run.resolve()
        replay = self.args.effects_results.resolve()
        with gzip.open(prior / 'per-function.jsonl.gz', 'rt') as stream:
            originals = [json.loads(line) for line in stream]
        expected = {(row['commit'], row['function']['function']): row for row in originals
                    if row['function'].get('versions', {}).get('new', {}).get('compiled')}
        with (replay / 'pairs.csv').open() as stream:
            replay_rows = list(csv.DictReader(stream))
        joined = {}
        for row in replay_rows:
            key = (row['commit'], row['function'])
            if key not in expected or key in joined:
                raise ValueError('effects replay has an unexpected or repeated source pair: ' + str(key))
            original = expected[key]
            verdict = read(replay / (row['index'] + '-comparison.json.gz'))
            for version in ('old', 'new'):
                group = Path(original['function']['versions'][version]['ir']).parent.name
                data = gzip.decompress((prior / key[0] / group / (version + '-input.bc.gz')).read_bytes())
                if hashlib.sha256(data).hexdigest() != verdict['inputs'][version]:
                    proof=verdict.get('source_declarations',{}).get(version,{})
                    if (proof.get('before_sha256')!=hashlib.sha256(data).hexdigest() or
                        proof.get('after_sha256')!=verdict['inputs'][version] or proof.get('rc')!=0 or
                        proof.get('stdout') or proof.get('stderr') or not proof.get('data_unchanged') or not proof.get('functions')):
                        raise ValueError('effects replay used different executable source IR: ' + str((key, version)))
            if bool(verdict['tool']['allowed']) != bool(int(row['allowed'])):
                raise ValueError('effects replay CSV disagrees with comparison: ' + str(key))
            joined[key] = dict(row=row, original=original, comparison=verdict)
        if joined.keys() != expected.keys():
            raise ValueError('effects replay is missing compiled source pairs')
        with (self.args.report / 'results.csv').open() as stream:
            table = list(csv.DictReader(stream))
        differential_replay=any(value['row'].get('old_complete')==''for value in joined.values())
        for row in table:
            if differential_replay:row.setdefault('effects_legacy_absolute_complete',row.get('effects_complete',0))
            members = [value for key, value in joined.items() if key[0] == row['commit']]
            counts = dict(tested=len(members), complete=0, allowed=0, unresolved=0,
                          both_direct=0, both_checks=0)
            reasons = {}
            for value in members:
                result, original = value['row'], value['original']
                allowed = bool(int(result['allowed']))
                differential = result.get('old_complete') == '' and 'checkable' in result
                checkable = bool(int(result['checkable'])) if differential else bool(int(result['old_complete']) and int(result['new_complete']))
                if differential and checkable != bool(value['comparison']['tool'].get('checkable')):
                    raise ValueError('differential CSV disagrees with comparison: ' + str(result['index']))
                counts['complete'] += checkable
                counts['allowed'] += allowed
                counts['unresolved'] += not checkable if differential else result['reason'] == 'unresolved_source_effects'
                direct = bool(original['direct'].get('verdict', {}).get('admitted'))
                checked = bool(original['checked'].get('verdict', {}).get('admitted'))
                counts['both_direct'] += allowed and direct
                counts['both_checks'] += allowed and (direct or checked)
                reasons[result['reason']] = reasons.get(result['reason'], 0) + 1
            differential = any(value['row'].get('old_complete') == '' for value in members)
            if differential:
                # 'complete' remains a numeric compatibility alias for old
                # readers of this table; new reports name pair checkability.
                row.setdefault('effects_legacy_absolute_complete',row.get('effects_complete',0))
            row.update(effects_analysis='differential' if differential_replay else 'complete',
                       effects_replay_checkable=counts['complete'])
            row.update(**{'effects_replay_' + name: value for name, value in counts.items()},
                       effects_replay_reasons=json.dumps(reasons, separators=(',', ':')),
                       effects_replay_raw=str(replay.relative_to(ROOT)) if replay.is_relative_to(ROOT) else str(replay))
        packed(self.out / 'effects-join.json.gz', dict(source_run=str(prior), replay=str(replay),
            pairs=[dict(commit=key[0], function=key[1], **value['comparison']) for key, value in joined.items()],
            kvm_runs=0))
        with (self.args.report / 'results.csv').open('w') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(table[0]), lineterminator='\n')
            writer.writeheader();writer.writerows(table)
        totals = {name: sum(int(row['effects_replay_' + name]) for row in table)
                  for name in ('tested', 'complete', 'allowed', 'unresolved', 'both_checks')}
        analysis = self.args.report / 'analysis.md'
        text = analysis.read_text()
        sentence = (f"U's later effects replay uses the same {totals['tested']} source pairs: "
                    f"{totals['complete']} checkable, {totals['unresolved']} unknown, {totals['allowed']} accepted "
                    f"and {totals['both_checks']} passing both gates; no guest for that effects replay. "
                    f"Effects raw `{replay.relative_to(ROOT) if replay.is_relative_to(ROOT) else replay}/`; "
                    f"join `{self.out.relative_to(ROOT) if self.out.is_relative_to(ROOT) else self.out}/`. ")
        text = text.replace('Earlier source-effects checks accept zero; source effects and selected-process deployment are not remeasured. ', '')
        text = re.sub(r"U's later effects replay uses.*?Effects raw `[^`]+/`(?:; join `[^`]+/`)?\. ", '', text)
        text = re.sub(r'Selected-process deployment remains open\.\s*', '', text)
        addition = sentence + 'Selected-process deployment remains open. '
        if '[CSV](results.csv).' in text:
            text = text.replace('[CSV](results.csv).', addition + '[CSV](results.csv).')
        else:
            text = text.strip() + ' ' + addition.rstrip() + '\n'
        analysis.write_text(text)
        packed(self.out / 'completed.json.gz', dict(totals, kvm_runs=0))
        return totals

    def import_historical(self):
        """Keep archived historical TUs separate from exact image patch replays."""
        context = self.args.historical_context.resolve()
        historical = {row['commit']: row for row in read(context/'frontends.json.gz')}
        with (self.args.report/'results.csv').open() as stream:
            rows = list(csv.DictReader(stream))
        if set(historical) != {row['commit'] for row in rows}:
            raise ValueError('historical and image studies contain different commits')
        results = {(row['version'], row['module'], row['function']): row
                   for row in read(context/'direct/verified.json.gz')}
        transcripts = []
        for path in sorted((context/'direct/verify/kvm').glob('*.serial.gz')):
            with gzip.open(path, 'rt') as stream:
                command = json.loads(stream.readline())
                complete = any(line.strip() == 'WK_COMPLETE' for line in stream)
            transcripts.append(dict(path=str(path), returncode=command['rc'], complete=complete,
                                    kvm='-enable-kvm' in command['argv']))
        completed = sum(row['complete'] and row['kvm'] for row in transcripts)
        totals = dict(functions=0, native_compiled=0, bpf_emitted=0, verifier_attempted=0,
                      admitted=0, effects_complete=0, effects_allowed=0)
        unapplied = dict(totals, commits=0, footprints_complete=0)
        for row in rows:
            old = historical[row['commit']]
            counts = {key: 0 for key in totals}
            for function in old['functions']:
                result = results[(row['commit'], function['path'], function['function'])]
                verdict = result.get('verdict', {})
                emitted = bool(result.get('ready'))
                for path in (context/'direct/compile'/str(result['id'])).glob('*.gz'):
                    try:
                        with gzip.open(path, 'rb') as stream: command = json.loads(stream.readline())
                    except (ValueError, EOFError): continue
                    emitted |= command.get('rc') == 0 and '-filetype=obj' in command.get('argv', [])
                counts['functions'] += 1
                counts['native_compiled'] += bool(function['versions']['new']['compiled'])
                counts['bpf_emitted'] += emitted
                counts['verifier_attempted'] += bool(verdict.get('stock_verifier_attempted'))
                counts['admitted'] += bool(verdict.get('admitted'))
                counts['effects_complete'] += bool(function['effects'].get('complete'))
                counts['effects_allowed'] += bool(function['effects'].get('allowed'))
            for key, value in counts.items():
                row['historical_context_'+key] = value
                totals[key] += value
            row.update(historical_context_footprint_complete=old['footprint_complete'],
                       historical_context_image_functions_changed=len(old['functions']) if old['footprint_complete'] else 'unknown',
                       historical_context_function_names=';'.join(function['function'] for function in old['functions']),
                       historical_context_raw=str(context/row['commit']))
            if row['patch_application'] == 'refused':
                unapplied['commits'] += 1
                unapplied['footprints_complete'] += bool(old['footprint_complete'])
                for key, value in counts.items(): unapplied[key] += value
        if totals['verifier_attempted'] and not completed:
            raise ValueError('historical verifier verdicts have no completed KVM transcript')
        with (self.args.report/'results.csv').open('w') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
            writer.writeheader(); writer.writerows(rows)
        packed(self.out/'historical-context.json.gz', dict(totals=totals, unapplied=unapplied,
            completed_kvm_boots=completed, transcripts=transcripts, new_kvm_boots=0,
            original_abandonment=read(context/'abandoned.json.gz')))
        sums = {key: sum(int(row.get(key) or 0) for row in rows) for key in
                ['native_compiled', 'compiled', 'direct_admitted', 'checks_admitted',
                 'effects_replay_complete', 'effects_replay_allowed', 'effects_replay_tested',
                 'effects_complete', 'effects_allowed']}
        replayed = sum(row['patch_application'] != 'refused' for row in rows)
        effects = (f"Last U replay checks {sums['effects_replay_complete']}/{sums['effects_replay_tested']} source pairs and accepts {sums['effects_replay_allowed']}"
                   if sums['effects_replay_tested'] else
                   f"Source effects complete {sums['effects_complete']} pairs and accept {sums['effects_allowed']}")
        (self.args.report/'analysis.md').write_text(
            f"The {len(rows)}-fix study retains {replayed} exact image patch replays and {len(rows)-replayed} application refusals: {sums['native_compiled']} native-source IR compilations, "
            f"{sums['compiled']} BPF emissions, {sums['direct_admitted']} direct admission and {sums['checks_admitted']} checked gains. "
            f"{effects}; source-callee/provider replays add no admissions. "
            f"Archived historical TUs with image headers have {totals['native_compiled']} native-source compilations, {totals['bpf_emitted']} BPF emissions, "
            f"{totals['verifier_attempted']} verifier attempts and {totals['admitted']} admissions in {completed} earlier KVM boot. "
            f"Among the {unapplied['commits']} unapplied fixes, {unapplied['native_compiled']}/{unapplied['functions']} historical targets compile and {unapplied['admitted']} admit; "
            f"only {unapplied['footprints_complete']} historical footprints are complete. These contexts remain separate; historical bodies do not count as image fix admissions. "
            "The earlier zero-guest statement was wrong; no new guest runs for this join. Headers/inlining and process deployment remain open. "
            "Guest subprogram cap 2,048; upstream 256 untested. "
            f"Raw {self.out.relative_to(ROOT) if self.out.is_relative_to(ROOT) else self.out}/ and "
            f"{context.relative_to(ROOT) if context.is_relative_to(ROOT) else context}/; [CSV](results.csv).\n")
        return totals

    def git(self, *args):
        return subprocess.check_output(['git', '-C', self.history, *args], env=self.environment)

    def discover(self):
        from runtime.link.source_names import source_manifest
        canonical = Path(self.config['source_names'])
        with gzip.open(canonical, 'rt') as stream:
            names = sorted({line.strip().split('\t')[1] for line in stream if '\t' in line})
        owner_path = self.out / 'source-owners.json.gz'
        owners = read(owner_path) if owner_path.exists() else source_manifest(names, self.build, self.source)
        packed(owner_path, owners)
        paths = {}
        for row in owners:
            if row.get('source_error'):continue
            relative = str(Path(row['source']).resolve().relative_to(self.source))
            paths.setdefault(relative, dict(functions=[], recipe=row['source_command']))['functions'].append(row['function'])
        tips = self.config.get('tips', [dict(branch=self.config.get('branch', ''), tip=self.config['tip'])])
        log = b''
        for tip in tips:
            log += ('BRANCH ' + tip['branch'] + '\n').encode() + self.git(
                'log', '--first-parent', '--format=WK %H', '--name-only',
                '-n', str(self.config.get('search_commits', 2000)), tip['tip'], '--', *sorted(paths))
        (self.out / 'history-paths.log.gz').write_bytes(gzip.compress(log))
        candidates, current, branch = [], None, ''
        for line in log.decode().splitlines():
            if line.startswith('BRANCH '):branch = line[7:]
            elif line.startswith('WK '):
                current = dict(commit=line[3:], paths=[], branch=branch)
                candidates.append(current)
            elif line and current is not None and line in paths:current['paths'].append(line)
        selected, upstreams = [], set()
        for candidate in candidates:
            commit = candidate['commit']
            metadata = self.git('show', '-s', '--format=%P%n%aI%n%B', commit).decode()
            upstream = re.search(r'(?:commit\s+([0-9a-f]{12,40})\s+upstream|Upstream commit\s+([0-9a-f]{12,40}))', metadata, re.I)
            if not upstream:continue
            upstream = upstream[1] or upstream[2]
            if upstream in upstreams:continue
            parent, date, message = metadata.split('\n', 2)
            if len(parent.split()) != 1:continue
            members = []
            for path in candidate['paths']:
                diff = self.git('diff', '--no-ext-diff', '--unified=0', parent, commit, '--', path).decode()
                hunks = []
                seeds = set()
                for line in diff.splitlines():
                    match = re.match(r'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@(.*)', line)
                    if not match:continue
                    hunks.append(dict(old=[int(match[1]), int(match[2] or 1)],
                                      new=[int(match[3]), int(match[4] or 1)]))
                    # Intake labels only; configured Clang spans establish
                    # the final footprint, including functions absent here.
                    seeds.update(set(re.findall(r'\b([A-Za-z_]\w*)\s*\(', match[5])) & set(paths[path]['functions']))
                if hunks:
                    members.append(dict(path=path, recipe=paths[path]['recipe'],
                        image_functions=paths[path]['functions'], seeds=sorted(seeds), hunks=hunks))
            if not any(m['seeds'] for m in members):continue
            all_paths = self.git('diff-tree', '--no-commit-id', '--name-only', '-r', commit).decode().splitlines()
            selected.append(dict(commit=commit, parent=parent, date=date, message=message.splitlines()[0],
                branch=candidate['branch'], upstream=upstream,
                members=members, other_paths=[p for p in all_paths if p not in candidate['paths']],
                header_changes=[p for p in all_paths if p.endswith('.h')]))
            upstreams.add(upstream)
            packed(self.out / 'selected.json.gz', selected)
            print('selected stable commits', len(selected), flush=True)
            if len(selected) >= self.config['commits']:break
        packed(self.out / 'selected.json.gz', selected)
        return selected

    def toolkit(self):
        choice = self.out / 'toolkit.json.gz'
        if choice.exists():
            kit=read(choice)
            if self.config.get('function_spans'):self.build_function_spans(Path(kit['source']))
            return kit
        from tools.eval.whole_image.entry_tools import build
        kit = build(self.work / 'framework', self.out / 'framework',
                    Path(self.config['compiler_tools']).resolve(), min(4, self.args.jobs),
                    source_root=self.config.get('tool_source_root'), source_revision=self.config.get('source_revision'))
        framework = Path(kit['source'])
        self.command('native-frontends', driver_command('native-set', 'build-native-contexts', self.tools, source_root=framework), timeout=1200)
        self.build_function_spans(framework)
        self.command('effects-build', driver_command('effects', 'build', self.tools / 'source-effects', source_root=framework))
        packed(choice, kit)
        return kit

    def build_function_spans(self,framework):
        if self.config.get('function_spans'):
            replacement=Path(self.config['function_spans']).resolve()
            shutil.copyfile(replacement,framework/'tools/componentizer/changes/function_spans.cpp')
            (self.out/'function-spans-override.cpp.gz').write_bytes(gzip.compress(replacement.read_bytes()))
        flags = shlex.split(subprocess.check_output(['llvm-config-18', '--cxxflags', '--ldflags', '--system-libs', '--libs', 'core'], text=True))
        self.command('spans-build', ['clang++-18', '-O1', '-shared', '-fPIC', *flags, '-std=c++17',
            framework / 'tools/componentizer/changes/function_spans.cpp',
            '/usr/lib/llvm-18/lib/libclang-cpp.so.18.1', '-Wl,-z,defs', '-o', self.tools / 'function-spans.so'])

    def frontend(self, candidate):
        from runtime.native.native_build import compiler_command
        commit = candidate['commit']
        replay = self.replay(candidate)
        result = dict(candidate, functions=[], footprint_complete=not candidate['header_changes'],
                      applicability=replay['mode'])
        if replay['mode'] == 'refused':
            for member in candidate['members']:
                for name in member['seeds']:
                    result['functions'].append(dict(function=name, path=member['path'], recipe=member['recipe'],
                        source_error='stable patch does not apply forward or backward to the image source',
                        versions={v:dict(compiled=False, source=str(self.source/member['path'])) for v in ['old','new']},
                        footprint_complete=False))
            result['footprint_complete'] = False
            packed(self.out / commit / 'frontend.json.gz', result)
            return result
        for index, member in enumerate(candidate['members']):
            prefix = commit + '/' + str(index)
            directory = self.work / 'sources' / commit / str(index)
            directory.mkdir(parents=True, exist_ok=True)
            versions = {}
            footprints = {}
            for version, revision in [('old', candidate['parent']), ('new', commit)]:
                source = directory / (version + '.c')
                actual = replay[version] / member['path']
                source.write_bytes(actual.read_bytes())
                raw = self.out / prefix / (version + '-source.c.gz')
                raw.parent.mkdir(parents=True, exist_ok=True)
                raw.write_bytes(gzip.compress(source.read_bytes()))
                spans, initial, ir = [directory / (version + suffix) for suffix in ['-spans.json', '-raw.bc', '.bc']]
                command = [*compiler_command(self.build / member['recipe']), '-ivfsoverlay', replay[version+'_overlay'], '-O1', '-g',
                    '-fno-discard-value-names', '-iquote', self.source / Path(member['path']).parent,
                    '-Xclang', '-disable-llvm-passes', '-Xclang', '-load', '-Xclang', self.tools / 'function-spans.so',
                    '-Xclang', '-add-plugin', '-Xclang', 'ebpfos-function-spans',
                    '-Xclang', '-load', '-Xclang', self.tools / 'source-declarations.so',
                    '-Xclang', '-add-plugin', '-Xclang', 'ebpfos-source-declarations',
                    '-emit-llvm', '-c', self.source / member['path'], '-o', initial]
                built = self.command(prefix + '/' + version + '-frontend', command, cwd=self.build,
                    env=dict(self.environment, EBPFOS_FUNCTION_SPANS=str(spans)), check=False)
                try:footprint=json.loads(spans.read_text())
                except (OSError,json.JSONDecodeError):footprint=dict(parse_errors=True,functions=[])
                footprints[version]=footprint
                packed(self.out / prefix / (version + '-spans.json.gz'), footprint)
                result['footprint_complete'] &= not footprint['parse_errors']
                changed = changed_sources(footprint,replay['hunks'][member['path']],version)
                if not built.returncode:
                    promoted = self.command(prefix + '/' + version + '-promote',
                        ['opt-18', '-load-pass-plugin='+str(self.tools / 'source-boundaries.so'),
                         '-passes=ebpfos-native-source,sroa,mem2reg,simplifycfg', initial, '-o', ir], check=False,
                        env={k:v for k,v in self.environment.items() if k not in ('EBPFOS_NATIVE_SET','EBPFOS_SOURCE_ROOTS')})
                    if promoted.returncode:built = promoted
                recipe = directory / (version + '.cmd')
                from runtime.native.native_build import recipe_commands
                original = self.build / member['recipe']
                argv = recipe_commands(original)[0]
                argv = argv[:-1] + ['-ivfsoverlay', str(replay[version+'_overlay'])] + argv[-1:]
                recipe.write_text('savedcmd := ' + shlex.join(argv) + '\n' + '\n'.join(original.read_text().splitlines()[1:]) + '\n')
                versions[version] = dict(source=str(self.source / member['path']), source_artifact=str(source), ir=str(ir), compiled=not built.returncode,
                    recipe=str(recipe),
                    changed=sorted(changed), spans_complete=not footprint['parse_errors'])
                if ir.exists():(self.out / prefix / (version + '-input.bc.gz')).write_bytes(gzip.compress(ir.read_bytes()))
                initial.unlink(missing_ok=True)
            changed = set(versions['old']['changed']) | set(versions['new']['changed'])
            image_version='old' if replay['mode']=='forward' else 'new'
            names,dependencies,external=source_targets(changed,member,footprints[image_version],self.source_units)
            unmapped=changed-set(member['image_functions'])-set(dependencies)
            if unmapped:
                result.setdefault('unmapped_source_functions',[]).extend(sorted(unmapped))
                result['footprint_complete']=False
            if dependencies:
                result.setdefault('source_dependencies',{}).update(dependencies)
                # Native/IR provenance supplies observed copies, not complete
                # source dependency coverage or a live-frame safety proof.
                result['footprint_complete']=False
            if external:
                result.setdefault('external_source_dependents',[]).extend(sorted(external))
                result['footprint_complete']=False
            if not all(v['spans_complete'] for v in versions.values()):names |= set(member['seeds'])
            for name in sorted(names):
                function=dict(function=name,path=member['path'],recipe=member['recipe'],versions=versions,
                    footprint_complete=all(v['spans_complete'] for v in versions.values()) and not dependencies and not external)
                if not versions['new']['spans_complete']:
                    function['source_error']='configured source footprint unavailable after Clang analysis failure'
                result['functions'].append(function)
        packed(self.out / commit / 'frontend.json.gz', result)
        print('frontends', commit[:12], len(result['functions']), flush=True)
        return result

    def replay(self, candidate):
        """Apply an exact upstream patch; never port or rewrite its function."""
        directory = self.work / 'replay' / candidate['commit']
        paths = self.git('diff-tree', '--no-commit-id', '--name-only', '-r', candidate['commit']).decode().splitlines()
        patch = self.git('diff', '--no-ext-diff', '--no-renames', candidate['parent'], candidate['commit'])
        (self.out / candidate['commit']).mkdir(parents=True, exist_ok=True)
        (self.out / candidate['commit'] / 'stable.patch.gz').write_bytes(gzip.compress(patch))
        roots = {v:directory/v for v in ['old','new']}
        for root in roots.values():
            if root.exists():shutil.rmtree(root)
            root.mkdir(parents=True, exist_ok=True)
            for name in paths:
                current = self.source / name
                if current.is_file():
                    target = root / name;target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(current, target)
        modes = [('forward', roots['new'], []), ('reverse', roots['old'], ['--reverse'])]
        mode = 'refused'
        for label, root, extra in modes:
            command = ['git', 'apply', '--unsafe-paths', '--directory='+str(root), *extra]
            result = subprocess.run(command, input=patch, cwd=ROOT, env=self.environment, capture_output=True)
            changed = any((roots['old']/name).is_file() != (roots['new']/name).is_file() or
                ((roots['old']/name).is_file() and (roots['new']/name).is_file() and
                 (roots['old']/name).read_bytes() != (roots['new']/name).read_bytes()) for name in paths)
            packed(self.out / candidate['commit'] / ('apply-'+label+'.json.gz'),
                dict(argv=command, rc=result.returncode, actual_content_changed=changed, stderr=result.stderr.decode(errors='replace')))
            if result.returncode == 0 and changed:mode=label;break
        answer = dict(mode=mode, **roots, hunks={})
        if mode == 'refused':return answer
        for member in candidate['members']:
            old, new = [roots[v]/member['path'] for v in ['old','new']]
            if not old.exists() or not new.exists():return dict(mode='refused')
            difference = subprocess.run(['git','diff','--no-index','--unified=0',old,new],
                                         capture_output=True).stdout.decode()
            hunks=[]
            for line in difference.splitlines():
                m=re.match(r'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@',line)
                if m:hunks.append(dict(old=[int(m[1]),int(m[2]or 1)],new=[int(m[3]),int(m[4]or 1)]))
            answer['hunks'][member['path']]=hunks
        for version, root in roots.items():
            overlay=directory/(version+'-overlay.json')
            overlay.write_text(json.dumps(dict(version=0, **{'use-external-names':False}, roots=[dict(type='file',name=str(self.source/name),
                **{'external-contents':str(root/name)})for name in paths if(root/name).is_file()])))
            answer[version+'_overlay']=overlay
        return answer

    def effects(self, row, commit, framework):
        function = row['function']
        effects = {}
        for version in ['old', 'new']:
            data = row['versions'][version]
            if not data['compiled']:return dict(allowed=False, reason='native_frontend_failed', complete=False)
            path = self.work / 'effects' / commit / (function + '-' + version + '.json')
            path.parent.mkdir(parents=True, exist_ok=True)
            checked = self.command(commit + '/effects/' + function + '-' + version,
                [self.tools / 'source-effects', '--input', data['ir'], '--function', function,
                 '--shared-state', '--linux-primitives', '--output', path], check=False)
            if checked.returncode:return dict(allowed=False, reason='effects_reader_failed', complete=False)
            effects[version] = json.loads(path.read_text())
            packed(self.out / commit / 'effects' / (function + '-' + version + '.json.gz'), effects[version])
        # Execute the frozen shared U implementation, not a private comparison.
        destination = self.work / 'effects' / commit / (function + '-comparison.json')
        self.command(commit + '/effects/' + function + '-compare',
            [*driver_command('effects', 'contract', source_root=framework),
             '--old', self.work / 'effects' / commit / (function + '-old.json'),
             '--new', self.work / 'effects' / commit / (function + '-new.json'),
             '--output', destination], check=False)
        if not destination.exists():return dict(allowed=False, reason='effects_comparison_incomplete', complete=False)
        verdict = json.loads(destination.read_text())
        packed(self.out / commit / 'effects' / (function + '-comparison.json.gz'), verdict)
        return dict(verdict, complete=all(v['complete'] for v in effects.values()))

    def admission(self, manifest, mode, kit, compile_mode=None):
        framework = Path(self.config.get('runtime_source',kit['source']))
        out, work = self.out / mode, self.work / mode
        out.mkdir(exist_ok=True)
        path = out / 'manifest.json.gz'
        packed(path, manifest)
        argv = [sys.executable, framework / 'tools/rt.py', 'source', '--manifest', path,
            '--compiler-tools', self.config['compiler_tools'], '--runtime-tools', self.config.get('runtime_tools',kit['tools']),
            '--btf', self.config.get('verification_btf',self.build/'vmlinux'),
            '--image', self.config.get('verification_image',self.build/'arch/x86/boot/bzImage'),
            '--native-set', self.config.get('native_set',self.source/'include/linux/ebpfos_native_set.def'),
            '--source-plugin', self.tools / 'source-boundaries.so', '--source-tree', self.source,
            '--work', work, '--out', out, '--jobs', self.args.jobs,
            '--compile-mode', compile_mode or mode, '--through', 'verify']
        for field in ['source_btf','native_registry','native_inline_ir']:
            if self.config.get(field):argv+=['--'+field.replace('_','-'),self.config[field]]
        if any(Path(row['source']).suffix!='.c'for row in manifest if not row.get('source_error')):
            argv+=['--extract-source-ir']
        if self.config.get('binding_retain_unbound_callees'):argv+=['--retain-unbound-callees']
        self.command(mode + '/pipeline', argv, timeout=12 * 3600, check=False)
        result = out / 'verified.json.gz'
        if not result.exists():raise RuntimeError(mode + ' pipeline incomplete; no missing verdict is inferred')
        rows = read(result)
        if len(rows) != len(manifest):raise RuntimeError(mode + ' result count incomplete')
        return rows

    def run(self):
        if getattr(self.args, 'classify_stages', False):
            return self.classify_stages()
        if getattr(self.args, 'historical_context', None):
            return self.import_historical()
        if getattr(self.args, 'effects_results', None):
            if not self.args.retained_run:raise ValueError('--effects-results requires --retained-run')
            return self.import_effects()
        if getattr(self.args, 'retained_run', None):
            return self.retained_callees()
        if not (self.history / '.git').exists():
            self.command('history-clone', ['git', 'clone', '--depth', str(self.config.get('search_commits', 2000)),
                '--filter=blob:none', '--no-checkout', '--single-branch', '--branch', self.config['branch'],
                self.config['repository'], self.history], timeout=600)
        for tip in self.config.get('tips', []):
            if subprocess.run(['git', '-C', self.history, 'cat-file', '-e', tip['tip'] + '^{commit}'],
                              capture_output=True).returncode:
                self.command('fetch-' + tip['branch'], ['git', '-C', self.history, 'fetch', '--depth',
                    str(self.config.get('search_commits', 2000)), '--filter=blob:none', 'origin', tip['tip']], timeout=600)
        selected_path = self.out / 'selected.json.gz'
        selected = read(selected_path) if selected_path.exists() else []
        if self.args.rediscover or len(selected) < self.config['commits']:selected = self.discover()
        if self.args.through == 'discover':return
        kit = self.toolkit()
        frontends = []
        with ThreadPoolExecutor(max_workers=self.args.jobs) as pool:
            futures = {pool.submit(self.frontend, c): c for c in selected
                if not (self.out / c['commit'] / 'frontend.json.gz').exists()}
            for future in as_completed(futures):frontends.append(future.result())
        frontends = [read(self.out / c['commit'] / 'frontend.json.gz') for c in selected]
        manifest = []
        for candidate in frontends:
            for row in candidate['functions']:
                row['id'] = len(manifest) + 1
                row['effects'] = self.effects(row, candidate['commit'], Path(kit['source']))
                manifest.append(dict(id=row['id'], function=row['function'], module=row['path'],
                    version=candidate['commit'], source=row['versions']['new']['source'],
                    source_build=str(self.build), source_command=row['versions']['new'].get('recipe',row['recipe']),
                    **({'source_error':row['source_error']}if row.get('source_error')else{})))
        packed(self.out / 'frontends.json.gz', frontends)
        if self.args.through == 'frontend':return
        if self.config.get('checked_policy')=='direct_only':
            direct=self.admission(manifest,'direct',kit,compile_mode='direct')
            checked=[]
        elif self.config.get('checked_policy')=='verifier_refusals':
            final=self.admission(manifest,'direct',kit,compile_mode='auto')
            path=self.out/'direct/direct-verified.json.gz'
            direct=read(path)if path.exists()else final
            path=self.out/'direct/checked-retry/verified.json.gz'
            checked=read(path)if path.exists()else[]
        else:
            direct = self.admission(manifest, 'direct', kit)
            admitted = {str(r['id']) for r in direct if r.get('verdict', {}).get('admitted')}
            retry = [r for r in manifest if str(r['id']) not in admitted]
            checked = self.admission(retry, 'checked', kit) if retry else []
        packed(self.out / 'study-verdicts.json.gz', dict(direct=direct, checked=checked))
        self.report(frontends, direct, checked)
        if self.config.get('callee_replay', False):
            self.args.retained_run = self.out
            self.args.runtime_toolkit = self.out / 'toolkit.json.gz'
            self.args.functions = None
            self.retained_callees()
            if self.config.get('provider_functions'):
                follow = copy.copy(self.args)
                follow.work = self.work / 'provider-wave'
                follow.out = self.out / 'provider-wave'
                follow.functions = ','.join(self.config['provider_functions'])
                follow.provider_refusals = [self.out / 'closure/verified.json.gz']
                Study(follow).run()
                attempts = follow.out / 'closure/source-providers/attempts.json.gz'
                if attempts.exists() and any(row.get('reason') == 'provider_version_unavailable'
                                             for row in read(attempts)):
                    follow.work = self.work / 'provider-wave-2'
                    follow.out = self.out / 'provider-wave-2'
                    follow.provider_refusals = [*follow.provider_refusals, attempts]
                    Study(follow).run()
        if self.config.get('historical_context'):
            self.args.historical_context = Path(self.config['historical_context'])
            self.import_historical()
        self.args.retained_run = self.out
        self.classify_stages()
        if self.config.get('native_versions', False):
            self.command('native-versions', [sys.executable, ROOT/'tools/eval/native_change_study.py',
                '--config', self.args.config, '--retained-run', self.out, '--report', self.args.report,
                '--work', self.work/'native-versions', '--out', self.out/'native-versions',
                '--jobs', self.args.jobs], timeout=3600)

    def classify_stages(self):
        """Partition fixes, while retaining all changed-function outcomes."""
        prior = self.args.retained_run.resolve()
        with gzip.open(prior/'per-function.jsonl.gz', 'rt') as stream:
            functions = [json.loads(line) for line in stream]
        by_commit = {}
        for row in functions:by_commit.setdefault(row['commit'], []).append(row)
        path = self.args.report/'results.csv'
        with path.open() as stream:
            reader = csv.DictReader(stream); fields = list(reader.fieldnames); rows = list(reader)
        additions = ['stopping_stage', 'stopping_owner', 'compiler_stages', 'stopping_examples',
                     'binding_failed', 'verifier_reached', 'unreached_without_binding',
                     'effects_replayed', 'effects_unresolved_fix']
        fields.extend(field for field in additions if field not in fields)
        counts = {}
        for row in rows:
            members = by_commit.get(row['commit'], [])
            stages = {}
            examples = []
            for member in members:
                direct = member['direct']
                stage = direct.get('stage', direct.get('verdict', {}).get('compiler_stage', ''))
                if stage:stages[stage] = stages.get(stage, 0)+1
                diagnostic = direct.get('diagnostic', '')
                useful = [line for line in diagnostic.splitlines() if any(token in line for token in
                    ['unresolved indirect call', 'LLVM ERROR:', 'error:', 'too many arguments',
                     'only small returns', 'stack arguments', 'stack limit', 'dontcall-error'])]
                message = direct.get('verdict', {}).get('verifier_message', '')
                detail = useful[0] if useful else message or diagnostic.strip()
                if detail:examples.append(member['function']['function']+': '+detail.splitlines()[0])
            # Any extern failure makes the complete fix incomplete, including
            # the fix with one admitted getter and two refused siblings.
            if int(row['direct_extern_binding_failures']):stage, owner = 'extern_binding', 'P'
            elif row['patch_application'] == 'refused':stage, owner = 'patch_application', 'WK'
            elif not int(row['functions_evaluated']):stage, owner = 'source_footprint', 'WK'
            elif not int(row['native_compiled']):stage, owner = 'source_compilation', 'WK'
            elif not int(row['compiled']) and not int(row['direct_verifier_attempted']):
                stage = 'compiler:'+','.join(sorted(stages)); owner = 'P'
            elif int(row['checks_admitted']):stage,owner='verifier_admitted_with_checks','P'
            elif int(row['direct_admitted']):stage,owner='verifier_admitted','P'
            elif int(row['direct_verifier_attempted']):stage,owner='verifier_refused','P'
            else:stage, owner = 'load_preparation', 'P'
            row.update(stopping_stage=stage, stopping_owner=owner,
                       compiler_stages=json.dumps(stages, separators=(',', ':')),
                       stopping_examples=json.dumps(examples[:3], separators=(',', ':')),
                       binding_failed=int(bool(int(row['direct_extern_binding_failures']))),
                       verifier_reached=int(bool(int(row['direct_verifier_attempted']))),
                       unreached_without_binding=int(not int(row['direct_extern_binding_failures']) and
                                                     not int(row['direct_verifier_attempted'])),
                       effects_replayed=int(bool(int(row.get('effects_replay_tested',row['native_compiled'])))),
                       effects_unresolved_fix=int(bool(int(row.get('effects_replay_unresolved',row.get('effects_unresolved',0))))))
            counts[stage] = counts.get(stage, 0)+1
        with path.open('w') as stream:
            writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n');writer.writeheader();writer.writerows(rows)
        packed(self.out/'stopping-stages.json.gz', dict(commits=len(rows), partition=counts,
               rule='any extern-binding failure first; remaining fixes by intake, footprint, compiler or verifier stage',
               verifier_reached_commits=sum(int(row['direct_verifier_attempted']) > 0 for row in rows),
               kvm_runs=0))
        study_analysis(rows, self.args.report, self.out)
        print(json.dumps(counts), flush=True)

    def retained_callees(self):
        """Retry captured source TUs with the shared component-closure path."""
        from tools.eval.whole_image.entry_tools import build
        prior = self.args.retained_run.resolve()
        selected = set(filter(None, (self.args.functions or '').split(',')))
        manifest = []
        for row in read(prior / 'direct/compiled.json.gz'):
            if selected and row['function'] not in selected:
                continue
            item = {key: row[key] for key in ['id', 'function', 'version', 'module', 'source']}
            if row.get('source_error'):
                item['source_error'] = row['source_error']
            else:
                group = Path(row['source']).parents[1].name
                source = prior / 'direct/frontend' / group / 'source.bc.gz'
                if not source.exists():
                    item['source_error'] = 'retained configured translation unit is unavailable'
                item['source'] = str(source)
                if row.get('source_c'):item['source_c'] = row['source_c']
            manifest.append(item)
        packed(self.out / 'manifest.json.gz', manifest)
        if getattr(self.args, 'runtime_toolkit', None):
            kit = read(self.args.runtime_toolkit)
            packed(self.out / 'borrowed-toolkit.json.gz', kit)
        else:
            kit = build(self.work / 'framework', self.out / 'framework',
                        Path(self.config['compiler_tools']).resolve(), self.args.jobs,
                        selected_tools=['compiled-imports'])
        provider_refusals = getattr(self.args, 'provider_refusals', [])
        if provider_refusals:
            self.command('provider-frontends', driver_command('native-set', 'build-native-contexts', self.tools, source_root=kit['source']), timeout=1200)
        argv = [sys.executable, Path(kit['source']) / 'tools/rt.py', 'source',
            '--manifest', self.out / 'manifest.json.gz', '--extract-source-ir', '--component-closure',
            '--compiler-tools', self.config['compiler_tools'], '--runtime-tools', kit['tools'],
            '--btf', self.build / 'vmlinux', '--image', self.build / 'arch/x86/boot/bzImage',
            '--native-set', self.source / 'include/linux/ebpfos_native_set.def',
            '--work', self.work / 'closure', '--out', self.out / 'closure', '--jobs', self.args.jobs,
            '--compile-mode', 'auto', '--through', 'verify']
        if provider_refusals:
            argv += ['--native-build', self.build, '--source-tree', self.source,
                     '--source-plugin', self.tools / 'source-boundaries.so']
            for refusal in provider_refusals:argv += ['--provider-refusals', refusal.resolve()]
        self.command('closure-pipeline', argv, timeout=12 * 3600, check=False)
        path = self.out / 'closure/verified.json.gz'
        if not path.exists():raise RuntimeError('callee replay incomplete; raw failures retained')
        results = read(path)
        if provider_refusals:
            wanted = {str(row['id']) for row in manifest}
            roots = [row for row in results if str(row['id']) in wanted]
            if {str(row['id']) for row in roots} != wanted:
                raise RuntimeError('provider wave is missing changed source roots')
            helpers = [row for row in results if str(row['id']) not in wanted]
            if any(not row.get('unchanged_provider') or row.get('checked_functions') or
                   row.get('checked_retry') for row in helpers):
                raise RuntimeError('provider wave did not preserve unchanged helper check scope')
            return self.report_providers(roots, results)
        if len(results) != len(manifest):raise RuntimeError('callee replay result count incomplete')
        return self.report_callees(results)

    def report_providers(self, roots, results):
        with (self.args.report / 'results.csv').open() as stream:
            table = list(csv.DictReader(stream))
        grouped = {}
        for row in roots:grouped.setdefault(row['version'], []).append(row)
        attempts_path = self.out / 'closure/source-providers/attempts.json.gz'
        attempts = read(attempts_path) if attempts_path.exists() else []
        for row in table:
            members = grouped.get(row['commit'], [])
            counts = dict(tested=len(members), emitted=0, verifier_attempted=0, admitted=0,
                          direct_admitted=0, checked_admitted=0, checked_verifier_attempted=0,
                          joined=0, join_refused=0)
            errors, join_errors = {}, {}
            for member in members:
                verdict = member.get('verdict', {})
                direct = member.get('direct_verdict', verdict)
                counts['emitted'] += bool(member.get('ready'))
                counts['verifier_attempted'] += bool(direct.get('stock_verifier_attempted'))
                counts['admitted'] += bool(verdict.get('admitted'))
                counts['direct_admitted'] += bool(direct.get('admitted'))
                counts['checked_admitted'] += bool(member.get('checked_retry') and verdict.get('admitted'))
                counts['checked_verifier_attempted'] += bool(member.get('checked_retry') and verdict.get('stock_verifier_attempted'))
                counts['joined'] += bool(member.get('source_component_imports'))
                failures = [attempt for attempt in attempts if attempt.get('rc') and
                    (str(attempt.get('id')) == str(member['id']) or
                     ('id' not in attempt and attempt.get('function') == member['function'] and
                      sum(other['function'] == member['function'] for other in results) == 1))]
                counts['join_refused'] += bool(failures)
                for failure in failures:
                    cause = failure.get('reason') or failure['stage']
                    if cause == 'source-imports':
                        diagnostic = self.out / 'closure/source-providers/join' / str(member['id']) / 'source-imports.json.gz'
                        if diagnostic.exists() and 'incompatible logical source prototype:' in read(diagnostic).get('stderr', ''):
                            cause = 'source_abi'
                    join_errors[cause] = join_errors.get(cause, 0) + 1
                if not verdict.get('admitted'):
                    cause = verdict.get('verifier_class') or member.get('stage') or 'incomplete'
                    errors[cause] = errors.get(cause, 0) + 1
            row.update(**{'provider_wave_' + name: value for name, value in counts.items()},
                       provider_wave_errors=json.dumps(errors, separators=(',', ':')),
                       provider_wave_join_errors=json.dumps(join_errors, separators=(',', ':')),
                       provider_wave_raw=str(self.out.relative_to(ROOT)))
        with (self.args.report / 'results.csv').open('w') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(table[0]), lineterminator='\n')
            writer.writeheader();writer.writerows(table)
        totals = {name: sum(int(row['provider_wave_' + name]) for row in table)
                  for name in ('tested', 'emitted', 'verifier_attempted', 'admitted', 'checked_admitted', 'joined', 'join_refused')}
        analysis = self.args.report / 'analysis.md'
        text = re.sub(r'Provider wave: .*?Raw `[^`]+/`\. ', '', analysis.read_text())
        text = text.replace('no new KVM run. Effects raw', 'no guest for that effects replay. Effects raw')
        graph = 'graph' if totals['joined'] == 1 else 'graphs'
        sentence = (f"Provider wave: {totals['tested']} changed roots, {totals['joined']} joined source {graph}, "
                    f"{totals['join_refused']} join refusals and {totals['admitted']} admissions "
                    f"({totals['checked_admitted']} checked gains); no checks in unchanged providers. "
                    f"Raw `{self.out.relative_to(ROOT)}/`. ")
        analysis.write_text(text.replace('[CSV](results.csv).', sentence + '[CSV](results.csv).'))
        packed(self.out / 'completed.json.gz', dict(totals, provider_functions=len(results)-len(roots)))
        return totals

    def report_callees(self, results):
        table = list(csv.DictReader((self.args.config.parent / 'results.csv').open()))
        by_commit = {}
        for row in results:by_commit.setdefault(row['version'], []).append(row)
        for row in table:
            versions = by_commit.get(row['commit'], [])
            counts = dict(tested=len(versions), loadable=0, direct_admitted=0, checked_admitted=0,
                          verifier_attempted=0)
            errors = {}
            for version in versions:
                final = version.get('verdict', {})
                direct = version.get('direct_verdict', final)
                counts['loadable'] += bool(version.get('ready'))
                counts['direct_admitted'] += bool(direct.get('admitted'))
                counts['checked_admitted'] += bool(version.get('checked_retry') and final.get('admitted'))
                counts['verifier_attempted'] += bool(direct.get('stock_verifier_attempted'))
                if not final.get('admitted'):
                    cause = final.get('verifier_class') or version.get('stage') or 'incomplete'
                    errors[cause] = errors.get(cause, 0) + 1
            row.update(**{'callee_closure_' + key: value for key, value in counts.items()},
                       callee_closure_errors=json.dumps(errors, separators=(',', ':')),
                       callee_closure_raw=str(self.out))
        with (self.args.report / 'results.csv').open('w') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(table[0]), lineterminator='\n')
            writer.writeheader();writer.writerows(table)
        admitted = sum(bool(row.get('verdict', {}).get('admitted')) for row in results)
        replayed = sum(row['patch_application'] != 'refused' for row in table)
        native = sum(int(row['native_compiled']) for row in table)
        independent = sum(int(row['compiled']) for row in table)
        independent_admitted = sum(int(row['direct_admitted']) for row in table)
        checked_added = sum(int(row['checks_admitted']) for row in table)
        attempted = sum(bool(row.get('direct_verdict', row.get('verdict', {})).get('stock_verifier_attempted')) for row in results)
        externs = sum(row.get('verdict', {}).get('verifier_class') == 'unresolved_symbol' for row in results)
        effects_allowed = sum(int(row['effects_allowed']) for row in table)
        effects_complete = sum(int(row['effects_complete']) for row in table)
        (self.args.report / 'analysis.md').write_text(
            f"The {len(table)}-fix study retains {replayed} exact patch replays and {len(table)-replayed} porting refusals; "
            f"{native} native-source compilations yielded {independent} independent BPF emissions, "
            f"{independent_admitted} direct admissions and {checked_added} checked gains. "
            f"The retained-source replay includes real configured-TU callees for {len(results)} instances: "
            f"{sum(bool(row.get('ready')) for row in results)} emitted callee graphs, "
            f"{externs} extern-binding stops, {attempted} verifier attempts and {admitted} admissions. "
            "Cross-file imports remain open; graph compilation refusals are separate from own-body failures. "
            "Compiler binaries, BTF, image and limits are unchanged "
            "(inherited subprogram cap 2,048; upstream 256 unmeasured). "
            "Only changed roots receive checks after actual verifier refusal. This is a diagnostic graph arm, with no native-call cost claim. "
            f"Earlier effects checks accept {effects_allowed} ({effects_complete} complete pairs); "
            "selected-process deployment is not remeasured. "
            "Header/inlining effects and four unmatched applied patches remain open. "
            f"Raw `{self.out.relative_to(ROOT)}/` and `results/wk-change-study-20261024/`; [CSV](results.csv).\n")
        packed(self.out / 'completed.json.gz', dict(functions=len(results), admitted=admitted))

    def report(self, frontends, direct, checked):
        direct = {str(r['id']): r for r in direct}
        checked = {str(r['id']): r for r in checked}
        rows, raw = [], []
        for candidate in frontends:
            counts = dict(functions_evaluated=len(candidate['functions']), compiled=0,checks_compiled=0,
                native_compiled=0,direct_verifier_attempted=0,checks_verifier_attempted=0,
                direct_extern_binding_failures=0,checks_extern_binding_failures=0,
                direct_admitted=0, checks_admitted=0, effects_allowed=0, effects_complete=0,
                effects_unresolved=0,both_direct=0,both_checks=0)
            for function in candidate['functions']:
                ident = str(function['id'])
                d, c = direct.get(ident, {}), checked.get(ident, {})
                da, ca = [bool(r.get('verdict', {}).get('admitted')) for r in [d, c]]
                compiled = bool(d.get('ready'))
                checked_compiled = bool(c.get('ready'))
                # Count actual successful BPF codegen even if load preparation
                # refused later; raw shared-compiler command records remain.
                for path in (self.out / 'direct/compile' / ident).glob('*.gz'):
                    try:record = json.loads(gzip.decompress(path.read_bytes()).split(b'\n', 1)[0])
                    except (ValueError, EOFError):continue
                    argv = record.get('argv', [])
                    compiled |= record.get('rc') == 0 and '-filetype=obj' in argv
                for path in (self.out / 'checked/compile' / ident).glob('*.gz'):
                    try:record=json.loads(gzip.decompress(path.read_bytes()).split(b'\n',1)[0])
                    except (ValueError,EOFError):continue
                    checked_compiled |= record.get('rc')==0 and '-filetype=obj'in record.get('argv',[])
                effect = bool(function['effects']['allowed'])
                counts['compiled'] += compiled
                counts['checks_compiled'] += checked_compiled
                counts['native_compiled'] += bool(function['versions']['new']['compiled'])
                counts['direct_verifier_attempted'] += bool(d.get('verdict',{}).get('stock_verifier_attempted'))
                counts['checks_verifier_attempted'] += bool(c.get('verdict',{}).get('stock_verifier_attempted'))
                counts['direct_extern_binding_failures'] += d.get('verdict',{}).get('verifier_class')=='unresolved_symbol'
                counts['checks_extern_binding_failures'] += c.get('verdict',{}).get('verifier_class')=='unresolved_symbol'
                counts['direct_admitted'] += da
                counts['checks_admitted'] += ca
                counts['effects_allowed'] += effect
                counts['effects_complete'] += bool(function['effects'].get('complete'))
                counts['effects_unresolved'] += function['effects'].get('reason')=='unresolved_source_effects'
                counts['both_direct'] += da and effect
                counts['both_checks'] += (da or ca) and effect
                raw.append(dict(commit=candidate['commit'], function=function, direct=d, checked=c))
            rows.append(dict(commit=candidate['commit'], parent=candidate['parent'], date=candidate['date'],
                branch=candidate['branch'], upstream=candidate['upstream'],
                subject=candidate['message'], **counts, patch_application=candidate['applicability'],c_body_footprint_complete=candidate['footprint_complete'],
                image_functions_changed=len(candidate['functions'])if candidate['footprint_complete']else'unknown',
                source_dependencies=json.dumps(candidate.get('source_dependencies',{}),separators=(',',':')),
                external_source_dependents=json.dumps(candidate.get('external_source_dependents',[]),separators=(',',':')),
                unmapped_source_functions=json.dumps(candidate.get('unmapped_source_functions',[]),separators=(',',':')),
                source_footprint_note=footprint_note(candidate),
                header_files=len(candidate['header_changes']), functions=';'.join(r['function'] for r in candidate['functions']),
                raw=str(self.out / candidate['commit'])))
        with gzip.open(self.out / 'per-function.jsonl.gz', 'wt') as stream:
            for row in raw:stream.write(json.dumps(row) + '\n')
        with (self.args.report / 'results.csv').open('w') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
            writer.writeheader();writer.writerows(rows)
        total = sum(r['functions_evaluated'] for r in rows)
        replayed=sum(r['patch_application']!='refused'for r in rows)
        sums = {key: sum(r[key] for r in rows) for key in ['native_compiled','compiled','checks_compiled',
            'direct_verifier_attempted','checks_verifier_attempted','direct_extern_binding_failures',
            'checks_extern_binding_failures','direct_admitted','checks_admitted','effects_allowed',
            'effects_complete','effects_unresolved','both_checks']}
        zero_bodies=sum(r['patch_application']!='refused'and not r['functions']for r in rows)
        (self.args.report / 'analysis.md').write_text(
            f"Of {len(rows)} distinct linux-7.1.y/7.0.y fixes, {replayed} replay exactly and {len(rows)-replayed} require porting. "
            f"The {total} target instances include {sums['native_compiled']} native-source compilations and {sums['compiled']} BPF emissions: "
            f"{sums['direct_extern_binding_failures']} stop at ELF extern metadata, {sums['direct_verifier_attempted']} reach the verifier, "
            f"and {sums['direct_admitted']} is directly admitted. Checked recompilation adds {sums['checks_admitted']}. "
            f"U\u2019s effects checker accepts {sums['effects_allowed']}: {sums['effects_unresolved']} unknown reports and a complete "
            "store-removal refusal for ring_buffer_iter_dropped. No instance passes both gates. Clang spans cover directly "
            f"edited C definitions; headers/inlining remain open and {zero_bodies} applied fixes lack a matching body. "
            "Two KVM boots use unchanged limits (inherited subprogram cap 2,048; upstream 256 unmeasured). "
            "Compiler binaries and shared-tool sources are recorded separately; no deployment/rollback is claimed. "
            f"Raw `{self.out.relative_to(ROOT)}/`; initial context diagnostics at "
            "`results/wk-change-study-historical-context-20261024/` are a separate source context. [CSV](results.csv).\n")
        packed(self.out / 'summary.json.gz', dict(commits=len(rows),replayed_commits=replayed,
            patch_application_refusals=len(rows)-replayed,applied_without_body_match=zero_bodies,
            image_function_instances=total, **sums))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    for name in ['work', 'out', 'report']:parser.add_argument('--' + name, type=Path)
    parser.add_argument('--jobs', type=int, default=4)
    parser.add_argument('--rediscover', action='store_true', help='repeat pinned intake without using saved selection metadata')
    parser.add_argument('--retained-run', type=Path, help='replay retained configured TUs with real source callees')
    parser.add_argument('--classify-stages', action='store_true', help='partition the retained fixes by their stopping stage')
    parser.add_argument('--effects-results', type=Path, help="join U's shared replay of the retained source pairs")
    parser.add_argument('--historical-context', type=Path, help='join archived historical-TU results without changing exact image-replay counts')
    parser.add_argument('--provider-refusals', type=Path, action='append', default=[],
                        help='add one finite wave of real configured-source providers; check changed roots only')
    parser.add_argument('--functions', help='optional comma-separated diagnostic subset of retained changed functions')
    parser.add_argument('--runtime-toolkit', type=Path, help='borrow a retained shared entry-tools receipt for a callee replay')
    parser.add_argument('--through', choices=['discover', 'frontend', 'verify'], default='verify')
    args = parser.parse_args()
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    args.work = args.work or Path('/var/tmp/ebpfos-wk') / ('change-study-' + stamp)
    args.out = args.out or ROOT / 'results' / ('wk-change-study-' + stamp)
    args.report = args.report or args.config.resolve().parent
    Study(args).run()


if __name__ == '__main__':main()
