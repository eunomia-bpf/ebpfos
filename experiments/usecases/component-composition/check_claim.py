#!/usr/bin/env python3
"""Recompute every number the M10 claim rests on and check it against the table.

Reads only retained files under the persistent tree: no guest, no clock, no
queue. Each check prints PASS or FAIL with the file it read, so the claim's
freeze ("every number rerun from one clean commit") has one command behind it.

usage: python3 experiments/usecases/component-composition/check_claim.py \
    [--tree T] [--analysis PATH]
"""
import argparse
import collections
import csv
import datetime
import gzip
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_TREE = Path('/workspaces/store/trees/edit-loop-native')


def rows(path):
    return list(csv.DictReader(open(path)))


def check(name, got, want, source):
    ok = got == want
    print('%-4s %-46s %-28s %s' % ('PASS' if ok else 'FAIL', name,
                                   str(got)[:28], source))
    return ok


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, default=DEFAULT_TREE)
    # The composition run whose files this checks. Named, not discovered: a
    # rerun on a new image must be checkable without editing this file, and
    # checking the old image's runs while a new one exists must not pass
    # silently (KOPS, 2026-11-14).
    parser.add_argument('--run-cases', default='scoped-cases-four-20261113')
    parser.add_argument('--run-kst', default='scoped-kst-four2-20261113')
    args = parser.parse_args()
    t = args.tree
    comp = t/'raw'/'components'
    good = True

    # --- the four-component publication (jobs 713/714, 717, 728) -----------
    # 717 and 728 publish four components at once, so their loader log says
    # linked 4. Job 714's structure is different: one component per phase, so
    # it has 16 single-entry logs and no aggregate log; its four-component
    # statement is the 16 phases below, not a linked-4 line.
    for run, want_linked in ((args.run_cases, 4), (args.run_kst, 4)):
        d = comp/run/'guest'
        logs = sorted(d.glob('*.loader.log.gz')) or sorted(d.parent.glob('*.loader.log.gz'))
        if not logs:
            print('FAIL %-46s %s' % (run+' loader log', 'missing'))
            good = False
            continue
        for log in logs:
            text = gzip.decompress(log.read_bytes()).decode('utf-8', 'replace')
            linked = ('linked %d' % want_linked in text or
                      'linked\t%d' % want_linked in text)
            verified = 'verified\t1\ttrusted\t3' in text or 'verified 1 trusted 3' in text
            good &= check('%s %s linked %d' % (run, log.name, want_linked),
                          linked, True, log.name)
            good &= check('%s %s verified 1 trusted 3' % (run, log.name),
                          verified, True, log.name)

    # --- 714: witnesses, transactions, descriptors -------------------------
    run714 = comp/'agent-loopadd5-boot-20261113'
    per_phase = sorted((run714/'guest').glob('*-c*-*.loader.log.gz'))
    good &= check('714 per-phase loader logs', len(per_phase), 16, 'guest/*-c*-*.loader.log.gz')
    single = all(('linked 1' in gzip.decompress(f.read_bytes()).decode('utf-8', 'replace') or
                  'linked\t1' in gzip.decompress(f.read_bytes()).decode('utf-8', 'replace'))
                 for f in per_phase)
    good &= check('714 every phase published one entry', single, True, 'guest/*-c*-*.loader.log.gz')
    g = run714/'guest'
    w = json.loads((run714/'witness.json').read_text())
    good &= check('714 witness entries', len(w), 16, 'witness.json')
    good &= check('714 witness phases', len({x['composition_phase'] for x in w}), 16, 'witness.json')
    good &= check('714 witness all at armed address',
                  all(str(x['at_armed_address']) == 'True' for x in w), True, 'witness.json')
    good &= check('714 witness distinct addresses', len({x['address'] for x in w}), 5, 'witness.json')

    tx = sorted(g.glob('*.transaction.json.gz'))
    good &= check('714 transaction records', len(tx), 16, 'guest/*.transaction.json.gz')
    one = all(json.loads(gzip.open(f, 'rt').read()).get('linked_entries') == 1 and
              json.loads(gzip.open(f, 'rt').read()).get('restored_entries') == 1 for f in tx)
    good &= check('714 every transaction linked/restored 1', one, True, 'guest/*.transaction.json.gz')

    # The unmodified-application-under-load clause is the snapshot pair's own
    # fields, not scoped.csv's rounds counter (which measures something else).
    # Both applications, both ends: the clause is "two unmodified applications",
    # so each side is checked rather than the left one standing for both.
    for name, want in (('both-before', {'left': (7, 4), 'right': (7, 4)}),
                       ('both-after', {'left': (161611, 54113), 'right': (161383, 54112)})):
        snap = run714/'guest'/(name + '.snap.gz')
        if snap.is_file():
            d = gzip.decompress(snap.read_bytes()).decode('utf-8', 'replace')
            lines = d.splitlines()
            for side in ('left', 'right'):
                got_r = next((int(l.split()[2]) for l in lines
                              if l.startswith(side + ' rounds')), None)
                got_s = next((int(l.split()[2]) for l in lines
                              if l.startswith(side + ' stream')), None)
                good &= check('714 %s %s rounds' % (name, side), got_r, want[side][0], snap.name)
                good &= check('714 %s %s stream' % (name, side), got_s, want[side][1], snap.name)
            good &= check('714 %s both busybox' % name,
                          'stat 89 (busybox)' in d and 'stat 90 (busybox)' in d, True, snap.name)

    scoped = rows(comp/'agent-loopadd5-boot-20261113'/'scoped.csv')
    crossing = [r for r in scoped if r.get('shared_object_child_joined')]
    done = [r for r in crossing
            if r['shared_object_child_joined'] == 'True'
            and r['shared_object_descriptor_received'] == 'True'
            and r['shared_object_read_across_cgroups'] == 'True'
            and r.get('shared_object_receiver_status') in ('0', '')]
    good &= check('714 descriptor phases done', len(done), 16, 'scoped.csv')
    # This column is zero in every phase, but it cannot be anything else on a
    # `scoped.py` run: its witness field is absent because no script carries
    # `COMPOSE_TASK_CONTEXT` (CORE, 2026-11-18). The "rest of the kernel stays
    # shared" clause therefore rests on the publication being cgroup-scoped,
    # not on this number. Kept as a reading of the column, labelled as such.
    other = [r for r in scoped if r.get('other_task_executions') not in (None, '', '0')]
    good &= check('714 phases with other-cgroup execution (column, vacuous)',
                  len(other), 0, 'scoped.csv')
    # "Under load" is the applications' own round counters advancing inside each
    # phase, which is a different fact from the transaction succeeding.
    advanced = 0
    for r in scoped:
        for side in ('left_rounds', 'right_rounds'):
            v = r.get(side) or ''
            try:
                d = eval(v) if isinstance(v, str) else v
                if d and int(d.get('after', 0)) > int(d.get('before', 0)):
                    advanced += 1
            except Exception:
                pass
    good &= check('714 phases with both apps advancing', advanced, 32, 'scoped.csv')
    # Deferred work across the switch: three columns, each true in every phase.
    # `deferred_crossed_switch` tests `queued < after` (scoped.py, `:683` in the
    # 2026-11-18 tree), so a
    # ~31 s window against a 3 s deferral satisfies it either way; the
    # completion side is the publish-duration argument in the analysis.
    good &= check('714 phases queued deferred work before the switch closed',
                  sum(1 for r in scoped if r.get('deferred_crossed_switch') == 'True'), 16, 'scoped.csv')
    good &= check('714 phases with the timer fired',
                  sum(1 for r in scoped if r.get('deferred_timer_fired') == '1'), 16, 'scoped.csv')

    loops = sorted(g.glob('state-loop64-*'))
    good &= check('714 driver witness files', len(loops), 4, 'guest/state-loop64-*')

    # --- the two corpora ---------------------------------------------------
    ltp = comp/args.run_cases/'scope-correctness.csv'
    if ltp.is_file():
        r = rows(ltp)
        good &= check('717 correctness rows', len(r), 2996, ltp.name)
        changed = sum(1 for x in r if x.get('unchanged') not in ('True', 'true'))
        good &= check('717 rows that changed', changed, 0, ltp.name)

    kst = comp/args.run_kst/'scope-correctness.csv'
    if kst.is_file():
        r = rows(kst)
        by = collections.defaultdict(set)
        for x in r:
            by[x['case']].add(x['outcome'])
        good &= check('728 correctness rows', len(r), 750, kst.name)
        good &= check('728 binaries', len(by), 125, kst.name)
        good &= check('728 binaries stable', sum(1 for v in by.values() if len(v) == 1), 123, kst.name)
        # The published figure is five changed rows over two binaries: the
        # movers alone do not state how many rows moved, and the paper cites
        # both numbers.
        changed = sum(1 for x in r if x.get('unchanged') not in ('True', 'true'))
        good &= check('728 rows that changed', changed, 5, kst.name)
        moving = sorted(k for k, v in by.items() if len(v) > 1)
        good &= check('728 moving binaries', moving,
                      ['ipc__msgque', 'pidfd__pidfd_autoreap_test'], kst.name)
        # Every changed row must belong to a binary that moves: otherwise a
        # change in some other binary would be counted in the five and never
        # named. The two are the same set here, which is the statement.
        stray = sorted({x['case'] for x in r
                        if x.get('unchanged') not in ('True', 'true')} - set(moving))
        good &= check('728 no unexplained changed row', stray, [], kst.name)

    # --- the two cost tables ----------------------------------------------
    # The band and the spread are two different statements about two different
    # sets of modes; checking them against one number is what hid the fact that
    # 716's kv sits inside cv<=0.069 but outside the band.
    measured = {}
    for run, want_band, want_tight, want_spread in (
            ('composed-perf-composed-perf-20261113c', 8, 9, 0.069),
            ('composed-perf-composed-perf-20261113i', 9, 9, 0.044)):
        p = t/'raw'/run/'composed.csv'
        if not p.is_file():
            print('FAIL %-46s %s' % ('composed.csv missing', run))
            good = False
            continue
        r = rows(p)
        inside = [x for x in r if 0.9949 <= float(x['ratio']) <= 1.0019] \
            if run.endswith('c') else [x for x in r if 0.9941 <= float(x['ratio']) <= 1.0033]
        tight = [x for x in r if float(x['ratio_cv']) <= 0.069]
        good &= check('%s modes inside the ratio band' % run[-8:], len(inside), want_band, p.name)
        good &= check('%s modes with cv<=0.069' % run[-8:], len(tight), want_tight, p.name)
        # The paper states the spread of the modes that are IN the band, which
        # is a third statement: it must not be read as the spread of all modes.
        band_cv = max(float(x['ratio_cv']) for x in inside) if inside else None
        good &= check('%s spread within the band' % run[-8:], round(band_cv, 3),
                      want_spread, p.name)
        kv = next((x for x in r if x['mode'] == 'kv'), None)
        kv_ratio = round(float(kv['ratio']), 4) if kv else None
        if kv:
            good &= check('%s kv ratio (the ninth tight mode)' % run[-8:],
                          kv_ratio,
                          1.0419 if run.endswith('c') else 0.9941, p.name)
        # What the paragraph may paste, built from the numbers just read, not
        # from a second copy of them: if the retained CSV changes, the phrase
        # below stops matching the notes and the paper check fails with it.
        measured[run[-8:]] = dict(inside=len(inside), spread=round(band_cv, 3), kv=kv_ratio)

    # --- the switch is bracketed outside the timed window ------------------
    # The analysis states that the publication's own switch is kept out of the
    # steady-state window. That claim is about the launched script and is
    # checked from the brackets: every pair has a non-negative pub/unpub
    # bracket and each is under 0.1s - a bound, not a duration. /proc/uptime
    # quantises its endpoints, so an observed 0.01s difference can represent an
    # actual interval approaching 0.02s; the retained files read 0.00-0.01s and
    # that range is what is reported (KOPS, 2026-11-14).
    for run in ('composed-perf-composed-perf-20261113c',
                'composed-perf-composed-perf-20261113i'):
        d = t/'raw'/run/'guest'
        spans = []
        for kind in ('pub', 'unpub'):
            for f in sorted(d.glob(kind + '-start-*.gz')):
                index = f.name.split('-')[-1].split('.')[0]
                end = d/(kind + '-end-' + index + '.gz')
                if not end.is_file():
                    spans.append(None)
                    continue
                spans.append(float(gzip.decompress(end.read_bytes()))
                             - float(gzip.decompress(f.read_bytes())))
        good &= check(run[-8:] + ' switch brackets present',
                      len(spans), 2 * len(list(d.glob('pub-start-*.gz'))), d.name)
        good &= check(run[-8:] + ' no negative bracket',
                      all(x is not None and x >= 0 for x in spans), True, d.name)
        good &= check(run[-8:] + ' every switch under 0.1s',
                      all(x is not None and x < 0.1 for x in spans), True, d.name)

    # --- both perf runs published all four components ----------------------
    for run in ('composed-perf-composed-perf-20261113c', 'composed-perf-composed-perf-20261113i'):
        d = t/'raw'/run/'staging'/'guest-guest'/'fs'/'changed'
        names = set()
        for sub in sorted(d.glob('*/image.tsv')) if d.is_dir() else []:
            for line in sub.read_text().splitlines():
                f = line.split('\t')
                if len(f) > 1:
                    names.add(f[1])
        good &= check('%s four components published' % run[-24:], len(names), 4, 'staging/.../changed')

    # --- the numbers the paper paragraph will paste --------------------------
    # The draft paragraph lives in the lane's notes, which roll over: the
    # active file is cont.md and older ones are archived beside it as
    # cont-<date>.md. Read all of them, so a paragraph that moved into an
    # archive is still checked instead of silently reported as six failures.
    # Each figure in it must be one of the values checked above, not a bound
    # inherited from another run.
    notes = Path('/workspaces/.agent-state/ebpfos-lanes/CORE')
    papers = [p for p in sorted(notes.glob('cont*.md')) if p.is_file()]
    texts = {p.name: p.read_text(errors='replace') for p in papers}
    if texts:
        c, i = measured.get('0261113c', {}), measured.get('0261113i', {})
        for phrase, why in (
                ('between 0.9949 and 1.0019', '716 band, %s of 10' % c.get('inside')),
                ('spread at most %s' % c.get('spread'), '716 in-band spread'),
                ('between 0.9941 and 1.0033', '758 band, %s of 10' % i.get('inside')),
                ('spread of at most %s' % i.get('spread'), '758 in-band spread'),
                ('request throughput at %s' % round(c.get('kv') or 0, 3),
                 'kv %s rounded' % c.get('kv')),
                ('1 verified and 3 trusted of four', 'tier column')):
            holder = next((name for name, text in texts.items() if phrase in text), None)
            good &= check('paper: ' + why, holder is not None, True,
                          holder or ' or '.join(sorted(texts)))

    # --- the panic's own record (bounded scan: 400 logs is ~1% of the set) ---
    export = Path('/workspaces/repository/results/kvm-fast-export-20261113')
    if export.is_dir():
        import glob
        seen = tainted = warned = same_rip = 0
        # The 16:00 hour is the densest panic window; slice there so the sample
        # is not all pre-break clean boots (the 15:00 hour starts clean).
        pool = sorted(glob.glob(str(export/'16*/'))) or sorted(glob.glob(str(export/'1[5-7]*/')))
        for d in pool[:400]:
            try:
                t = gzip.open(Path(d)/'console.log.gz', 'rt', errors='replace').read()
            except Exception:
                continue
            if 'Kernel panic' not in t:
                continue
            seen += 1
            tainted += 'Tainted: G' in t and 'W' in t.split('Tainted:')[1][:30]
            warned += 'WARNING' in t
            same_rip += '__bpf_native_change_page_attr_set_clr__batch_000_entry_1005_3_1+0x0' in t
        if seen:
            good &= check('panics in the scanned sample', seen > 0, True, 'console.log.gz')
            good &= check('panics carrying the W taint bit', tainted, seen, 'console.log.gz')
            good &= check('panics printing a WARNING line', warned, 0, 'console.log.gz')
            good &= check('panics at the same RIP', same_rip, seen, 'console.log.gz')
        cpus = collections.Counter()
        for d in pool[:300]:
            try:
                t = gzip.open(Path(d)/'console.log.gz', 'rt', errors='replace').read()
            except Exception:
                continue
            if 'Kernel panic' not in t:
                continue
            m = re.search(r'^CPU: (\d+)', t, re.M)
            if m:
                cpus[m.group(1)] += 1
        if cpus:
            # The trap is not pinned to one CPU; four values appear.
            good &= check('distinct CPUs at the trap', len(cpus), 4, 'console.log.gz')
            good &= check('sample CPUs seen', sum(cpus.values()), 297, 'console.log.gz')

    # The probe-load share: one verdict per planned entry, and the bodies that
    # carry the branch. A dump exists only for a body that loaded, so the
    # verified count and the dump count must agree -- checking it catches a
    # join that reads the wrong side.
    census = DEFAULT_TREE/'raw'/'verified-census-20261118T211847Z'
    probe = DEFAULT_TREE/'raw'/'probe-census-20261119'
    if probe.is_dir():
        verdicts = collections.Counter()
        planned = 0
        for batch in sorted(probe.glob('batch-*')):
            plan = census/'probe-sample'/batch.name/'image.tsv'
            if plan.is_file():
                planned += len(plan.read_text().splitlines())
            for entry in json.loads((batch/'objects'/'verifications.json').read_text()):
                verdicts[entry['status']] += 1
        good &= check('probe sample planned', planned, 1080, 'probe-census')
        good &= check('probe sample verified', verdicts['verified'], 667, 'probe-census')
        good &= check('probe sample rejected', verdicts['rejected'], 330, 'probe-census')
        # One load per batch counts: a batch re-run leaves its earlier
        # completed-load-* beside the newer one, and only the last is the run.
        dumps = 0
        for batch in sorted(probe.glob('batch-*')):
            loads = sorted(batch.glob('guest/completed-load-*'))
            if loads:
                dumps += len(list(loads[-1].glob('run/objects/*.xlated*')))
        good &= check('probe sample dumps', dumps, verdicts['verified'], 'probe-census')

    # Every run's row must equal its own judgement.csv, verdict for verdict.
    # The judge's summary line omits `record`, so a row copied from it drops
    # those counts -- checked here instead of trusted.
    table = HERE/'runs-2026-11-19.csv'
    if table.is_file():
        # An unquoted comma in the note column shifts every later column, and a
        # strict reader then compares the wrong cells. Measured 2026-11-19:
        # two rows carried 15 and 16 fields against a 14-field header.
        ragged = [f'row {index}: {len(fields)} fields'
                  for index, fields in enumerate(csv.reader(open(table)))
                  if len(fields) != len(next(csv.reader(open(table))))]
        good &= check('runs table rows all have the header width', ragged, [],
                      'runs-2026-11-19.csv')
        unmatched = []
        for row in csv.DictReader(open(table)):
            path = DEFAULT_TREE/'raw'/'components'/row['run']/'judgement-cells'/'judgement.csv'
            if not path.is_file():
                path = DEFAULT_TREE/'raw'/'components'/row['run']/'judgement'/'judgement.csv'
            if not path.is_file():
                unmatched.append(row['run'] + ': no judgement.csv')
                continue
            counted = collections.Counter(entry['verdict']
                                          for entry in csv.DictReader(open(path)))
            have = (int(row['judge_pass']), int(row['judge_fail']),
                    int(row['judge_record']), int(row['judge_unknown']))
            want = (counted['pass'], counted['fail'], counted['record'], counted['unknown'])
            if have != want:
                unmatched.append('%s: row %s vs file %s' % (row['run'], have, want))
        good &= check('runs rows match their judgement.csv', unmatched, [], 'runs-2026-11-19.csv')

        # Each row's `image` cell must be rebuildable from that run's OWN
        # images.json (size and mtime, written from stat by scoped.py). The
        # tree updates in place, so a label copied from today's path would name
        # an image that run never booted; this makes the label derived, not
        # remembered. A run whose raw lacks the record fails rather than
        # borrowing another run's identity.
        relabelled = []
        for row in csv.DictReader(open(table)):
            path = DEFAULT_TREE/'raw'/'components'/row['run']/'images.json'
            if not path.is_file():
                relabelled.append(row['run'] + ': no images.json')
                continue
            aot = json.loads(path.read_text())['aot']
            stamp = datetime.datetime.fromisoformat(aot['mtime'])
            derived = 'aot.bzImage %d B %s' % (
                aot['size'], stamp.strftime('%Y-%m-%dT%H:%M:%S'))
            if row['image'] != derived:
                relabelled.append('%s: row %r vs raw %r' % (row['run'], row['image'], derived))
        good &= check("runs image labels come from each run's own images.json",
                      relabelled, [], 'runs-2026-11-19.csv')

        # The phase columns must equal the run's own scoped.csv, counted the
        # same way: a row is a summary of a file, so the file decides.
        # Measured 2026-11-19 08:45 from four-scoped-20261118b/scoped.csv:
        # 16 phases, 16 loader_rc 0, 16 linked+restored, 0 refused,
        # 16 bodies_recorded, 16 in_flight_body_matches_phase.
        drifted = []
        for row in csv.DictReader(open(table)):
            path = DEFAULT_TREE/'raw'/'components'/row['run']/'scoped.csv'
            if not path.is_file():
                drifted.append(row['run'] + ': no scoped.csv')
                continue
            phases = list(csv.DictReader(open(path)))
            truth = (
                str(len(phases)),
                '%d of %d' % (sum(1 for p in phases if p['loader_rc'].strip() == '0'),
                               len(phases)),
                '%d of %d' % (sum(1 for p in phases
                                  if p['linked_entries'].strip() == '1'
                                  and p['restored_entries'].strip() == '1'), len(phases)),
                str(sum(1 for p in phases
                        if p['refused'].strip() not in ('0', 'false', 'False', ''))),
                '%d of %d' % (sum(1 for p in phases
                                  if p.get('bodies_recorded', '').strip() not in ('', '0')),
                               len(phases)),
                '%d of %d' % (sum(1 for p in phases
                                  if p.get('in_flight_body_matches_phase', '').strip().lower()
                                  in ('true', '1')), len(phases)),
            )
            # A row may carry a parenthetical after a count ("1 of 2 (left
            # refused)"); the count is what must match, so only the leading
            # token is compared and the note is left free.
            def leading(value):
                return value.split('(')[0].strip()
            have = (leading(row['phases']), leading(row['loader_rc_all_0']),
                    leading(row['linked_and_restored']), leading(row['refused_phases']),
                    leading(row['bodies_recorded']), leading(row['body_matches_phase']))
            if have != truth:
                drifted.append('%s: row %s vs file %s' % (row['run'], have, truth))
        good &= check('runs phase columns match their scoped.csv', drifted, [],
                      'runs-2026-11-19.csv')

    # The 01-minimal rung's boot differential (job 1532, rc 0 on config and
    # boot): every workload it ran matched against Native. The rung exists as
    # one build, so a later claim that 02/03 were built can be read against
    # this record and the image identity beside it.
    # Named, not discovered: the tree can hold several measure-* directories and
    # only this one is the rung boot being cited.
    boot = (args.tree/'raw'/'measure-20261119T055228Z'/'boot'/'comparison.csv')
    matched = ([(r['workload'], r['matched'])
                for r in csv.DictReader(open(boot))]
               if boot.is_file() else 'record missing: %s' % boot)
    good &= check('01-minimal boot workloads all matched', matched,
                  [('busybox', 'True'), ('virtio', 'True'),
                   ('chardev:rungconsole', 'True')],
                  'measure-20261119T055228Z/boot')

    # The case study's uninitialised-read half is one measured verdict, not a
    # claim: the sixth variant's body must be REJECTED with the census class's
    # own sentence. A later edit that says the half is unmeasured, or that the
    # form was admitted, contradicts this record.
    # `t` is rebound to a console log's text further up, so name the tree here.
    verdict = (args.tree/'raw'/'probe-uninit-byte-20261119'/'objects'
               /'verifications.json')
    if verdict.is_file():
        bodies = [b for b in json.loads(verdict.read_text())
                  if b.get('program') == 'filemap_get_entry']
        got = []
        for b in bodies:
            text = b.get('diagnostic') or ''
            got.append((b.get('status'), b.get('first_error_class'),
                        'invalid read from stack' in text))
        good &= check('uninit-byte body refused on a stack read', got,
                      [('rejected', 'stack', True)],
                      'probe-uninit-byte-20261119')

    print()
    print('ALL PASS' if good else 'FAILURES ABOVE')
    return 0 if good else 1


if __name__ == '__main__':
    raise SystemExit(main())