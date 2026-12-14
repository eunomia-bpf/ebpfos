"""Check preparation and reporting without booting a guest."""
import gzip
import json
import sys

import pytest
from elftools.elf.elffile import ELFFile

from tools.eval import pr_latency as bench


def test_prepare_latency_pair(tmp_path):
    files = bench.prepare(tmp_path)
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
    assert '| 6.50 | — | — |' in bench.table(result, None)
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


def write_samples(data, timings):
    data.mkdir(parents=True)
    samples = ['round,' + ','.join(bench.METRICS)]
    samples.extend(str(i) + f',{value}' * len(bench.METRICS)
                   for i, value in enumerate(timings))
    for key, text in [('cpuinfo', 'model name : cpu'), ('version', 'same release'),
                      ('times.csv', '\n'.join(samples)), ('launch.rc', '0')]:
        (data/(key+'.gz')).write_bytes(gzip.compress(text.encode()))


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
    assert capsys.readouterr().out.count('| 5.00 | 6.00 | +20.00% |') == len(bench.METRICS)
    assert (base/'summary.json').read_text() == '{}'
    assert not (current/'summary.json').exists()
    assert not (current/'benchmark.md').exists()

    (current/'latency/cpuinfo.gz').write_bytes(gzip.compress(b'model name : other'))
    with pytest.raises(ValueError, match='configuration'):
        bench.main()


def test_record_build_revisions(tmp_path, monkeypatch, capsys):
    def export(work, out, image, files, launch, label, **kwargs):
        write_samples(out/label, [1] * (bench.WARMUP + bench.ROUNDS))

    def invoke(*args):
        monkeypatch.setattr(sys, 'argv', ['pr_latency', *map(str, args)])
        bench.main()
        return capsys.readouterr().out

    monkeypatch.setattr(bench, 'prepare', lambda work: {})
    monkeypatch.setattr(bench, 'guest', export)
    base, current = tmp_path/'base', tmp_path/'current'
    args = ['--image', __file__, '--kernel-revision', 'kernel-a']
    invoke(*args, '--output', base, '--library-revision', 'lib-a')
    report = invoke(*args, '--output', current, '--library-revision', 'lib-b',
                    '--baseline', base)
    for name in ('run.json', 'summary.json'):
        record = json.loads((current/name).read_text())
        assert record['input_revisions'] == {'kernel': 'kernel-a', 'library': 'lib-b'}
    assert 'main uses kernel `kernel-a` and component library `lib-a`' in report
    assert 'this PR uses kernel `kernel-a` and component library `lib-b`' in report
    assert invoke('--replay', current, '--baseline', base) == report
    labels = ['--labels', 'parent', 'updated build']
    replay = ['--replay', current, '--baseline', base]
    named = invoke(*replay, *labels)
    assert invoke(*args, '--output', tmp_path/'named', '--library-revision', 'lib-b',
                  '--baseline', base, *labels) == named
    assert '| Benchmark / metric | parent | updated build | change |' in named
    assert 'parent uses kernel `kernel-a` and component library `lib-a`' in named
    assert 'updated build uses kernel `kernel-a` and component library `lib-b`' in named
    assert named.splitlines()[1:8] == report.splitlines()[1:8]
    assert (current/'benchmark.md').read_text() == report
    for invalid in [('--replay', current, *labels), (*replay, '--labels', 'a|b', 'c')]:
        with pytest.raises(SystemExit):
            invoke(*invalid)
    partial = invoke('--image', __file__, '--library-revision', 'lib-c',
                     '--output', tmp_path/'partial')
    assert 'main uses kernel `unrecorded` and component library `lib-c`' in partial
    with pytest.raises(SystemExit) as error:
        invoke('--replay', current, '--kernel-revision', 'other')
    assert error.value.code == 2
