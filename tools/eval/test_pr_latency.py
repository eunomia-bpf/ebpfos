"""Check reporting independently of guest execution."""
import gzip
from hashlib import sha256
import json
import sys

import pytest

from tools.eval import pr_latency as bench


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
    report = capsys.readouterr().out
    assert report.count('| 5.00 | 6.00 | +20.00% |') == len(bench.METRICS)
    assert 'SHA-256' not in report
    assert (base/'summary.json').read_text() == '{}'
    assert not (current/'summary.json').exists()
    assert not (current/'benchmark.md').exists()

    (current/'latency/cpuinfo.gz').write_bytes(gzip.compress(b'model name : other'))
    with pytest.raises(ValueError, match='configuration'):
        bench.main()


@pytest.fixture
def invoke_benchmark(tmp_path, monkeypatch, capsys):
    def export(work, out, image, files, launch, label, **kwargs):
        write_samples(out/label, [1] * (bench.WARMUP + bench.ROUNDS))

    def invoke(*args):
        monkeypatch.setattr(sys, 'argv', ['pr_latency', *map(str, args)])
        bench.main()
        return capsys.readouterr().out

    library = tmp_path/'libcomponent.so'
    library.write_bytes(b'library')
    monkeypatch.setattr(bench, 'prepare', lambda work: {'libcomponent.so': library})
    monkeypatch.setattr(bench, 'guest', export)
    return invoke


def test_reused_input_paths(tmp_path, invoke_benchmark):
    image, library = tmp_path/'image', tmp_path/'libcomponent.so'
    base, current = tmp_path/'base', tmp_path/'current'
    image.write_bytes(b'kernel')
    invoke_benchmark('--image', image, '--output', base)
    library.write_bytes(b'updated library')
    report = invoke_benchmark('--image', image, '--output', current, '--baseline', base)
    kernel = sha256(b'kernel').hexdigest()
    for directory, payload in [(base, b'library'), (current, b'updated library')]:
        digest = sha256(payload).hexdigest()
        for name in ('run.json', 'summary.json'):
            record = json.loads((directory/name).read_text())
            assert record['input_sha256'] == {'kernel': kernel, 'library': digest}
        assert digest[:12] in report
    assert report.count(kernel[:12]) == 2
    image.write_bytes(b'new kernel')
    library.write_bytes(b'new library')
    assert invoke_benchmark('--replay', current, '--baseline', base) == report

    # A legacy run has no digests. A cached summary must not supply them.
    legacy = json.loads((base/'run.json').read_text())
    del legacy['input_sha256']
    (base/'run.json').write_text(json.dumps(legacy))
    mixed = invoke_benchmark('--replay', current, '--baseline', base, '--labels', 'old', 'new')
    assert 'old uses kernel image `unrecorded` and component library `unrecorded`' in mixed
    assert f'new uses kernel image `{kernel[:12]}`' in mixed


def test_record_build_revisions(tmp_path, invoke_benchmark):
    invoke = invoke_benchmark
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
