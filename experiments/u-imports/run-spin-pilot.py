#!/usr/bin/env python3
"""Orchestrate a scoped plain-spin pilot; all code production is C++/Clang.

Requires a frozen, working unified C++ recipe and one reusable native cache.
Synthetic guard diagnostics are deliberately separate from real root counts.
"""
import argparse
import csv
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'runtime'))
from unified_cohort import compiler_environment, prepare_abi, table

PILOTS = ('ptrace_may_access', 'd_instantiate')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', type=Path, required=True)
    p.add_argument('--work', type=Path, required=True)
    p.add_argument('--native-cache', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    units, bootstrap = work / 'unified', out / 'bootstrap'
    units.mkdir(exist_ok=True)
    bootstrap.mkdir(exist_ok=True)

    def run(argv, log, env=None):
        print('START ' + log, flush=True)
        with (out / log).open('w') as stream:
            subprocess.run(list(map(str, argv)), stdout=stream,
                           stderr=subprocess.STDOUT, env=env, check=True)

    def phase(cfg_path, mode, destination=out):
        run([sys.executable, ROOT / 'runtime/unified_cohort.py', '--config', cfg_path,
             '--work', units, '--out', destination, '--phase', mode], mode + '-driver.log')

    cfg = json.loads(args.config.read_text())
    rows = [r for r in table(cfg['cohort']) if r['function'] in PILOTS]
    if {r['function'] for r in rows} != set(PILOTS):
        raise ValueError('both pilots must be in the matching canonical cohort')
    cohort = work / 'cohort.tsv'
    with cohort.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys(), delimiter='\t')
        writer.writeheader()
        writer.writerows(rows)
    cfg = {**cfg, 'cohort': str(cohort), 'filter_native_authority': False}
    for key in ('native_abi', 'native_identities', 'provider_coverage'):
        cfg.pop(key, None)
    # The load scratch directory belongs to this pilot, not the frozen SDK.
    cfg['load_command'] = list(cfg['load_command'])
    cfg['load_command'][cfg['load_command'].index('--work') + 1] = str(work / 'admission')
    cfg = prepare_abi(cfg, units, bootstrap)
    source_config = work / 'source-config.json'
    source_config.write_text(json.dumps(cfg, indent=2) + '\n')
    phase(source_config, 'extract', bootstrap)
    compiler = work / 'compiler'
    run(['sh', ROOT / 'tools/componentizer/imports/build-spin-regions.sh', compiler],
        'spin-build.log')
    projections = work / 'spin-plans'
    env = {**compiler_environment(cfg), 'U_SPIN_BTF': cfg['btf'],
           'U_SPIN_OUTPUT': str(projections), 'U_SPIN_PLAN_ONLY': '1'}
    for row in table(units / 'units/functions.tsv'):
        if row['function'] not in PILOTS:
            continue
        planned = work / (row['id'] + '-plan.bc')
        run(['opt', '-load-pass-plugin=' + str(compiler / 'spin_regions.so'),
             '-passes=u-spin-regions,verify', row['unit'], '-o', planned],
            row['id'] + '-plan.log', env)
        planned.unlink()
    defs, ids = work / 'spin-defs.inc', work / 'spin-ids.inc'
    run([compiler / 'spin-guards', cfg['btf'], projections, defs, ids], 'spin-emit.log')
    run([sys.executable, ROOT / 'runtime/build_native_cohort.py', '--config', source_config,
         '--work', args.native_cache.resolve(), '--out', out / 'native',
         '--registry-plugin', Path(cfg['entry_plugin']).parent / 'route_registry.so',
         '--imports-include', units / 'native-imports.inc',
         '--context-defs', defs, '--context-ids', ids], 'native-driver.log')
    live_config = work / 'runtime-config.json'
    run([sys.executable, ROOT / 'runtime/prepare_native_runtime.py', '--config', source_config,
         '--native-build', args.native_cache.resolve() / 'kernel-build',
         '--btf-tool', cfg['btf_tool'], '--metadata', work / 'runtime-inputs',
         '--output', live_config], 'prepare-driver.log')
    live = json.loads(live_config.read_text())
    live['pre_entry_steps'] = [dict(stage='lower', plugins=[str(compiler / 'spin_regions.so')],
        passes='u-spin-regions,verify', env={'U_SPIN_BTF': live['runtime_btf'],
        'U_SPIN_OUTPUT': str(projections)}), *live.get('pre_entry_steps', [])]
    live_config.write_text(json.dumps(live, indent=2) + '\n')
    phase(live_config, 'extract')
    phase(live_config, 'build')
    # Revalidate the generated member projections against the actual image.
    check_defs, check_ids = work / 'live-defs.inc', work / 'live-ids.inc'
    run([compiler / 'spin-guards', live['runtime_btf'], projections, check_defs, check_ids],
        'live-spin-emit.log')
    if defs.read_bytes() != check_defs.read_bytes() or ids.read_bytes() != check_ids.read_bytes():
        raise ValueError('native image and source disagree on spin projections')
    phase(out / 'compiler-config.json', 'admit')
    image = live['load_command'][live['load_command'].index('--image') + 1]
    libbpf = live['load_command'][live['load_command'].index('--libbpf') + 1]
    run([sys.executable, ROOT / 'runtime/run_unified_load.py', '--image', image,
         '--libbpf', libbpf, '--component', '--work', work / 'composition',
         '--build', out / 'build.tsv', '--out', out / 'composed',
         '--admitted', out / 'stock-loads.tsv', '--entry-reports', out], 'compose-driver.log')
    result = json.loads((out / 'composed/load-summary.json').read_text())
    result['accepted'] = sum(r['accepted'] == '1' for r in table(out / 'stock-loads.tsv'))
    (out / 'pilot-summary.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
