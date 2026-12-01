"""The correctness runners must not pass, crash, or lose an arm when one arm dies.

Two defects fixed here were only visible from the real failure path, not from the
comparison logic alone (KOPS, 2026-11-14):

  * guest() raises 'guest incomplete' BEFORE writing run-output.tar.gz, so an arm
    that died has no archive - and a reused output directory can still hold a
    previous run's. A runner that opens the archive anyway either raises
    FileNotFoundError (losing the arm that DID finish) or reads stale results.
  * a populated per-case dictionary with an empty return code is truthy, so
    'all(collected.get(arm))' reported success for an arm that measured nothing.

Each test calls main() with guest() mocked, so the archive handling, the CSV
schemas and the exit status are all exercised as shipped.

Run: PYTHONUSERBASE=/workspaces/store/tools/python python3 -m pytest tests/ltp-arm-pairing -q
"""
import importlib.util
import io
import json
import sys
import tarfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
RUNNERS = {
    'ltp': ROOT / 'tools' / 'eval' / 'correctness' / 'ltp.py',
    'kselftest': ROOT / 'tools' / 'eval' / 'correctness' / 'kselftest.py',
}
WIDEN = ROOT / 'tools' / 'eval' / 'correctness' / 'widen.py'


def load(kind):
    spec = importlib.util.spec_from_file_location('runner_' + kind, RUNNERS[kind])
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def archive_bytes(results, kind):
    """A run-output archive shaped the way kvm_guest writes one."""
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode='w:gz') as tar:
        for name, (rc, lines) in results.items():
            for suffix, text in (('rc', rc + '\n'), ('out', '\n'.join(lines) + '\n')):
                blob = text.encode()
                info = tarfile.TarInfo('./%s.%s' % (name, suffix))
                info.size = len(blob)
                tar.addfile(info, io.BytesIO(blob))
    return buffer.getvalue()


def stage(tmp_path, kind, names):
    """The smallest tree the runner accepts: two images and a cases directory."""
    tree = tmp_path / 'tree'
    (tree / 'inputs').mkdir(parents=True)
    for arm in ('native', 'aot'):
        (tree / 'inputs' / (arm + '.bzImage')).write_bytes(b'x')
    cases = tmp_path / 'cases'
    (cases / ('kst' if kind == 'kselftest' else 'ltp')).mkdir(parents=True)
    for name in names:
        (cases / ('kst' if kind == 'kselftest' else 'ltp') / name).write_bytes(b'x')
    return tree, cases


def run(kind, tmp_path, monkeypatch, outcomes, names=('case_a',), arms='native,aot',
        stale=None):
    """Run main() with guest() faked per arm.

    outcomes[arm] is either a results dict (written as an archive) or the string
    'incomplete' (no archive written at all, which is what a panic produces).
    stale[arm] pre-writes an archive into the output directory first, to stand
    for a reused directory holding an earlier run.
    """
    module = load(kind)
    tree, cases = stage(tmp_path, kind, names)
    out = tmp_path / 'out'
    out.mkdir()

    for arm, results in (stale or {}).items():
        (out / arm).mkdir(parents=True, exist_ok=True)
        (out / arm / 'run-output.tar.gz').write_bytes(archive_bytes(results, kind))

    def fake_guest(work, out_dir, image, files, script, label, **kwargs):
        arm = Path(out_dir).name
        got = outcomes[arm]
        Path(out_dir).mkdir(parents=True, exist_ok=True)
        if got == 'incomplete':
            raise RuntimeError(label + ' guest incomplete')
        (Path(out_dir) / 'run-output.tar.gz').write_bytes(archive_bytes(got, kind))

    monkeypatch.setattr(module, 'guest', fake_guest)
    # The guest payload (Python runtime, probe scripts) is not under test here.
    from tools.eval.workloads import applications
    monkeypatch.setattr(applications, 'measurement_files', lambda tree, out: {})
    if kind == 'ltp':
        monkeypatch.setattr(module, 'build', lambda *a, **k: None)
        argv = ['run.py', '--tree', str(tree), '--out', str(out), '--cases', str(cases),
                '--arms', arms, '--timeout', '1']
    else:
        monkeypatch.setattr(module, 'build', lambda *a, **k: [
            cases / 'kst' / name for name in names])
        # label() maps a built binary to its flat name via relative_to(SCRATCH),
        # which a fixture directory is not inside; the name is all main() needs.
        monkeypatch.setattr(module, 'label', lambda path: Path(path).name)
        argv = ['run.py', '--tree', str(tree), '--out', str(out), '--arms', arms,
                '--timeout', '1']
    monkeypatch.setattr(sys, 'argv', argv)
    status = module.main()
    # Every run names the images that produced it; without this a result
    # cannot be tied to the artifact it describes.
    recorded = json.loads((out / 'images.json').read_text())
    assert set(recorded) <= {'native', 'aot'} and recorded, recorded
    for arm, info in recorded.items():
        assert info['size'] and info['mtime'], (arm, info)
    return status, out


