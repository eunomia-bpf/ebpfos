#!/usr/bin/env python3
"""Orchestrate one frozen C++ recipe through native bindings and composed KVM."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

from unified_cohort import prepare_abi, require_guest

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--btf-tool', type=Path, required=True)
    parser.add_argument('--report-only', action='store_true',
                        help='replay completed guest evidence without rebuilding or booting')
    args = parser.parse_args()
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    units = work / 'unified'
    units.mkdir(exist_ok=True)
    config = out / 'compiler-config.json' if args.report_only else args.config
    cfg = json.loads(config.read_text())
    require_guest(cfg, 'load_command')
    source_config = work / 'source-config.json'
    if not args.report_only:
        cfg = prepare_abi(cfg, units, out)
        source_config.write_text(json.dumps(cfg, indent=2) + '\n')
    compiler = Path(cfg['entry_plugin']).parent

    def run(script, arguments, log):
        command = ['nice', '-n', '10', sys.executable, str(ROOT / script),
                   *map(str, arguments)]
        with (out / log).open('w') as stream:
            subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT, check=True)

    if not args.report_only:
        include = None
        if cfg.get('cut_authority') and cfg.get('program_type') in ('SYSCALL', 'TRACING'):
            bootstrap = work / 'authority-bootstrap'
            bootstrap_out = out / 'authority-bootstrap'
            run('runtime/unified_cohort.py',
                ['--config', source_config, '--work', bootstrap,
                 '--out', bootstrap_out, '--phase', 'extract'], 'authority-bootstrap.log')
            include = work / 'authority-bootstrap.inc'
            shutil.copyfile(bootstrap / 'native-imports.inc', include)
            shutil.copyfile(bootstrap / 'native-authority.tsv',
                            bootstrap_out / 'native-authority.tsv')
            shutil.rmtree(bootstrap)

        def build_native():
            run('runtime/build_native_cohort.py',
                ['--config', source_config, '--work', work / 'native', '--out', out / 'native',
                 '--registry-plugin', compiler / 'route_registry.so',
                 *(['--imports-include', include] if include else [])], 'native-driver.log')

        build_native()
        native = work / 'native/kernel-build'
        runtime_config = work / 'runtime-config.json'
        for attempt in range(3 if include else 1):
            run('runtime/prepare_native_runtime.py',
                ['--config', source_config, '--native-build', native, '--btf-tool', args.btf_tool,
                 '--metadata', work / 'runtime-inputs', '--output', runtime_config],
                'runtime-inputs-driver.log')
            run('runtime/unified_cohort.py',
                ['--config', runtime_config, '--work', units, '--out', out,
                 '--phase', 'extract'], 'extract-driver.log')
            if not include or include.read_bytes() == (units / 'native-imports.inc').read_bytes():
                break
            if attempt == 2:
                raise RuntimeError('native import authority did not converge with runtime BTF')
            include = work / ('authority-round-' + str(attempt + 1) + '.inc')
            shutil.copyfile(units / 'native-imports.inc', include)
            build_native()
        for phase in ('build', 'admit'):
            run('runtime/unified_cohort.py',
                ['--config', runtime_config, '--work', units, '--out', out, '--phase', phase],
                phase + '-driver.log')
    # Admission and composition consume the same objects and actual image.
    effective = json.loads((out / 'compiler-config.json').read_text())
    load = effective['load_command']
    image = load[load.index('--image') + 1]
    libbpf = load[load.index('--libbpf') + 1]
    composed = out / 'composed'
    if not args.report_only:
        run('runtime/run_unified_load.py',
            ['--image', image, '--libbpf', libbpf, '--component',
             '--work', work / 'composition', '--build', out / 'build.tsv',
             '--out', composed, '--admitted', out / 'stock-loads.tsv',
             '--entry-reports', out], 'composition-driver.log')
    revision = (compiler / 'revision.txt').read_text().strip()
    run('experiments/m2-busybox-set/record-unified-round.py',
        ['--build', out / 'build.tsv', '--stock-loads', out / 'stock-loads.tsv',
         '--stock-log', out / 'guest.log',
         '--guest-log', composed / 'guest.log',
         '--canonical-manifest', cfg['canonical_manifest'], '--revision', revision,
         '--out', out / 'report', '--cut-functions', units / 'units/functions.tsv',
         '--cut-bindings', units / 'units/bindings.tsv'], 'report-driver.log')
    summary = json.loads((composed / 'load-summary.json').read_text())
    summary['stock_load_attempted'] = json.loads((out / 'load-summary.json').read_text())['load_attempted']
    report = json.loads((out / 'report/summary.json').read_text())
    summary.update(trace_calls=report['trace_calls'], native_imports=report['native_imports'])
    (out / 'round-summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary), flush=True)


if __name__ == '__main__':
    main()
