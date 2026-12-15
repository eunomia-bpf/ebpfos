"""Check preparation and reporting without booting a guest."""
import gzip
import json
import shutil
import sys

import pytest
from elftools.elf.elffile import ELFFile

from tools.eval import pr_latency as bench


def test_prepare_latency_pair(tmp_path):
    files = bench.prepare(tmp_path)
    assert files['libcomponent.so'] == tmp_path/'libcomponent.so'
    assert files['libcomponent.so'].is_file()
    with files['pair.o'].open('rb') as stream:
        pair = ELFFile(stream)
        assert pair['e_machine'] == 'EM_BPF'
        for entry in ('getpgid', 'getsid'):
            assert pair.get_section_by_name('component/__x64_sys_' + entry) is not None


def test_latency_report():
    header = 'round,' + ','.join(bench.METRICS) + '\n'
    rows = [str(i) + (',900' if i < bench.WARMUP else f',{i}') * len(bench.METRICS)
            for i in range(bench.ROUNDS + bench.WARMUP)]
    raw = header + '\n'.join(rows)
    result = bench.summarize(raw)
    assert result['ordinary'] == 6.5
    single = bench.table(result, None)
    assert '| Benchmark / metric | Recorded run |' in single
    assert single.count('| 6.50 |') == len(bench.METRICS)
    baseline = {k: 5 for k in result}
    assert '| 5.00 | 6.50 | +30.00% |' in bench.table(result, baseline)
    with pytest.raises(ValueError, match='rounds'):
        bench.summarize(header + '\n'.join(rows[:-1]))
    with pytest.raises(ValueError, match='positive'):
        bench.summarize(raw.replace(',900', ',nan', 1))
    with pytest.raises(ValueError, match='columns'):
        bench.summarize(raw + ',1')
    with pytest.raises(ValueError, match='columns'):
        bench.summarize(raw.replace('active', 'ordinary'))


def write_samples(data, timings, *, active=None):
    data.mkdir(parents=True)
    samples = ['round,' + ','.join(bench.METRICS)]
    for i, value in enumerate(timings):
        row = dict.fromkeys(bench.METRICS, value)
        if active is not None:
            row['active'] = active[i]
        samples.append(','.join(map(str, [i, *row.values()])))
    for key, text in [('cpuinfo', 'model name : cpu'), ('version', 'same release'),
                      ('times.csv', '\n'.join(samples)), ('launch.rc', '0')]:
        (data/(key+'.gz')).write_bytes(gzip.compress(text.encode()))