@pytest.mark.parametrize('kind', sorted(RUNNERS))
def test_both_arms_produce_and_agree(kind, tmp_path, monkeypatch):
    line = 'ok 1 case_a' if kind == 'kselftest' else 'TPASS case_a'
    ok = {'case_a': ('0', [line])}
    status, out = run(kind, tmp_path, monkeypatch, {'native': ok, 'aot': ok})
    assert status == 0, status
    assert (out / 'results.csv').is_file()


@pytest.mark.parametrize('kind', sorted(RUNNERS))
def test_both_arms_produce_and_differ(kind, tmp_path, monkeypatch):
    # Each runner reads its own format: LTP's TPASS/TFAIL lines, the
    # selftests' TAP 'ok N' / 'not ok N'.
    good, bad = (('0', ['ok 1 case_a']), ('1', ['not ok 1 case_a'])) if kind == 'kselftest' \
        else (('0', ['TPASS case_a']), ('1', ['TFAIL case_a']))
    status, out = run(kind, tmp_path, monkeypatch, {'native': {'case_a': good},
                                                    'aot': {'case_a': bad}})
    assert status == 1, status
    text = (out / 'differences.csv').read_text()
    assert ('not ok' in text) or ('TFAIL' in text), text


@pytest.mark.parametrize('kind', sorted(RUNNERS))
def test_one_arm_incomplete_keeps_the_other(kind, tmp_path, monkeypatch):
    """The defect: the incomplete arm has no archive, and the finished arm was lost."""
    status, out = run(kind, tmp_path, monkeypatch,
                      {'native': {'case_a': ('0', ['TPASS case_a'])}, 'aot': 'incomplete'})
    assert status == 1, status
    text = (out / 'results.csv').read_text()
    assert 'case_a' in text and ',0,' in text, text
    unpaired = (out / 'unpaired.csv').read_text()
    assert 'aot' in unpaired, unpaired
    assert (out / 'incomplete.json').is_file()


@pytest.mark.parametrize('kind', sorted(RUNNERS))
def test_both_arms_incomplete_is_not_agreement(kind, tmp_path, monkeypatch):
    status, out = run(kind, tmp_path, monkeypatch,
                      {'native': 'incomplete', 'aot': 'incomplete'})
    assert status == 1, status
    text = (out / 'results.csv').read_text()
    assert 'absent' in text, text


@pytest.mark.parametrize('kind', sorted(RUNNERS))
def test_a_stale_archive_is_not_read_for_an_incomplete_arm(kind, tmp_path, monkeypatch):
    """A reused output directory can hold the previous run's archive."""
    stale = {'aot': {'case_a': ('0', ['TPASS case_a'])}}
    status, out = run(kind, tmp_path, monkeypatch,
                      {'native': {'case_a': ('0', ['TPASS case_a'])}, 'aot': 'incomplete'},
                      stale=stale)
    assert status == 1, status
    unpaired = (out / 'unpaired.csv').read_text()
    assert 'aot' in unpaired, unpaired


@pytest.mark.parametrize('kind', sorted(RUNNERS))
def test_single_arm_with_no_results_fails(kind, tmp_path, monkeypatch):
    """--arms native succeeds on Native alone, but not when Native measured nothing."""
    status, out = run(kind, tmp_path, monkeypatch, {'native': 'incomplete', 'aot': 'incomplete'},
                      arms='native')
    assert status == 1, status


