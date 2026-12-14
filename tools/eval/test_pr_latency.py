"""Check reporting independently of guest execution."""
import gzip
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


def test_replay(tmp_path, monkeypatch, capsys):
    def recorded(name, value):
        root = tmp_path/name
        data = root/'latency'
        data.mkdir(parents=True)
        config = dict(rounds=2, warmup=1, calls=200000)
        (root/'run.json').write_text(json.dumps(dict(config=config)))
        samples = ['round,' + ','.join(bench.METRICS)]
        for i, timing in enumerate((900, value, value + 2)):
            samples.append(str(i) + f',{timing}' * len(bench.METRICS))
        for key, text in [('cpuinfo', 'model name : cpu'), ('version', name),
                          ('times.csv', '\n'.join(samples)), ('launch.rc', '0')]:
            (data/(key+'.gz')).write_bytes(gzip.compress(text.encode()))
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