def test_image_preflight(tmp_path, monkeypatch, capsys):
    base, out = tmp_path/'base', tmp_path/'new'
    write_samples(base/'latency', [1] * (bench.WARMUP + bench.ROUNDS))
    config = dict(scope='cgroup', cpus=4, memory_mib=2048, rounds=bench.ROUNDS,
                  warmup=bench.WARMUP, calls=bench.CALLS)
    prepared = []
    monkeypatch.setattr(bench, 'prepare', prepared.append)
    monkeypatch.setattr(bench, 'guest', lambda *a, **kw: pytest.fail('unexpected guest boot'))

    def invoke(output, *options):
        monkeypatch.setattr(sys, 'argv', ['pr_latency', '--image', __file__, '--output',
                                         str(output), '--baseline', str(base), *options])
        bench.main()

    (base/'run.json').write_text(json.dumps(dict(config=config)))
    for options in [('--prepare-only',), ()]:
        with pytest.raises(SystemExit):
            invoke(base, *options)
        assert '--output' in capsys.readouterr().err
    (base/'run.json').write_text(json.dumps(dict(config=dict(config, calls=bench.CALLS // 2))))
    other = tmp_path/'other'
    write_samples(other/'latency', [2] * (bench.WARMUP + bench.ROUNDS))
    (other/'run.json').write_text(json.dumps(dict(config=config)))
    for options in [('--prepare-only',), ()]:
        with pytest.raises(ValueError, match='calls'):
            invoke(out, '--baseline', str(other), *options)
    assert not prepared and not out.exists()
    (base/'run.json').write_text(json.dumps(dict(config=config)))
    cpuinfo = other/'latency/cpuinfo.gz'
    cpuinfo.write_bytes(gzip.compress(b'model name : other'))
    for options in [('--prepare-only',), ()]:
        with pytest.raises(ValueError, match='cpu'):
            invoke(out, '--baseline', str(other), *options)
    assert not prepared and not out.exists()
    cpuinfo.write_bytes((base/'latency/cpuinfo.gz').read_bytes())
    invoke(out, '--prepare-only')
    invoke(out, '--baseline', str(other), '--prepare-only')
    assert len(prepared) == 2 and not out.exists()


def test_replay(tmp_path, monkeypatch, capsys):
    def recorded(name, value):
        root = tmp_path/name
        write_samples(root/'latency', (900, value, value + 2))
        config = dict(rounds=2, warmup=1, calls=200000)
        (root/'run.json').write_text(json.dumps(dict(config=config)))
        return root

    base = recorded('old', 4)
    current = recorded('new', 5)
    (base/'summary.json').write_text('{}')
    monkeypatch.setattr(sys, 'argv', ['pr_latency', '--baseline', str(base),
                                     '--replay', str(current)])
    bench.main()
    report = capsys.readouterr().out
    assert report.count('| 5.00 | 6.00 | +20.00% |') == len(bench.METRICS)
    assert 'warmup rounds = 1, measured rounds = 2' in report
    assert 'vCPUs' not in report and 'MiB' not in report
    assert 'Reported revisions' not in report
    assert (base/'summary.json').read_text() == '{}'
    assert not (current/'summary.json').exists()
    assert not (current/'benchmark.md').exists()

    (current/'latency/cpuinfo.gz').write_bytes(gzip.compress(b'model name : other'))
    with pytest.raises(ValueError, match='configuration'):
        bench.main()


def test_repeated_comparisons(tmp_path, monkeypatch, capsys):
    def recorded(name, value):
        root = tmp_path/name
        write_samples(root/'latency', [value])
        (root/'run.json').write_text(json.dumps(dict(config=dict(rounds=1, warmup=0))))
        return root

    def replay(*args):
        monkeypatch.setattr(sys, 'argv', ['pr_latency', *map(str, args)])
        bench.main()
        return capsys.readouterr().out

    base, current = recorded('old', 5), recorded('new', 6)
    base2, current2 = recorded('old2', 10), recorded('new2', 8)
    first = replay('--baseline', base, '--replay', current)
    pairs = ('--baseline', base, '--replay', current, '--baseline', base2, '--replay', current2)
    second = replay('--baseline', base2, '--replay', current2)
    assert replay(*pairs) == f'### Comparison 1\n\n{first}\n### Comparison 2\n\n{second}'
    # +20% and -20% cancel. Dividing the two group medians would give -6.67%.
    summary = replay(*pairs, '--paired-summary')
    assert summary.startswith(replay(*pairs) + '\n### Paired changes (2 pairs)')
    assert summary.count('| +0.00% | -20.00% | +20.00% |') == len(bench.METRICS)
    for invalid in (pairs[:4], pairs[:-2], (*pairs[:4], '--baseline', base, '--replay', current2)):
        with pytest.raises(SystemExit):
            replay(*invalid, '--paired-summary')
        assert not capsys.readouterr().out
    # Equal timings from separate boots are fine. Two links to one sample are not.
    other = recorded('other', 5)
    alternate = (*pairs[:6], '--replay', other)
    assert '### Paired changes (2 pairs)' in replay(*alternate, '--paired-summary')
    sample = other/'latency/times.csv.gz'
    for link in (sample.symlink_to, sample.hardlink_to):
        sample.unlink()
        link(base/'latency/times.csv.gz')
        with pytest.raises(SystemExit):
            replay(*alternate, '--paired-summary')
        captured = capsys.readouterr()
        assert 'distinct timing files' in captured.err and not captured.out
        assert '### Comparison 2' in replay(*alternate)
    # Independently valid comparisons may use different CPUs across pairs.
    for root in (base2, current2):
        (root/'latency/cpuinfo.gz').write_bytes(gzip.compress(b'model name : other'))
    assert '### Comparison 2' in replay(*pairs)
    with pytest.raises(ValueError, match='cpu'):
        replay(*pairs, '--paired-summary')
    assert not capsys.readouterr().out
    for root in (base2, current2):
        (root/'latency/cpuinfo.gz').write_bytes(gzip.compress(b'model name : cpu'))
    metadata = current2/'run.json'
    metadata.write_text(json.dumps(dict(json.loads(metadata.read_text()), revision='other')))
    with pytest.raises(ValueError, match='revision'):
        replay(*pairs, '--paired-summary')
    assert not capsys.readouterr().out
    shared = replay('--baseline', base, '--replay', current, '--replay', current2)
    assert first in shared and '| 5.00 | 8.00 | +60.00% |' in shared
    assert replay('--replay', current, '--replay', current2).count('### Run ') == 2
    with pytest.raises(SystemExit):
        replay(*pairs, '--baseline', base)
    assert 'baseline' in capsys.readouterr().err
    (current/'latency/cpuinfo.gz').write_bytes(gzip.compress(b'model name : other'))
    for args in (pairs, (*pairs[4:], *pairs[:4])):
        with pytest.raises(ValueError, match='configuration'):
            replay(*args)
        assert not capsys.readouterr().out


@pytest.mark.parametrize('duplicate', ['old2', 'new2', 'new'])
def test_paired_summary_copied_export(tmp_path, monkeypatch, capsys, duplicate):
    # Independent boots can have identical samples, even after moving the runs.
    roots = [tmp_path/name for name in ('old', 'new', 'old2', 'new2')]
    args = ['pr_latency']
    for i, root in enumerate(roots):
        write_samples(root/'latency', [5])
        (root/'run.json').write_text(json.dumps(dict(config=dict(rounds=1, warmup=0))))
        receipt = json.dumps(dict(raw=f'/original/boot-{i}')).encode()
        (root/'latency-export.json.gz').write_bytes(gzip.compress(receipt))
        args.extend(('--baseline' if i % 2 == 0 else '--replay', str(root)))
    monkeypatch.setattr(sys, 'argv', [*args, '--paired-summary'])
    bench.main()
    assert '### Paired changes (2 pairs)' in capsys.readouterr().out

    # Copying a run keeps the original export path but changes the file inodes.
    target = tmp_path/duplicate
    source = roots[1] if duplicate == 'new2' else roots[0]
    shutil.copytree(source, target, dirs_exist_ok=True)
    assert not (target/'latency/times.csv.gz').samefile(source/'latency/times.csv.gz')
    with pytest.raises(SystemExit) as error:
        bench.main()
    captured = capsys.readouterr()
    assert error.value.code == 2 and not captured.out
    assert 'distinct guest exports' in captured.err
    monkeypatch.setattr(sys, 'argv', args)
    bench.main()
    assert '### Comparison 2' in capsys.readouterr().out


def test_paired_getpid_context(tmp_path, monkeypatch, capsys):
    args = ['pr_latency', '--paired-summary', '--labels', 'before', 'after']
    # Same slowdown on both paths, then opposite changes in the ratio.
    pairs = [((70, 63), (120, 108)), ((20, 10), (40, 30)), ((10, 12), (20, 18))]
    for i, pair in enumerate(pairs):
        for flag, (ordinary, active) in zip(('--baseline', '--replay'), pair):
            root = tmp_path/f'{i}{flag}'
            write_samples(root/'latency', [999, ordinary], active=[999, active])
            run = dict(config=dict(rounds=1, warmup=1))
            if i == 0 and flag == '--baseline':
                run['host_cpu_affinity'] = [0, 1, 2, 9]
            if i == 1:
                run['host_cpu_affinity'] = [0] if flag == '--baseline' else [8, 9]
            (root/'run.json').write_text(json.dumps(run))
            samples = []
            if i == 0:
                cpus = [9, 2, 0] if flag == '--baseline' else [2, 9]
                samples = [dict(vcpu=0, host_cpu=cpu) for cpu in cpus]
                samples.append(dict(vcpu=1, host_cpu=7))
            if i < 2:
                data = json.dumps(samples).encode()
                (root/'latency-placement.json.gz').write_bytes(gzip.compress(data))
            args.extend((flag, str(root)))

    monkeypatch.setattr(sys, 'argv', args)
    bench.main()
    report = capsys.readouterr().out
    assert '| Active / ordinary getpid ratio | +0.00% | -25.00% | +50.00% |' in report
    assert '| Pair | before CPU | after CPU | before active / ordinary | after active / ordinary |' in report
    assert ('| 1 | 0 (allowed 0-2,9) | 9 | 63.00 / 70.00 = 0.90000 | '
            '108.00 / 120.00 = 0.90000 | +0.00% |') in report
    assert ('| 2 | unavailable (allowed 0) | unavailable (allowed 8-9) | '
            '10.00 / 20.00 = 0.50000 | 30.00 / 40.00 = 0.75000 | +50.00% |') in report
    assert ('| 3 | unavailable | unavailable | 12.00 / 10.00 = 1.20000 | '
            '18.00 / 20.00 = 0.90000 | -25.00% |') in report


def test_host_cpu_samples(tmp_path):
    from tools.kvm_guest import _sample_vcpus

    task = tmp_path/'task'
    samples = []
    for tid, name in enumerate(['CPU 0/KVM', 'CPU 1/KVM', 'worker', 'gone']):
        thread = task/str(tid)
        thread.mkdir(parents=True)
        if name != 'gone':
            (thread/'stat').write_text(f'{tid} ({name}) R ' + '0 ' * 35 + f'{tid+7} 0')
    _sample_vcpus(tmp_path, samples)
    assert sorted((s['vcpu'], s['host_cpu']) for s in samples) == [(0, 7), (1, 8)]


def test_record_build_revisions(tmp_path, monkeypatch, capsys):
    def export(work, out, image, files, launch, label, **kwargs):
        assert kwargs['record_placement']
        write_samples(out/label, [1] * (bench.WARMUP + bench.ROUNDS))
        samples = [] if out == base else [dict(vcpu=0, host_cpu=9), dict(vcpu=1, host_cpu=2),
                                          dict(vcpu=0, host_cpu=3), dict(vcpu=0, host_cpu=9)]
        (out/'latency-placement.json.gz').write_bytes(gzip.compress(json.dumps(samples).encode()))

    def invoke(*args):
        monkeypatch.setattr(sys, 'argv', ['pr_latency', *map(str, args)])
        bench.main()
        return capsys.readouterr().out

    monkeypatch.setattr(bench, 'prepare', lambda work: {})
    monkeypatch.setattr(bench, 'guest', export)
    base, current = tmp_path/'base', tmp_path/'current'
    args = ['--image', __file__, '--kernel-revision', 'kernel-a']
    monkeypatch.setattr('os.sched_getaffinity', lambda pid: {0, 1, 2, 3})
    invoke(*args, '--output', base, '--library-revision', 'lib-a')
    monkeypatch.setattr('os.sched_getaffinity', lambda pid: {9, 3, 2})
    report = invoke(*args, '--output', current, '--library-revision', 'lib-b',
                    '--baseline', base)
    for name in ('run.json', 'summary.json'):
        record = json.loads((current/name).read_text())
        assert record['input_revisions'] == {'kernel': 'kernel-a', 'library': 'lib-b'}
        assert record['host_cpu_affinity'] == [2, 3, 9]
    assert 'main host CPUs allowed at launch — 0-3.' in report
    assert 'this PR host CPUs allowed at launch — 2-3,9.' in report
    assert record['vcpu0_host_cpus'] == [9, 3, 9]
    assert 'main host CPUs observed for vCPU 0 over the boot (0 samples) — unavailable' in report
    assert 'this PR host CPUs observed for vCPU 0 over the boot (3 samples) — 3, 9' in report
    assert 'main uses kernel `kernel-a` and component library `lib-a`' in report
    assert 'this PR uses kernel `kernel-a` and component library `lib-b`' in report
    assert 'cpu, 4 vCPUs, 2048 MiB, cgroup scope' in report
    assert '200000 calls per getpid sample' in report
    assert f"benchmark source `{record['revision']}`" in report
    with monkeypatch.context() as replay_host:
        replay_host.setattr('os.sched_getaffinity', lambda pid: {42})
        assert invoke('--replay', current, '--baseline', base) == report
    single = invoke('--replay', current)
    assert 'Recorded run uses kernel `kernel-a` and component library `lib-b`' in single
    assert 'main' not in single and 'this PR' not in single
    labels = ['--labels', 'parent', 'updated build']
    replay = ['--replay', current, '--baseline', base]
    named = invoke(*replay, *labels)
    assert invoke(*args, '--output', tmp_path/'named', '--library-revision', 'lib-b',
                  '--baseline', base, *labels) == named
    assert '| Benchmark / metric | parent | updated build | change |' in named
    assert 'parent uses kernel `kernel-a` and component library `lib-a`' in named
    assert 'updated build uses kernel `kernel-a` and component library `lib-b`' in named
    assert named.splitlines()[1:8] == report.splitlines()[1:8]
    baselines = ['--baseline', base, '--baseline', current]
    extra = tmp_path/'extra'
    both = invoke(*args, '--output', extra, *baselines, *labels)
    assert both == invoke('--replay', extra, *baselines, *labels)
    assert both == (extra/'benchmark.md').read_text()
    assert both.count('| Benchmark / metric | parent | updated build |') == 2
    assert (current/'benchmark.md').read_text() == report
    for invalid in [('--replay', current, *labels), (*replay, '--labels', 'a|b', 'c')]:
        with pytest.raises(SystemExit):
            invoke(*invalid)
    partial = invoke('--image', __file__, '--library-revision', 'lib-c',
                     '--output', tmp_path/'partial')
    assert 'Recorded run uses kernel `unrecorded` and component library `lib-c`' in partial
    assert invoke('--replay', tmp_path/'partial') == partial
    with pytest.raises(SystemExit) as error:
        invoke('--replay', current, '--kernel-revision', 'other')
    assert error.value.code == 2