@pytest.mark.parametrize('kind', sorted(RUNNERS))
def test_single_arm_with_results_succeeds(kind, tmp_path, monkeypatch):
    status, out = run(kind, tmp_path, monkeypatch,
                      {'native': {'case_a': ('0', ['TPASS case_a'])}, 'aot': 'incomplete'},
                      arms='native')
    assert status == 0, status
    assert 'case_a' in (out / 'results.csv').read_text()


def test_widen_does_not_call_two_dead_arms_agreement(tmp_path, monkeypatch):
    """widen/run.py compares one program across both arms and had the same two
    defects: it opened the archive unconditionally and called two empty results
    'same'."""
    spec = importlib.util.spec_from_file_location('widen_run', WIDEN)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    tree = tmp_path / 'tree'
    (tree / 'inputs').mkdir(parents=True)
    for arm in ('native', 'aot'):
        (tree / 'inputs' / (arm + '.bzImage')).write_bytes(b'x')
    out = tmp_path / 'out'
    out.mkdir()

    def guest_by_call(work, out_dir, image, files, script, label, **kwargs):
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        if out_dir.name == 'aot':
            raise RuntimeError(label + ' guest incomplete')
        (out_dir / 'run-output.tar.gz').write_bytes(
            archive_bytes({'zero_pages': ('0', ['nonzero=0'])}, 'widen'))

    monkeypatch.setattr(module, 'guest', guest_by_call)
    monkeypatch.setattr(module.subprocess, 'run', lambda *a, **k: None)
    monkeypatch.setattr(sys, 'argv', ['run.py', '--tree', str(tree), '--out', str(out)])
    with pytest.raises(SystemExit) as ended:
        module.main()
    assert ended.value.code == 1, ended.value.code
    text = (out / 'result.txt').read_text()
    assert 'compared=False' in text and 'same=False' in text, text
    assert (out / 'incomplete.json').is_file()
    assert json.loads((out / 'images.json').read_text())['native']['size'], 'no image identity'


# scoped_cases.py compares each case against its OWN earlier baseline, so the
# failure mode is different from the arm-versus-arm runners: two records that
# do not exist are labelled 'silent' alike and compare unchanged (KOPS,
# 2026-11-14). A real silent case has a return code, so the code is what tells
# them apart.

SCOPED_CASES = ROOT / 'experiments' / 'usecases' / 'component-composition' / 'scoped_cases.py'


def scoped_cases():
    spec = importlib.util.spec_from_file_location('scoped_cases', SCOPED_CASES)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_compare_returns_what_main_uses(tmp_path):
    """compare() wrote its files and returned None; main() used its values."""
    module = scoped_cases()
    names = ['case_a']
    collected = {}
    for phase in module.passes(1):
        for name in names:
            for side in ('left', 'right'):
                collected[(phase, name, side)] = ('0', ['TPASS case_a'])
    rows, differences, comparison = module.compare(tmp_path, names, 1, collected)
    assert rows and comparison is not None
    assert all(row['unchanged'] for row in comparison), comparison
    assert (tmp_path / 'scope-correctness.csv').is_file()


def test_compare_does_not_call_two_missing_records_unchanged(tmp_path):
    module = scoped_cases()
    names = ['case_a']
    collected = {(phase, name, side): ('', [])
                 for phase in module.passes(1) for name in names
                 for side in ('left', 'right')}
    rows, differences, comparison = module.compare(tmp_path, names, 1, collected)
    assert all(row['observed'] is False for row in comparison), comparison
    assert all(row['unchanged'] is False for row in comparison), comparison


def test_compare_keeps_a_genuine_silent_case(tmp_path):
    """A quiet case returns rc 0 and prints no verdict; that is observed, and
    it is unchanged across phases."""
    module = scoped_cases()
    names = ['case_a']
    collected = {(phase, name, side): ('0', [])
                 for phase in module.passes(1) for name in names
                 for side in ('left', 'right')}
    rows, differences, comparison = module.compare(tmp_path, names, 1, collected)
    assert all(row['outcome'] == 'silent' for row in comparison), comparison
    assert all(row['observed'] and row['unchanged'] for row in comparison), comparison


