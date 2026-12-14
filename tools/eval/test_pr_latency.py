"""Check reporting independently of guest execution."""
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
