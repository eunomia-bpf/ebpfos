#!/usr/bin/env python3
"""Orchestrate one frozen C++ recipe through native bindings and composed KVM."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time

from unified_cohort import prepare_abi, require_guest, table
from completed_logs import compress_completed_logs
from completed_build import archive_completed_build, restore_completed_cut

ROOT = Path(__file__).resolve().parents[1]


def summarize_round(admission, composition, report):
    """Include the complete cohort's stages in the round's printed result."""
    return {**composition,
            'accepted': admission['accepted'],
            'stock_load_attempted': admission['load_attempted'],
            'first_stage_counts': report['first_stage_counts'],
            'first_divergence': report['first_divergence'],
            'trace_calls': report['trace_calls'],
            'native_imports': report['native_imports']}


def require_completed_build(cfg, out):
    cohort = table(cfg['cohort'])
    built = table(out / 'build.tsv')
    if (len(built) != len(cohort) or
            {row['function'] for row in built} != {row['function'] for row in cohort}):
        raise ValueError('incomplete build: cannot reuse a partial cohort')


def prepare_provider_hints(cfg, explicit, work, out):
    """Snapshot guest names for the C++ cut, without reusing code or verdicts."""
    previous = work / 'previous-stock-loads.tsv'
    source = explicit or cfg.get('provider_coverage')
    if (not explicit and cfg.get('cut_authority') and previous.is_file() and
            (not source or cfg.get('provider_seed_snapshot'))):
        source = previous
    if not source:
        return cfg
    retained = out / 'provider-seed.tsv'
    if Path(source).resolve() != retained.resolve():
        shutil.copyfile(source, retained)
    return {**cfg, 'provider_coverage': str(retained), 'provider_seed_snapshot': True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--btf-tool', type=Path,
                        help='diagnostic override; default is the recipe\'s C++ BTF tool')
    parser.add_argument('--report-only', action='store_true',
                        help='replay completed guest evidence without rebuilding or booting')
    parser.add_argument('--reuse-build', type=Path,
                        help='completed build results to reuse; write fresh guest evidence to --out')
    parser.add_argument('--reuse-native-build', action='store_true',
                        help='resume final-image extraction using this work directory\'s frozen source recipe')
    parser.add_argument('--native-build', type=Path,
                        help='reuse a matching instrumented image/BTF read-only; skip bootstrap and Kbuild')
    parser.add_argument('--reuse-extraction', action='store_true',
                        help='reuse the completed cut for the same source/image; refresh C++ context metadata')
    parser.add_argument('--provider-coverage', type=Path,
                        help='callee-name hints; default is the previous completed admission in --work')
    args = parser.parse_args()
    if args.reuse_build and (args.report_only or args.reuse_native_build or
                            args.native_build or args.reuse_extraction or args.provider_coverage):
        parser.error('--reuse-build uses the recorded build recipe; omit build and report overrides')
    if args.reuse_extraction and not (args.native_build or args.reuse_native_build):
        parser.error('--reuse-extraction requires --native-build or --reuse-native-build')
    if args.reuse_extraction and args.provider_coverage:
        parser.error('--provider-coverage changes the cut; omit --reuse-extraction')
    work, out = args.work.resolve(), args.out.resolve()
    if args.reuse_build and args.reuse_build.resolve() == out:
        parser.error('--reuse-build and --out must differ to retain previous guest evidence')
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    units = work / 'unified'
    units.mkdir(exist_ok=True)
    guest_work = work.parent / ('reuse-' + out.name) if args.reuse_build else work
    source_config = work / 'source-config.json'
    config = (out / 'compiler-config.json' if args.report_only else
              args.reuse_build / 'compiler-config.json' if args.reuse_build else
              source_config if args.reuse_native_build else args.config)
    cfg = json.loads(config.read_text())
    if args.reuse_build:
        require_completed_build(cfg, args.reuse_build)
        # Keep the source round's guest files too. Only the scratch directory
        # changes; compiled objects, image and entry metadata stay unchanged.
        cfg = {**cfg, 'load_command': list(cfg['load_command'])}
        if '--work' in cfg['load_command']:
            cfg['load_command'][cfg['load_command'].index('--work') + 1] = str(
                guest_work / 'admission')
        (out / 'compiler-config.json').write_text(json.dumps(cfg, indent=2) + '\n')
        shutil.copyfile(args.reuse_build / 'build.tsv', out / 'build.tsv')
        for report in args.reuse_build.glob('*-program-entry.json'):
            shutil.copyfile(report, out / report.name)
    if not args.report_only and not args.reuse_build and not args.reuse_extraction:
        cfg = prepare_provider_hints(cfg, args.provider_coverage, work, out)
    btf_tool = args.btf_tool or cfg.get('btf_tool') or cfg.get('cut_authority')
    if not args.report_only and not args.reuse_build and not btf_tool:
        parser.error('the recipe needs btf_tool or --btf-tool')
    require_guest(cfg, 'load_command')
    if not args.report_only and not args.reuse_build:
        if not args.reuse_native_build:
            cfg = prepare_abi(cfg, units, out)
        source_config.write_text(json.dumps(cfg, indent=2) + '\n')
    compiler = Path(cfg['entry_plugin']).parent
    timings = []

    def run(script, arguments, log):
        command = ['nice', '-n', '10', sys.executable, str(ROOT / script),
                   *map(str, arguments)]
        print('START ' + log, flush=True)
        started = time.monotonic()
        succeeded = False
        try:
            with (out / log).open('w') as stream:
                subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT, check=True)
            succeeded = True
        finally:
            elapsed = time.monotonic() - started
            timings.append(dict(log=log, seconds=elapsed, succeeded=succeeded))
            (out / 'phase-timings.json').write_text(json.dumps(timings, indent=2) + '\n')
        print(f'DONE {log} ({elapsed:.1f}s)', flush=True)

    if not args.report_only and not args.reuse_build:
        include = None
        context_defs = context_ids = None
        if (not args.native_build and cfg.get('cut_authority') and
                cfg.get('program_type') in ('SYSCALL', 'TRACING')):
            include = work / 'authority-bootstrap.inc'
            if cfg.get('lowering', {}).get('context_pairs') and cfg['program_type'] == 'TRACING':
                context_defs = work / 'context-bootstrap-defs.inc'
                context_ids = work / 'context-bootstrap-ids.inc'
            if not args.reuse_native_build:
                bootstrap = work / 'authority-bootstrap'
                bootstrap_out = out / 'authority-bootstrap'
                run('runtime/unified_cohort.py',
                    ['--config', source_config, '--work', bootstrap,
                     '--out', bootstrap_out, '--phase', 'extract'], 'authority-bootstrap.log')
                shutil.copyfile(bootstrap / 'native-imports.inc', include)
                shutil.copyfile(bootstrap / 'native-authority.tsv',
                                bootstrap_out / 'native-authority.tsv')
                if context_defs:
                    shutil.copyfile(bootstrap / 'context-defs.inc', context_defs)
                    shutil.copyfile(bootstrap / 'context-ids.inc', context_ids)
                shutil.rmtree(bootstrap)

        def build_native():
            run('runtime/build_native_cohort.py',
                ['--config', source_config, '--work', work / 'native', '--out', out / 'native',
                 '--registry-plugin', compiler / 'route_registry.so',
                 *(['--imports-include', include] if include else []),
                 *(['--context-defs', context_defs, '--context-ids', context_ids]
                   if context_defs else [])], 'native-driver.log')

        if not args.reuse_native_build and not args.native_build:
            build_native()
        native = args.native_build.resolve() if args.native_build else work / 'native/kernel-build'
        runtime_config = work / 'runtime-config.json'
        for attempt in range(3 if include else 1):
            run('runtime/prepare_native_runtime.py',
                ['--config', source_config, '--native-build', native, '--btf-tool', btf_tool,
                 '--metadata', work / 'runtime-inputs', '--output', runtime_config],
                'runtime-inputs-driver.log')
            phase = 'context' if args.reuse_extraction else 'extract'
            if args.reuse_extraction:
                restore_completed_cut(units)
            run('runtime/unified_cohort.py',
                ['--config', runtime_config, '--work', units, '--out', out,
                 '--phase', phase], phase + '-driver.log')
            import_match = not include or include.read_bytes() == (units / 'native-imports.inc').read_bytes()
            context_match = not context_defs or (
                context_defs.read_bytes() == (units / 'context-defs.inc').read_bytes() and
                context_ids.read_bytes() == (units / 'context-ids.inc').read_bytes())
            if import_match and context_match:
                break
            if attempt == 2:
                raise RuntimeError('native import authority did not converge with runtime BTF')
            include = work / ('authority-round-' + str(attempt + 1) + '.inc')
            shutil.copyfile(units / 'native-imports.inc', include)
            if context_defs:
                context_defs = work / ('context-round-' + str(attempt + 1) + '-defs.inc')
                context_ids = work / ('context-round-' + str(attempt + 1) + '-ids.inc')
                shutil.copyfile(units / 'context-defs.inc', context_defs)
                shutil.copyfile(units / 'context-ids.inc', context_ids)
            build_native()
        run('runtime/unified_cohort.py',
            ['--config', runtime_config, '--work', units, '--out', out, '--phase', 'build'],
            'build-driver.log')
        compress_completed_logs(out)
    if not args.report_only:
        run('runtime/unified_cohort.py',
            ['--config', out / 'compiler-config.json', '--work', units, '--out', out,
             '--phase', 'admit'], 'admit-driver.log')
    # Admission and composition consume the same objects and actual image.
    effective = json.loads((out / 'compiler-config.json').read_text())
    load = effective['load_command']
    image = load[load.index('--image') + 1]
    libbpf = load[load.index('--libbpf') + 1]
    composed = out / 'composed'
    if not args.report_only:
        composition_work = (guest_work / 'composition'
                            if args.reuse_build else work / 'composition')
        run('runtime/run_unified_load.py',
            ['--image', image, '--libbpf', libbpf, '--component',
             '--guest-timeout', effective.get('guest_timeout', 900),
             '--work', composition_work, '--build', out / 'build.tsv',
             '--out', composed, '--admitted', out / 'stock-loads.tsv',
             '--entry-reports', out], 'composition-driver.log')
    revision = effective.get('compiler_revision') or (compiler / 'revision.txt').read_text().strip()
    run('experiments/m2-busybox-set/record-unified-round.py',
        ['--build', out / 'build.tsv', '--stock-loads', out / 'stock-loads.tsv',
         '--stock-log', out / 'guest.log',
         '--guest-log', composed / 'guest.log',
         '--canonical-manifest', cfg['canonical_manifest'], '--revision', revision,
         '--out', out / 'report', '--cut-functions', units / 'units/functions.tsv',
         '--cut-bindings', units / 'units/bindings.tsv'], 'report-driver.log')
    admission = json.loads((out / 'load-summary.json').read_text())
    composition = json.loads((composed / 'load-summary.json').read_text())
    report = json.loads((out / 'report/summary.json').read_text())
    summary = summarize_round(admission, composition, report)
    (out / 'round-summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary), flush=True)
    if not args.report_only and not args.reuse_build:
        shutil.copyfile(out / 'stock-loads.tsv', work / 'previous-stock-loads.tsv')
        print('START completed build retention', flush=True)
        retained = archive_completed_build(units)
        (out / 'build-retention.json').write_text(json.dumps(retained, indent=2) + '\n')
        print('DONE completed build retention', flush=True)


if __name__ == '__main__':
    main()