def test_compare_treats_a_missing_baseline_as_unobserved(tmp_path):
    """The phase exists but its baseline does not: not a comparison."""
    module = scoped_cases()
    names = ['case_a']
    collected = {}
    for phase in module.passes(1):
        for name in names:
            for side in ('left', 'right'):
                collected[(phase, name, side)] = ('0', ['TPASS case_a'])
    for side in ('left', 'right'):
        collected[('plain', 'case_a', side)] = ('', [])
    rows, differences, comparison = module.compare(tmp_path, names, 1, collected)
    assert all(row['observed'] is False for row in comparison), comparison
    assert all(row['unchanged'] is False for row in comparison), comparison


# The composition runners boot one image each; they must name it, under the
# same shared lock the boot holds.

@pytest.mark.parametrize('path', [ROOT / 'tools' / 'eval' / 'composition' / 'scoped.py', SCOPED_CASES],
                         ids=lambda path: path.name)
def test_composition_runner_names_its_image_under_the_lock(path):
    name = path.name
    source = path.read_text()
    assert "images.json" in source, name
    with_block = source[source.index("with file_lock(tree/'.lock', fcntl.LOCK_SH):"):]
    # the identity and the guest call are both inside that block
    assert "images.json" in with_block.split('def ')[0], name
    assert 'guest(' in with_block.split('def ')[0], name


