"""Record what each prepared package of a tree was made from, once.

Packages prepared before census kept input records (tree of 2026-11-07,
prepared at 11:22-12:02 from the units it still holds) would otherwise all
package again. usage: record_census_inputs.py TREE [JOBS]
"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from tools.aot.census import Inputs
from tools.aot.elf import ELF
from tools.aot.link import read_tiers

tree = Path(sys.argv[1]).resolve()
jobs = int(sys.argv[2]) if len(sys.argv) > 2 else os.cpu_count()
prepared, compiler = tree/'inputs/prepared', tree/'compiler'
functions = {}
image = ELF(tree/'inputs/native.o')
for _, name, section, _, _ in image.functions():
    functions.setdefault(name, []).append(image.sections[section].name)
inputs = Inputs(tree/'units', prepared/'native-symbols.txt', prepared/'source-providers.json',
                (compiler/'census-unit', compiler/'bpf-codegen'))
rows = [row for row in read_tiers(prepared/'preparation.csv') if row['status'] == 'prepared']


def record(row):
    name, folder = row['function'], prepared/row['id']
    entry = (functions[name][0] if len(set(functions[name])) == 1 else '') if name in functions else None
    inputs.record(folder, row['id'], entry, folder/'source.bc', folder/'load.bc')


with ThreadPoolExecutor(max_workers=jobs) as pool:
    list(pool.map(record, rows))
print(json.dumps(dict(recorded=len(rows))))
