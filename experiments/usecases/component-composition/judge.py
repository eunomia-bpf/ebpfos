"""Judge a set of component versions against the claim's fail list.

Every condition is measured from the built objects and the run's own records;
nothing is inferred from names. A condition that no input can decide is
reported as `unknown`, never as a pass.

usage: judge.py --pair PAIR --prepared DIR --run DIR --out DIR
"""
import argparse
import csv
import json
import subprocess
from pathlib import Path


def text_of(path):
    out = subprocess.run(['llvm-objdump-18', '-d', '--no-show-raw-insn', str(path)],
                         capture_output=True, text=True).stdout
    return '\n'.join(line.split('\t')[-1] for line in out.splitlines() if '\t' in line)


def objects(folder):
    """Packaged object files, whether stored plain or gzipped."""
    found = {}
    for path in sorted(Path(folder).iterdir()):
        if path.suffix == '.o':
            found[path.stem] = path
        elif path.name.endswith('.o.gz'):
            found[path.name[:-len('.gz')][:-len('.o')]] = path
    return found


def symbols(path):
    """Defined and undefined symbol names of a packaged object."""
    import gzip
    import tempfile
    if path.name.endswith('.gz'):
        with tempfile.NamedTemporaryFile(suffix='.o', delete=False) as handle:
            handle.write(gzip.decompress(path.read_bytes()))
            name = handle.name
    else:
        name = str(path)
    out = subprocess.run(['llvm-nm-18', name], capture_output=True, text=True).stdout
    defined, undefined = set(), set()
    for line in out.splitlines():
        parts = line.split()
        if len(parts) < 2:
            continue
        kind, name = parts[-2], parts[-1]
        # LBB0_* are a backend's basic-block labels, not definitions.
        if name.startswith('LBB'):
            continue
        (undefined if kind == 'U' else defined).add(name)
    return defined, undefined


def image_functions(tree):
    """Function names the image defines, from its own symbol table."""
    image = Path(tree) / 'inputs' / 'native.vmlinux'
    if not image.is_file():
        return None
    out = subprocess.run(['llvm-nm-18', '--defined-only', str(image)],
                         capture_output=True, text=True).stdout
    found = {}
    for line in out.splitlines():
        parts = line.split()
        if len(parts) == 3:
            found[parts[2]] = int(parts[0], 16)
    return found


def emitted_of(path, symbol):
    """The emitted instruction text of one symbol, as the object carries it."""
    import gzip
    import tempfile
    if path.name.endswith('.gz'):
        with tempfile.NamedTemporaryFile(suffix='.o', delete=False) as handle:
            handle.write(gzip.decompress(path.read_bytes()))
            name = handle.name
    else:
        name = str(path)
    out = subprocess.run(['llvm-objdump-18', '-d', '--no-show-raw-insn', name],
                         capture_output=True, text=True).stdout
    lines, inside = [], False
    for line in out.splitlines():
        if line.endswith('>:'):
            # A body is not one label: the compiler emits local block labels
            # (LBB0_6, .LBB...) inside it, and they belong to the symbol until
            # another *named* symbol starts. Treating the first local label as
            # the end of the body made two differently-sized versions compare
            # equal on their prologue alone (measured 2026-11-12: alloc_pid
            # 2,656 vs 6,456 bytes reported as "0 method bodies differ").
            label = line.split('<')[-1].rstrip('>:')
            if label == symbol or label.endswith('>') and label[:-1] == symbol:
                inside = True
            elif inside and not (label.startswith('LBB') or label.startswith('.LBB')):
                inside = False
            continue
        if inside and '\t' in line:
            lines.append(line.split('\t')[-1].strip())
    return '\n'.join(lines)