def test_composition_release_supplies_all_changed_private_providers(tmp_path, monkeypatch):
    import csv
    import sys
    from runtime.link import source_proposal
    folder = ROOT/'tools/eval/composition'
    monkeypatch.syspath_prepend(str(folder))
    spec = importlib.util.spec_from_file_location('composition_prepare', folder/'prepare.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    tree, out = tmp_path/'tree', tmp_path/'out'
    inventory = tree/'inputs/inventory/0/functions.tsv'
    inventory.parent.mkdir(parents=True)
    inventory.write_text('id\tfunction\tsource\n0\tfirst\tsource/fs/demo/a.c\n'
                         '1\tprivate\t/ebpfos/source/fs/demo/b.c\n')
    shared = tree/'units/compilation.json'
    shared.parent.mkdir()
    shared.write_text(json.dumps([dict(id=i, function=name) for i, name in
                                  enumerate(['first', 'private', 'unchanged'])]))
    out.mkdir()
    monkeypatch.setattr(module.subprocess, 'check_output', lambda *a, **k: 'image-pin\n')
    def probe(tree, kernel, sources, releases, output, **kwargs):
        return ([dict(source_file=path, release='v6.16', compiles='yes', source=str(out/path))
                 for path in sources], {path: ['v6.16'] for path in sources})
    monkeypatch.setattr(module, 'probe_sources', probe)
    calls = []
    def lower(tree, recipe, names, work, **kwargs):
        calls.append((names, kwargs))
        return [dict(function=name, unit=str(work/(name+'.bc')), stage='compiled') for name in names]
    monkeypatch.setattr(source_proposal, 'prepare', lower)
    result = module.release_units(tree, ['/fs/demo/'], ['v6.16'], out, jobs=2)
    records = dict(csv.reader(result.read_text().splitlines()[1:], delimiter='\t'))
    assert records['unchanged'] == str(shared.parent/'2/lowered.bc')
    assert records['first'].startswith(str(out/'candidate-units/fs/demo/a.c'))
    assert records['private'].startswith(str(out/'candidate-units/fs/demo/b.c'))
    assert all(k['lower_only'] and k['codegen_options'] == () for _, k in calls)
    assert len(calls) == 2
    # An absent candidate product stays absent, rather than acquiring its old
    # provider and silently mixing implementations in a private call.
    monkeypatch.setattr(source_proposal, 'prepare', lambda *a, **k: [])
    result = module.release_units(tree, ['/fs/demo/'], ['v6.16'], out, jobs=2)
    records = dict(csv.reader(result.read_text().splitlines()[1:], delimiter='\t'))
    assert '/absent/private.bc' in records['private']
    missing=json.loads((out/'release-selection.json').read_text())['producer_results']
    assert {r['function'] for r in missing}=={'first','private'}
    assert all(r['stage']=='source_missing' and r['reason'] for r in missing)
    # One extractor crash records the affected declaration/member while the
    # independent TU keeps its proposed provider, never its baseline body.
    import subprocess
    def failed_lower(tree,recipe,names,work,**kwargs):
        if names==['first']:
            (work/'frontend.log').write_text('invalid source function declaration type: typedef_fixture\n')
            raise subprocess.CalledProcessError(2,['units','--input','a.bc'])
        return lower(tree,recipe,names,work,**kwargs)
    monkeypatch.setattr(source_proposal,'prepare',failed_lower)
    result=module.release_units(tree,['/fs/demo/'],['v6.16'],out,jobs=2)
    records=dict(csv.reader(result.read_text().splitlines()[1:],delimiter='\t'))
    assert '/unemitted/first.bc' in records['first']
    assert records['private'].endswith('candidate-units/fs/demo/b.c/private.bc')
    receipt=json.loads((out/'candidate-units/fs/demo/a.c/producer-error.json').read_text())
    assert receipt['returncode']==2 and receipt['stage']=='producer_error'
    rows=json.loads((out/'release-selection.json').read_text())['producer_results']
    assert {r['function']:r['stage'] for r in rows}=={'first':'producer_error','private':'compiled'}


# The probe must not wait on a lease its own ancestor holds: declare it, skip
# the second open; otherwise take the SH lock.

def test_probe_declares_an_outer_lease(tmp_path):
    source = (ROOT / 'tools' / 'eval' / 'composition' / 'rodata_probe.py').read_text()
    assert "'--tree-lock-held'" in source
    assert 'nullcontext() if args.tree_lock_held' in source
    # default is False, so a direct caller still takes its own lock
    assert "default=8192)" in source


def test_probe_skips_only_the_declared_lock(tmp_path):
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        'probe', ROOT / 'tools' / 'eval' / 'composition' / 'rodata_probe.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.guest = lambda *a, **k: (_ for _ in ()).throw(RuntimeError('guest incomplete'))
    tree = tmp_path
    (tree / 'inputs').mkdir()
    (tree / 'inputs' / 'aot.bzImage').write_bytes(b'q' * 77)
    import sys, io, contextlib, json
    sys.argv = ['p', '--tree', str(tree), '--run', 't', '--memory', '512', '--tree-lock-held']
    with contextlib.redirect_stdout(io.StringIO()):
        module.main()
    record = json.loads((tree / 'raw' / 'rodata-probe-t' / 'images.json').read_text())
    assert record['aot']['size'] == 77


# A composition case run that panics must report, not crash, and must not read a
# stale archive left by an earlier run in the same directory.

def test_case_run_with_incomplete_boot_reports_unobserved(tmp_path, monkeypatch):
    import importlib.util, sys, io, contextlib, json
    spec = importlib.util.spec_from_file_location(
        'sc', ROOT / 'experiments' / 'usecases' / 'component-composition' / 'scoped_cases.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    tree = tmp_path
    (tree / 'inputs' / 'workloads' / 'e7').mkdir(parents=True)
    (tree / 'inputs' / 'aot.bzImage').write_bytes(b'z' * 100)
    (tree / 'inputs' / 'workloads' / 'e7' / 'lower.img').write_bytes(b'')
    (tree / 'toolchain' / 'llvm-bpf' / 'bin').mkdir(parents=True)
    (tree / 'toolchain' / 'llvm-bpf' / 'bin' / 'image-link').write_bytes(b'')
    (tree / 'cases' / 'ltp').mkdir(parents=True)
    (tree / 'cases' / 'ltp' / 'demo01').write_text('')
    prep = tree / 'prep'; prep.mkdir()
    (prep / 'files.json').write_text(json.dumps({'image.tsv': '/x'}))
    pair = tree / 'pair.json'
    pair.write_text(json.dumps(dict(components=[dict(
        holder='function:foo',
        versions=[dict(release='v1', functions=[], candidate=str(prep)),
                  dict(release='agent', functions=['foo'], candidate=str(prep))])])))
    out = tree / 'raw' / 'components' / 'r'
    # a STALE archive from an earlier run, in the same directory
    out.mkdir(parents=True)
    import tarfile
    with tarfile.open(out / 'guest-output.tar.gz', 'w:gz') as archive:
        data = b'0'
        info = tarfile.TarInfo('./plain.demo01.left.rc'); info.size = 1
        archive.addfile(info, io.BytesIO(data))
    module.guest = lambda *a, **k: (_ for _ in ()).throw(RuntimeError('guest incomplete'))
    monkeypatch.setattr(sys, 'argv', [
        'p', '--tree', str(tree), '--pair', str(pair), '--run', 'r',
        '--cases', str(tree / 'cases'), '--corpus', 'ltp', '--rounds', '1', '--timeout', '5'])
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        code = module.main()
    assert code == 1, 'an incomplete boot must not report success'
    assert 'unobserved 6 of 6' in buffer.getvalue(), buffer.getvalue()
    assert json.loads((out / 'images.json').read_text())['aot']['size'] == 100


# judge.py is a gate: its exit status must distinguish a pass from a failure and
# from a judgement no input could decide.

def _judge(tmp_path, scoped_csv=None, cells=None, cells_name='cells.csv'):
    import subprocess, sys, os
    run = tmp_path / 'run'; run.mkdir()
    if scoped_csv is not None:
        (run / 'scoped.csv').write_text(scoped_csv)
    argv = [sys.executable, str(ROOT / 'experiments' / 'usecases' / 'component-composition' / 'judge.py'),
            '--out', str(tmp_path / 'out'), '--run', str(run)]
    if cells is not None:
        (tmp_path / cells_name).write_text(cells)
        argv += ['--cells', str(tmp_path / cells_name)]
    return subprocess.run(argv, capture_output=True, text=True,
                          env=dict(os.environ, PYTHONPATH=str(ROOT)))


HEAD = ('phase,same_processes,loader_rc,linked_entries,restored_entries,'
        'deferred_completed,deferred_crossed_switch,shared_object_child_joined,'
        'shared_object_descriptor_received,shared_object_read_across_cgroups,'
        'shared_object_receiver_status\n')


def test_judge_exits_zero_when_every_condition_is_decided_and_passes(tmp_path):
    result = _judge(tmp_path, HEAD.rstrip('\n') +
                    ',in_flight_at_publication,in_flight_body_matches_phase,bodies_recorded,in_flight_operation\n' +
                    'p1,True,0,4,4,True,True,True,True,True,0,True,True,1,fixture-read\n',
                    'arm,stage,handle,cycle,short_reads\nselected,s1,h1,1,0\n')
    assert result.returncode == 0, result.stdout


def test_judge_exits_one_on_a_failed_condition(tmp_path):
    result = _judge(tmp_path, HEAD + 'p1,False,0,4,4,True,True,True,True,True,0\n',
                    'arm,stage,handle,cycle,short_reads\nselected,s1,h1,1,0\n')
    assert result.returncode == 1, result.stdout
    assert 'fail' in result.stdout


def test_judge_exits_two_when_nothing_could_decide(tmp_path):
    result = _judge(tmp_path)   # no scoped.csv at all
    assert result.returncode == 2, result.stdout
    assert 'unknown' in result.stdout


def test_judge_reads_a_per_arm_rows_json_without_counting_its_lines_as_cells(tmp_path):
    # measure.py/measure3.py write rows.json per arm, and its `arm` repeats
    # the arm name ('generic') rather than naming a selected arm. Read as CSV
    # the file once produced "0 of 241" — one bogus cell per JSON line.
    import json
    cells = json.dumps([dict(cycle=0, arm='generic', stage=stage, rep=rep,
                             handle=handle, short_reads=0)
                        for stage in ('before', 'selected', 'after')
                        for rep in ('before', '0')
                        for handle in ('tmpfs', 'disk')])
    result = _judge(tmp_path, HEAD + 'p1,True,0,4,4,True,True,True,True,True,0\n',
                    cells, cells_name='rows.json')
    assert '0 of 12 selected-arm cells' in result.stdout, result.stdout


def test_judge_says_unknown_when_no_cell_carries_a_selected_arm(tmp_path):
    # An empty table used to read as "0 of 0 ... pass", a pass on nothing.
    result = _judge(tmp_path, HEAD + 'p1,True,0,4,4,True,True,True,True,True,0\n',
                    'arm,stage,handle,cycle,short_reads\n')
    assert 'cells_read_full_file' in result.stdout
    assert 'unknown' in result.stdout, result.stdout


# The witness's metadata reads must happen inside the same lease as the guest,
# or a rebuild completing while the runner waits leaves a task context from the
# previous Native beside a guest booted from a newly named image. This drives
# main() with the witness enabled and records the lease state at each reader,
# rather than checking where the names appear in the source.

def _witness_tree(tmp_path, layout='current_task\t81952\t0000000000000008\n'):
    tree = tmp_path
    (tree / 'inputs' / 'workloads' / 'e7').mkdir(parents=True)
    (tree / 'inputs' / 'aot.bzImage').write_bytes(b'z' * 100)
    (tree / 'inputs' / 'native.vmlinux').write_bytes(b'')
    (tree / 'inputs' / 'percpu-layout.tsv').write_text(layout)
    (tree / 'inputs' / 'workloads' / 'e7' / 'lower.img').write_bytes(b'')
    (tree / 'toolchain' / 'llvm-bpf' / 'bin').mkdir(parents=True)
    (tree / 'toolchain' / 'llvm-bpf' / 'bin' / 'image-link').write_bytes(b'')
    prep = tree / 'prep'; prep.mkdir()
    (prep / 'files.json').write_text(json.dumps({'image.tsv': '/x'}))
    pair = tree / 'pair.json'
    pair.write_text(json.dumps(dict(components=[dict(
        holder='function:foo',
        versions=[dict(release='v1', functions=[], candidate=str(prep)),
                  dict(release='agent', functions=['foo'], candidate=str(prep))])])))
    return tree, pair


def _run_witness_main(module, tree, pair):
    monkeypatch_argv = ['p', '--tree', str(tree), '--pair', str(pair), '--run', 'r',
                        '--rounds', '1', '--hold', '1', '--witness']
    return monkeypatch_argv


def test_witness_metadata_runs_under_the_same_lease_as_the_guest(tmp_path, monkeypatch):
    import importlib.util, sys, io, contextlib, json, contextlib as ctx
    spec = importlib.util.spec_from_file_location(
        'sc', ROOT / 'tools' / 'eval' / 'composition' / 'scoped.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    tree, pair = _witness_tree(tmp_path)
    state = {'held': False}

    @ctx.contextmanager
    def tracking_lock(path, operation=None):
        state['held'] = True
        try:
            yield None
        finally:
            state['held'] = False
    module.file_lock = tracking_lock

    seen = {}
    def metadata(tree_arg):
        seen['percpu_held'] = state['held']
        return 81952
    module.current_task_offset = metadata

    def members(path, wanted):
        seen['comm_held'] = state['held']
        return {'task_struct.comm': 16}
    import tools.aot.tasks as tasks
    monkeypatch.setattr(tasks, 'struct_members', members)

    def guest(work, out_dir, image, files, script, label, **kw):
        seen['guest_held'] = state['held']
    module.guest = guest
    module.JitObservation = lambda *a, **k: type('O', (), {
        'task_context': None, 'save': lambda self: None, 'sock': None,
        'path': __import__('pathlib').Path('/tmp/gdb.sock'),
        'close': lambda self: None, 'begin': lambda *a: None,
        'end': lambda *a: None, 'row': {}})()
    module.analyze = lambda *a, **k: dict(cgroup_mount_rc=0, left_rc=0, right_rc=0, phases=[])

    monkeypatch.setattr(sys, 'argv', _run_witness_main(module, tree, pair))
    with contextlib.redirect_stdout(io.StringIO()):
        module.main()
    assert seen == dict(percpu_held=True, comm_held=True, guest_held=True), seen
