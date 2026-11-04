"""Plot every available priced application copy; perform no new measurement."""
from pathlib import Path
import csv

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def read(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


def main():
    prices = []
    for name, relative, horizon, unit in [
        ('CPython credential client', 'accounting-python-agent-20261019/application-summary.csv', 1024, 'jobs'),
        ('SQLite CLI pair (8 scans)', 'sqlite-process-agent-20261019/main-intake.csv', 10000, 'pairs'),
        ('Packaged GNU id CLI', 'group-search-agent-20261019/id-transfer/application-summary.csv', 1024, 'jobs'),
        ('Packaged Git CLI', 'git-mmap-agent-20261019/application-summary.csv', 256, 'jobs'),
        ('SQLite CLI pair (32 scans)', 'sqlite-scan-heavy-agent-20261019/main-intake.csv', 10000, 'pairs'),
    ]:
        source = HERE.parent / relative
        for row in read(source):
            copy = row.get('boot', row.get('run'))
            if not copy.startswith('priced'):
                continue
            prices.append(dict(
                application=name, copy=copy,
                native_gain_percent=float(row['native_gain_percent']),
                qualifying_wins=int(row.get('wins', row.get('conservative_five_percent_wins'))),
                samples=int(row['samples']), keep=int(row['keep']),
                future_horizon=horizon, horizon_unit=unit,
                charged_seconds=float(row['charged_seconds']),
                projected_credit_seconds=float(row['projected_credit_seconds']),
                source=str(source.relative_to(ROOT)),
            ))
    assert len(prices) == 14
    assert [r['copy'] for r in prices if r['application']=='SQLite CLI pair (32 scans)']==['priced-2','priced-3']
    data = HERE / 'application-price-figure.csv'
    with data.open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(prices[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(prices)

    # Read back all rendered values against the retained study tables; the
    # interrupted scan-heavy copy has no price andmust not become a bar.
    checks=[];rendered_rows=read(data)
    assert len(rendered_rows)==len(prices)
    for rendered,expected in zip(rendered_rows,prices):
        for field,value in expected.items():
            if isinstance(value,(int,float)):assert float(rendered[field])==value,(field,rendered,expected)
            else:assert rendered[field]==value,(field,rendered,expected)
        checks.append(dict(application=expected['application'],copy=expected['copy'],source=expected['source'],fields_checked='native_gain_percent;charged_seconds;projected_credit_seconds;samples;keep;qualifying_wins;declared_future_horizon;horizon_unit',all_fields_equal=1,compiler_calls=0,KVM_calls=0))
    with(HERE/'application-price-readback.csv').open('w')as stream:
        writer=csv.DictWriter(stream,fieldnames=list(checks[0]),lineterminator='\n');writer.writeheader();writer.writerows(checks)

    plt.rcParams.update({
        'font.size': 10, 'svg.hashsalt': 'wk-application-prices-20261019',
        'axes.spines.top': False, 'axes.spines.right': False,
    })
    fig, axes = plt.subplots(1, 3, figsize=(15, 11), sharey=True,
                             gridspec_kw={'width_ratios': [1, 1, 1.5]})
    y=[];dividers=[];group=-1;previous=None
    for i,r in enumerate(prices):
        if r['application']!=previous:
            if previous is not None:dividers.append(i+group)
            group+=1;previous=r['application']
        y.append(i+group)
    labels = [f'{r["application"]}\n{r["copy"]}' for r in prices]
    blue, gray = '#277DA8', '#6E7077'
    bars = axes[0].barh(y, [r['native_gain_percent'] for r in prices],
                        color=[blue if r['native_gain_percent'] >= 0 else '#B85145' for r in prices], height=.57)
    axes[0].bar_label(bars, fmt='%.1f%%', padding=4)
    axes[0].axvline(0,color=gray,lw=.8)
    axes[0].set(title='Within-study matched application benefit', xlabel='Gain against native baseline (%)', xlim=(-83, 33))
    axes[0].set_yticks(y, labels)
    bars = axes[1].barh(y, [r['qualifying_wins'] for r in prices], color=blue, height=.57)
    axes[1].bar_label(bars, labels=[f'{r["qualifying_wins"]}/32' for r in prices], padding=4)
    axes[1].axvline(24, color=gray, ls='--', lw=1, label='Required: 24 wins')
    axes[1].set(title='Consistency gate: 24/32 required', xlabel='Pairs exceeding 5% decision gain', xlim=(0, 37))
    for delta, field, color, label in [
        (-.17, 'charged_seconds', gray, 'Charged decision cost'),
        (.17, 'projected_credit_seconds', blue, 'Credit at fixed future horizon'),
    ]:
        bars = axes[2].barh([v + delta for v in y], [r[field] for r in prices],
                            height=.3, color=color, label=label)
        axes[2].bar_label(bars, fmt='%.1fs', padding=4, fontsize=9)
    assert not any(r['keep']for r in prices)
    axes[2].set(title='All 14 priced decisions: rollback', xlabel='Seconds (each study’s declared horizon)', xlim=(0, 1.19*max(r['charged_seconds']for r in prices)))
    axes[2].legend(loc='upper right', frameon=False, fontsize=8)
    for axis in axes:
        for divider in dividers:axis.axhline(divider, color='#DDDDDD', lw=.7)
        axis.tick_params(axis='y', length=0)
    axes[0].invert_yaxis()
    fig.suptitle('Application speedups and priced deployment decisions', fontsize=14, y=.98)
    fig.text(.5, .08, 'Fixed horizons per copy: CPython/GNU id 1,024 jobs; SQLite 10,000 pairs; Git 256 jobs. CPython uses a provided client.',
             ha='center', fontsize=9)
    fig.text(.5, .048, 'SQLite native-policy baselines are within the replacement-enabled guest; separate native-only boot baselines remain descriptive.',
             ha='center', fontsize=8)
    fig.text(.5, .025, 'Decision wins use the retained conservative reference. Interrupted scan-heavy copy 1 is unpriced. No binding-only cost, switching pause or measured net profit.',
             ha='center', fontsize=8)
    fig.subplots_adjust(left=.20, right=.98, bottom=.23, top=.84, wspace=.3)
    path = HERE / 'application-prices.svg'
    fig.savefig(path, metadata={'Date': None})
    path.write_text('\n'.join(line.rstrip() for line in path.read_text().splitlines()) + '\n')
    preview = ROOT / '.build/wk-whole-kernel/application-prices-preview.png'
    preview.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(preview, dpi=120)
    plt.close(fig)


if __name__ == '__main__':
    main()
