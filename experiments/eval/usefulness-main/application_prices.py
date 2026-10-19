"""Plot twelve application prices; perform no new measurement."""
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
        ('Packaged SQLite CLI pair', 'sqlite-process-agent-20261019/main-intake.csv', 10000, 'pairs'),
        ('Packaged GNU id CLI', 'group-search-agent-20261019/id-transfer/application-summary.csv', 1024, 'jobs'),
        ('Packaged Git CLI', 'git-mmap-agent-20261019/application-summary.csv', 256, 'jobs'),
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
    assert len(prices) == 12
    data = HERE / 'application-price-figure.csv'
    with data.open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(prices[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(prices)

    plt.rcParams.update({
        'font.size': 10, 'svg.hashsalt': 'wk-application-prices-20261019',
        'axes.spines.top': False, 'axes.spines.right': False,
    })
    fig, axes = plt.subplots(1, 3, figsize=(15, 9), sharey=True,
                             gridspec_kw={'width_ratios': [1, 1, 1.5]})
    y = [i + i // 3 for i in range(len(prices))]
    labels = [f'{r["application"]}\ncopy {i % 3 + 1}' for i, r in enumerate(prices)]
    blue, gray = '#277DA8', '#6E7077'
    bars = axes[0].barh(y, [r['native_gain_percent'] for r in prices],
                        color=[blue if r['native_gain_percent'] >= 0 else '#B85145' for r in prices], height=.57)
    axes[0].bar_label(bars, fmt='%.1f%%', padding=4)
    axes[0].axvline(0,color=gray,lw=.8)
    axes[0].set(title='Matched application benefit', xlabel='Speedup over native Linux (%)', xlim=(-83, 33))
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
    axes[2].set(title='All twelve decisions: rollback', xlabel='Seconds (each study’s declared horizon)', xlim=(0, 740))
    axes[2].legend(loc='upper right', frameon=False, fontsize=8)
    for axis in axes:
        for divider in [3, 7, 11]:axis.axhline(divider, color='#DDDDDD', lw=.7)
        axis.tick_params(axis='y', length=0)
    axes[0].invert_yaxis()
    fig.suptitle('Application speedups and priced deployment decisions', fontsize=14, y=.98)
    fig.text(.5, .08, 'Fixed horizons per copy: CPython/GNU id 1,024 jobs; SQLite 10,000 pairs; Git 256 jobs. CPython uses a provided client.',
             ha='center', fontsize=9)
    fig.text(.5, .035, 'Complete matched application windows; within-study clocks. Decision wins use the retained conservative reference. No binding-only cost or switching pause.',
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
