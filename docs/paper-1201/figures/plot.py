#!/usr/bin/env python3
"""Render each neighbouring result CSV to a PDF using only its recorded rows.

Run: python3 docs/paper-1201/figures/plot.py
Requires matplotlib. CSV value/units/directions and provenance remain authoritative;
blank values are unavailable, never zero. lower/upper are observed ranges, not CIs.
"""
from concurrent.futures import ProcessPoolExecutor
from collections import defaultdict
from pathlib import Path
import csv
import math
import os
import textwrap

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def render(path):
    with path.open(newline='') as stream:
        rows = list(csv.DictReader(stream))
    panels = defaultdict(list)
    for row in rows:
        panels[row['panel']].append(row)
    columns = min(2, len(panels))
    grid_rows = math.ceil(len(panels) / columns)
    max_rows = max(map(len, panels.values()))
    panel_height = max(2.8, .39 * max_rows + 1.1)
    width = 7.0 * columns
    jobs = ', '.join(dict.fromkeys(row['job'] for row in rows))
    note = rows[0]['conditions']
    footer = '\n'.join(textwrap.wrap(note, 94 * columns))
    footer += '\n' + '\n'.join(textwrap.wrap('Source: ' + path.name + ' | Jobs: ' + jobs, 94 * columns))
    footer += '\nPer-row qualifiers, source fields and full precision are in the CSV. Ranges are descriptive, not confidence intervals.'
    footer_height = .19 * len(footer.splitlines()) + .35
    height = panel_height * grid_rows + footer_height + .6
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9,
                         'pdf.fonttype': 42, 'axes.spines.top': False,
                         'axes.spines.right': False})
    fig, axes = plt.subplots(grid_rows, columns, figsize=(width, height), squeeze=False)
    for ax, (panel, values) in zip(axes.flat, panels.items()):
        if all(not row['value'] for row in values):
            ax.set_axis_off()
            ax.set_title(panel, loc='left', fontsize=10, weight='bold')
            ax.text(.05, .55, '\n'.join(row['label'] + ': N/A' for row in values),
                    transform=ax.transAxes, color='#6b7280', fontsize=10)
            continue
        units = {row['unit'] for row in values}
        if len(units) != 1:
            raise ValueError(f'{path.name}: mixed units in {panel}: {units}')
        extents = [0.0]
        for y, row in enumerate(values):
            value = float(row['value']) if row['value'] else None
            if value is None:
                ax.text(0, y, 'N/A', color='#6b7280', va='center')
                continue
            if not math.isfinite(value):
                raise ValueError(f'{path.name}: nonfinite value for {row["label"]}')
            color = '#177b86' if 'candidate' in row['label'] or 'scoped' in row['label'] else '#436b9b'
            ax.barh(y, value, height=.60, color=color, alpha=.9)
            if value == 0:
                ax.plot(0, y, '|', color='#263238', markersize=9)
            low = float(row['lower']) if row['lower'] else value
            high = float(row['upper']) if row['upper'] else value
            if not low <= value <= high:
                raise ValueError(f'{path.name}: invalid range for {row["label"]}')
            if low != high:
                ax.errorbar(value, y, xerr=[[value-low], [high-value]], color='#253340', capsize=3, linewidth=1)
            extents.extend([value, low, high])
            label = f'{value:,.0f}' if value.is_integer() else f'{value:,.5g}'
            ax.annotate(label, (high if value >= 0 else low, y), xytext=(5 if value >= 0 else -5, 0),
                        textcoords='offset points', va='center', ha='left' if value >= 0 else 'right', fontsize=8)
        labels = ['\n'.join(textwrap.wrap(row['label'], 30)) for row in values]
        ax.set_yticks(range(len(values)), labels, fontsize=8)
        ax.set_ylim(len(values)-.4, -.7)
        low, high = min(extents), max(extents)
        span = high-low or 1.0
        ax.set_xlim(low-(.22*span if low < 0 else .025*span), high+.27*span)
        ax.axvline(0, color='#374151', linewidth=.6)
        if units == {'ratio'} or any('ratio' in u for u in units):
            ax.axvline(1, color='#79838c', linestyle='--', linewidth=.8)
        ax.set_title(textwrap.fill(panel, 48), loc='left', fontsize=10, weight='bold', pad=10)
        ax.set_xlabel(next(iter(units)), fontsize=9)
        ax.grid(axis='x', alpha=.17)
        ax.set_axisbelow(True)
        ax.ticklabel_format(axis='x', style='plain', useOffset=False)
    for ax in list(axes.flat)[len(panels):]:
        ax.set_visible(False)
    fig.suptitle(path.stem.replace('_', ' ').title(), fontsize=14, weight='bold', y=1-.18/height)
    fig.text(.025, .12/height, footer, va='bottom', fontsize=8, color='#39434b', linespacing=1.45)
    fig.tight_layout(rect=(0, footer_height/height, 1, 1-.55/height), pad=1.5, w_pad=3, h_pad=2)
    destination = path.with_suffix('.pdf')
    fig.savefig(destination, metadata={'Title': path.stem.replace('_', ' '), 'CreationDate': None, 'ModDate': None})
    plt.close(fig)
    return path.name, len(rows), len(panels), destination.stat().st_size


if __name__ == '__main__':
    files = sorted(Path(__file__).resolve().parent.glob('*.csv'))
    if not files:
        raise SystemExit('No result CSV files beside plot.py')
    with ProcessPoolExecutor(max_workers=min(len(files), os.cpu_count() or 1)) as executor:
        for name, count, panels, size in executor.map(render, files):
            print(f'{name}: {count} rows, {panels} panels -> PDF {size} bytes')