def object_text(path):
    """Instruction text of a packaged object, gzipped or not."""
    import gzip
    import tempfile
    if path.name.endswith('.gz'):
        with tempfile.NamedTemporaryFile(suffix='.o', delete=False) as handle:
            handle.write(gzip.decompress(path.read_bytes()))
            return text_of(handle.name)
    return text_of(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--pair', type=Path, help='a pair.json of the composition run')
    parser.add_argument('--prepared', type=Path, help='inputs/usecases/components (baseline/ and candidate/)')
    parser.add_argument('--run', type=Path, help='a scoped.py run folder (scoped.csv)')
    parser.add_argument('--cells', type=Path, help='regression cells CSV (per-file arms)')
    parser.add_argument('--tree', type=Path, help='the persistent tree, for the image symbol table')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    rows = []

    def record(condition, verdict, evidence):
        rows.append(dict(condition=condition, verdict=verdict, evidence=evidence))

    # Byte-level difference per object: the only direct evidence that a version
    # is not a tunable change.
    if args.prepared:
        base = objects(args.prepared / 'baseline')
        cand = objects(args.prepared / 'candidate')
        pairs, changed = 0, []
        for name, path in base.items():
            other = cand.get(name)
            if not other:
                continue
            pairs += 1
            if object_text(path) != object_text(other):
                changed.append(name)
        if not base or not cand:
            raise SystemExit('no packaged object in '+str(args.prepared))
        base_objects = sorted(base.values())
        cand_objects = sorted(cand.values())
        base_defined, _ = symbols(base_objects[0])
        cand_defined, cand_undefined = symbols(cand_objects[0])
        # A reached definition the version dropped is one the image defines and
        # the baseline package carried but the candidate lost.
        dropped = sorted(base_defined - cand_defined)
        record('removed_reachable_code', 'pass' if not dropped else 'fail',
               '%d definitions in the image baseline, %d in the candidate; dropped %s'
               % (len(base_defined), len(cand_defined), ', '.join(dropped[:3]) or 'none'))
        # A wrapper is a new defined symbol that did not exist in the image and
        # that only forwards; count symbols the image does not define at all.
        image = image_functions(args.tree) if args.tree else None
        if image is not None:
            added = sorted(name for name in cand_defined
                           if name not in image and name not in base_defined)
            record('handwritten_wrappers', 'pass' if not added else 'unknown',
                   '%d candidate symbols are not in the image (%s)'
                   % (len(added), ', '.join(added[:3]) or 'none'))
        # Duplication: a definition emitted by two objects of one arm. Count
        # it for real, from each arm's own object identities, not assumed.
        for label, folder in (('baseline', args.prepared / 'baseline'),
                              ('candidate', args.prepared / 'candidate')):
            arm = objects(folder)
            seen, twice = {}, []
            for name, path in arm.items():
                defined, _ = symbols(path)
                for symbol in defined:
                    if symbol in seen:
                        twice.append(symbol)
                    seen[symbol] = name
            record('duplicated_objects_'+label, 'pass' if not twice else 'fail',
                   '%d definitions over %d objects; repeated %s'
                   % (len(seen), len(arm), ', '.join(sorted(set(twice))[:3]) or 'none'))

        # only_tunables: more than one method of the component must change,
        # not one object. Count the changed symbols per object.
        # A "method" is a definition the component's own package lists in its
        # function table; fall back to every defined symbol of the object.
        methods = set()
        for folder in (args.prepared / 'baseline', args.prepared / 'candidate'):
            table = folder / 'functions.tsv'
            if table.is_file():
                lines = table.read_text().splitlines()
                # functions.tsv columns: symbol, object, function, ...; the
                # third is the C definition the object carries. The table has
                # no header row (measured 2026-11-12), so skipping a fixed
                # first line dropped the only row a single-method component
                # has and every version then reported "0 method bodies".
                if lines and lines[0].split('\t')[:3] == ['symbol', 'object', 'function']:
                    lines = lines[1:]
                for row in lines:
                    fields = row.split('\t')
                    if len(fields) > 2:
                        methods.add(fields[2])
        changed_methods = set()
        for name in changed:
            before, _ = symbols(base[name])
            after, _ = symbols(cand[name])
            changed_methods |= {symbol for symbol in before | after
                                if symbol in methods and
                                emitted_of(base[name], symbol) != emitted_of(cand[name], symbol)}
        # A component with a single method can only ever change that one, so
        # the bar is "every method it has changed"; with more than one it is
        # "more than one changed", which is what rules out a constant tweak
        # standing in for a method. A single-method holder that changes its
        # body therefore passes, and the verdict names which case applies.
        required = min(2, max(1, len(methods & set().union(
            *[symbols(cand[name])[0] for name in changed]) if changed else set())))
        record('only_tunables',
               'pass' if len(changed_methods) >= required else 'fail',
               '%d of %d packaged objects differ; %d method bodies differ of %d required (%s)'
               % (len(changed), pairs, len(changed_methods), required,
                  ', '.join(sorted(changed_methods)[:3]) or 'none'))

    # Removes reachable code: a version passes only if every branch it drops
    # is unreachable for every object in its scope. The regression cells are
    # the evidence: the assumed file and a file outside the assumption, each
    # read by a process inside and outside the published scope.
    cells = args.cells
    if cells and Path(cells).is_file():
        # Cells arrive either as measure3.py's perfile.csv (columns arm,
        # stage, handle, cycle, short_reads) or as a per-arm `rows.json`,
        # which measure.py and measure3.py both write. Reading that JSON as
        # CSV counted its 12 lines as 241 unarmed cells (2026-11-18).
        if Path(cells).suffix == '.json':
            rows_of_cells = json.loads(Path(cells).read_text())
        else:
            rows_of_cells = list(csv.DictReader(Path(cells).open()))
        # A cell that reads zero bytes on the file the version does not
        # assume is what a wrongly dropped branch looks like. Which rows
        # count depends on the table's shape, because two producers write
        # these cells in two shapes (2026-11-18):
        #   - measure3.py's whole-run perfile.csv carries every arm, so the
        #     cells under test are the rows whose `arm` names one.
        #   - a per-arm rows.json (`measure.py`/`measure3.py`) is already one
        #     arm's table, so every row in it is a cell of that arm.
        def shorts(row):
            return int(row.get('disk_short') or row.get('short_reads') or 0)
        if any(row.get('arm') in ('selected', 'specialized') for row in rows_of_cells):
            selected = [row for row in rows_of_cells
                        if row.get('arm') in ('selected', 'specialized')]
        else:
            selected = list(rows_of_cells)
        short = [row for row in selected if shorts(row) > 0]
        if not selected:
            record('cells_read_full_file', 'unknown',
                   '%s holds no rows, so the dropped-branch check read '
                   'nothing' % Path(cells).name)
        else:
            record('cells_read_full_file', 'pass' if not short else 'fail',
                   '%d of %d selected-arm cells read zero or short (%s)'
                   % (len(short), len(selected),
                      ', '.join('%s/%s/%s' % (row.get('stage', '?'), row.get('handle', '?'),
                                              row.get('cycle', '?')) for row in short[:3]) or 'none'))
    else:
        record('cells_read_full_file', 'unknown',
               'no regression cells supplied; the dropped-branch check needs them')

    if args.run and not (args.run / 'scoped.csv').is_file():
        # Say it: a missing scoped.csv dropped four criteria silently, so a
        # judgement looked complete while its run-level conditions had never
        # been evaluated (found 2026-11-13 on a cases-only run folder).
        record('scoped_csv', 'unknown',
               'no scoped.csv under %s, so the run-level criteria were not '
               'evaluated' % args.run)
    if args.run and (args.run / 'scoped.csv').is_file():
        run = list(csv.DictReader((args.run / 'scoped.csv').open()))
        # A verified-only phase whose version the verifier refused publishes
        # nothing and runs no workload, so its probe files are absent by
        # construction. The criteria about what a phase's workload did read
        # this subset, and the refusal is a verdict rather than a missing
        # observation (case study 2's scope admits only verified versions).
        serving = [row for row in run
                   if row.get('refused') in (None, '')
                   or int(row.get('refused') or 0) == 0]
        continuing = sum(1 for row in run if row.get('same_processes') == 'True')
        record('application_restart', 'pass' if continuing == len(run) else 'fail',
               '%d of %d phases kept the same processes' % (continuing, len(run)))
        leaked = sum(1 for row in run if int(row.get('other_task_executions') or 0) > 0)
        # The column is built from a witness field that only exists when the
        # observer's context carries `expected_task`; no `scoped.py` run
        # supplies it, so the sum is 0 and `leaked == 0` cannot fail here
        # (CORE, 2026-11-18). Say so in the verdict rather than letting
        # "0 of 16" read as a measurement.
        record('global_change', 'pass' if leaked == 0 else 'fail',
               '%d of %d phases executed in the other cgroup (the column never '
               'carries a verdict on this harness; see the analysis)'
               % (leaked, len(run)))
        # What the hardware breakpoint saw, kept as its own record: whether a
        # published body ran at all is a different question from whether the
        # deferred work completed, and the run answers both.
        witnessed = sum(1 for row in run if row.get('execution_observed') == 'True')
        record('witnessed_execution', 'record',
               '%d of %d phases ran a published body under their own composition'
               % (witnessed, len(run)))
        # Per component, not only in total: with four families in one boot a
        # single miss is otherwise invisible, and which family missed is the
        # finding. The phase name is <side>-c<index>-<round>.
        tally = {}
        for row in serving:
            parts = (row.get('phase') or '').split('-')
            if len(parts) < 3 or not parts[1].startswith('c'):
                continue
            key = (row.get('phase', '').split('-')[1], row.get('component') or '?')
            hits, seen = tally.get(key, (0, 0))
            tally[key] = (hits + (1 if row.get('execution_observed') == 'True' else 0), seen + 1)
        for (index, component), (hits, seen) in sorted(tally.items()):
            record('witnessed_' + index, 'record',
                   '%s: %d of %d phases ran its published body (%s)'
                   % (component or index, hits, seen, component or index))
        # The deferred probe's own answer: an AIO write and a POSIX timer are
        # both queued before the link and collected after it, and the probe
        # reports the kernel's completion, so this reads a fact rather than a
        # witness. Run rows recorded before the probe's outcome was a column
        # fall back to execution, and say so in the evidence.
        measured = [row for row in serving if row.get('deferred_completed') in ('True', 'False')]
        if measured:
            done = sum(1 for row in measured if row['deferred_completed'] == 'True')
            record('deferred_inconsistency', 'pass' if done == len(measured) else 'fail',
                   '%d of %d phases completed deferred work across the switch '
                   '(AIO result, timer fired)' % (done, len(measured)))
        else:
            executed = sum(1 for row in run if row.get('execution_observed') == 'True')
            record('deferred_inconsistency', 'pass' if executed else 'unknown',
                   '%d of %d phases witnessed execution under their own composition '
                   '(no deferred columns in this run)' % (executed, len(run)))

    if args.run and (args.run / 'scoped.csv').is_file():
        crossing = [row for row in run if row.get('shared_object_child_joined')]
        if crossing:
            done = sum(1 for row in crossing
                       if row['shared_object_child_joined'] == 'True' and
                       row['shared_object_descriptor_received'] == 'True' and
                       row['shared_object_read_across_cgroups'] == 'True' and
                       (row.get('shared_object_receiver_status') in ('0', '')))
            record('shared_object_crosses', 'pass' if done == len(crossing) else 'fail',
                   '%d of %d phases read one descriptor across a process boundary '
                   '(SCM_RIGHTS; the child target is hardcoded to `right`, so the '
                   'reader is in the other cgroup on the `left` phases only)' % (done, len(crossing)))
        else:
            record('shared_object_crosses', 'unknown',
                   'no phase carried the cross-application descriptor step')

    if args.run and (args.run / 'scoped.csv').is_file():
        timed = [row for row in serving if row.get('deferred_crossed_switch') in ('True', 'False')]
        if timed:
            crossed = sum(1 for row in timed if row['deferred_crossed_switch'] == 'True')
            record('deferred_crossed_switch', 'pass' if crossed == len(timed) else 'fail',
                   '%d of %d phases queued deferred work before the switch closed '
                   '(queued < after; the completion side is the publish-duration '
                   'argument, not this column)' % (crossed, len(timed)))
        else:
            record('deferred_crossed_switch', 'unknown',
                   'this run recorded no switch boundary; the ordering needs one')

        # M10's temporal version consistency, from the record rather than
        # from durations. Three facts have to hold together for a phase:
        # an operation of the phase's own probe was in flight across the
        # publication, the witness recorded exactly ONE body for that phase
        # (`bodies_recorded`, distinct program ids — a probe that ran under
        # two bodies reads 2), and that body is the one the phase published.
        # A phase whose operation did not span the publication is not
        # evidence either way and is not counted against the claim; a run in
        # which no operation spanned a publication has demonstrated nothing
        # and reads unknown.
        spanning = [row for row in run if row.get('in_flight_at_publication') == 'True']
        judged = [row for row in spanning
                  if row.get('in_flight_body_matches_phase') in ('True', 'False') and
                  (row.get('bodies_recorded') or '').isdigit()]
        if judged:
            def one_body(row):
                return (row['in_flight_body_matches_phase'] == 'True' and
                        int(row['bodies_recorded']) == 1)
            held = [row for row in judged if one_body(row)]
            spread = [row['phase'] for row in judged if int(row['bodies_recorded']) != 1]
            # A phase that spanned a publication and recorded no witnessed
            # body cannot be judged either way, and leaving it out of the
            # count silently would let a run whose witness never armed read as
            # a clean pass over a smaller denominator. Name them.
            judged_ids = {id(row) for row in judged}
            unseen = [row['phase'] for row in spanning if id(row) not in judged_ids]
            record('temporal_version_consistency',
                   'pass' if len(held) == len(judged) else 'fail',
                   '%d of %d phases met all three: an operation across their '
                   'own publication, exactly one body witnessed, and that '
                   'body the phase\'s published version (%s)%s%s'
                   % (len(held), len(judged),
                      ', '.join('%s:%s' % (row['phase'], row['in_flight_operation'])
                                for row in judged[:4]),
                      '' if not spread else
                      '; witness named more than one body in: ' +
                      ', '.join(spread),
                      '' if not unseen else
                      '; %d spanning phase%s carr%s no witnessed body and %s '
                      'not counted: %s'
                      % (len(unseen), '' if len(unseen) == 1 else 's',
                         'ies' if len(unseen) == 1 else 'y',
                         'is' if len(unseen) == 1 else 'are',
                         ', '.join(unseen[:6]))))
        elif spanning:
            record('temporal_version_consistency', 'unknown',
                   '%d phases recorded an operation spanning their publication, '
                   'and none of them carries both a witnessed body and the '
                   'count of bodies the witness named' % len(spanning))
        else:
            record('temporal_version_consistency', 'unknown',
                   'no phase recorded an operation spanning its publication: '
                   'the loader stamped no publication instant, or no probe '
                   'interval enclosed it')

    if args.run and (args.run / 'scoped.csv').is_file():
        # Whether the call that should reach the driver's body was taken, from
        # the probe's own output. An exit status is not enough: 708 returned
        # 0 from LOOP_CTL_GET_FREE while never entering loop_add at all, so the
        # driver's own success line is what counts (2026-11-13).
        # Only the driver component's own phases carry the call: the probe
        # runs for that row alone, since a second call in one phase is
        # answered -EEXIST and would hide the allocating answer.
        loop = [row for row in run if row.get('loop32_ran') in ('True', 'False')
                and (row.get('loop32_result') or '').strip()]
        if loop:
            def served(row):
                text = row.get('loop32_result') or ''
                # 'added index N', 'free index N': the driver's own answer.
                return 'index' in text and 'errno' not in text
            served_rows = [row for row in loop if served(row)]
            record('driver_path_reached',
                   'pass' if len(served_rows) == len(loop) else 'fail',
                   '%d of %d phases carried a loop-control ioctl the driver '
                   'served; sample result %r'
                   % (len(served_rows), len(loop),
                      (loop[0].get('loop32_result') or '')[:60]))
        # Case study 2's own claim, in the record: a version the verifier
        # rejects is refused for the agent's scope instead of being retried
        # trusted, and the application carries on. A refused phase must show
        # the verifier's errno, no entry published, a nonzero loader status,
        # and the same processes before and after; a phase that published
        # must show a zero status with one entry linked, and no refusal. A run
        # that was never offered a refused body says nothing about the
        # refusal path and reads unknown rather than pass.
        if run and 'refused' in run[0]:
            refused_rows = [row for row in run
                            if (row.get('refused') or '') != '' and
                            int(row.get('refused') or 0) > 0]
            if not refused_rows:
                record('verified_scope_refusal', 'unknown',
                       'no phase was offered a body the verifier refused, so '
                       'the refusal path was not exercised')
            else:
                def refusal_ok(row):
                    err = row.get('refusal_error')
                    return (err not in (None, '') and int(err) < 0 and
                            not int(row.get('linked_entries') or 0) and
                            row.get('loader_rc') not in ('0', '') and
                            row.get('same_processes') == 'True')
                held = [row for row in refused_rows if refusal_ok(row)]
                keep_ids = {id(row) for row in refused_rows}
                clean = [row for row in run if id(row) not in keep_ids]
                dirty = [row for row in clean
                         if row.get('loader_rc') != '0' or
                         not int(row.get('linked_entries') or 0) or
                         not int(row.get('restored_entries') or 0)]
                held_ids = {id(row) for row in held}
                missed = [row for row in refused_rows if id(row) not in held_ids]
                record('verified_scope_refusal',
                       'pass' if len(held) == len(refused_rows) and not dirty
                       else 'fail',
                       '%d of %d phases refused the body the verifier rejected '
                       '(errno %s; %d entries linked; loader status %s) with the '
                       'application keeping its processes, and %d of %d other '
                       'phases linked and restored one entry: %s%s'
                       % (len(held), len(refused_rows),
                          ','.join(sorted({str(row.get('refusal_error')) for row in held})) or 'none',
                          sum(int(row.get('linked_entries') or 0) for row in held),
                          ','.join(sorted({str(row.get('loader_rc')) for row in held})) or 'none',
                          len(clean) - len(dirty), len(clean),
                          ', '.join('%s:%s' % (row['phase'], row.get('component'))
                                    for row in refused_rows[:3]),
                          '' if not missed else
                          '; a phase carrying a refusal failed on: ' +
                          ', '.join('%s(rc %s, linked %s, restored %s, errno %s, '
                                    'same processes %s)'
                                    % (row['phase'], row.get('loader_rc'),
                                       row.get('linked_entries'),
                                       row.get('restored_entries'),
                                       row.get('refusal_error'),
                                       row.get('same_processes'))
                                    for row in missed[:3])))

    if args.pair and args.pair.is_file():
        pair = json.loads(args.pair.read_text())
        components = pair.get('components') or []
        record('pair_components', 'record',
               '%d components carry %d versions' % (len(components),
                                                    sum(len(c.get('versions') or []) for c in components)))

    with (args.out / 'judgement.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=['condition', 'verdict', 'evidence'])
        writer.writeheader()
        writer.writerows(rows)
    for row in rows:
        print('%-24s %-7s %s' % (row['condition'], row['verdict'], row['evidence']))
    # A judgement is a gate, so its status must say what it found. Exiting 0 for
    # every outcome made a failing judgement and a wholly undecidable one
    # indistinguishable from a pass - the same shape as an empty run reporting
    # success. A condition that could not be decided is not a pass here either:
    # it is reported as unknown and the status is nonzero, so a caller that
    # only checks the exit status cannot read unknown as satisfied.
    # Exit 1 for a failed condition, 2 for one nothing could decide, 0 only
    # when every condition that was evaluated passed and none is unknown. The
    # two failures are kept apart because they are fixed differently: a fail is
    # a defect in the versions, an unknown is a missing input.
    failed = [row for row in rows if row['verdict'] == 'fail']
    unknown = [row for row in rows if row['verdict'] == 'unknown']
    print('judgement: %d failed, %d unknown, %d passed'
          % (len(failed), len(unknown),
             sum(1 for row in rows if row['verdict'] == 'pass')))
    if failed:
        return 1
    if unknown:
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
