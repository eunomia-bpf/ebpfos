"""Find the smallest prefix of A's programs whose AOT image fails B.

The bound manifest is cut into programs (an entry with its subprogram copies,
which only that entry calls). A prefix of programs is linked into the tree's
AOT image and booted with the tree's measurement; a prefix of none is the
native image, which passes. Each step costs one link and one boot, about
three minutes, so the search over the whole image takes about thirteen steps.
The program at the end of the smallest failing prefix is needed for the
failure; the last step boots it alone, which says whether it needs the
programs before it. The whole image is linked again at the end.

The result names a body to read for the compiler's mistake: fixes go to the
compiler or JIT, for the whole class (docs/design: nothing one by one).

usage: python3 experiments/edit-loop/boot_bisect.py --tree TREE --out OUT
"""
import argparse
import csv
import gzip
import json
from concurrent.futures import ThreadPoolExecutor
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def programs(rows):
    groups = {}
    for row in rows:
        path = Path(row['object'])
        groups.setdefault((path.parent.parent.name, path.stem.rsplit('-', 1)[0]), []).append(row)
    return list(groups.values())


def link(tree, rows, out, jobs=16):
    out.mkdir(parents=True, exist_ok=True)
    manifest = out/'manifest.json'
    manifest.write_text(json.dumps(rows, indent=1) + '\n')
    with (out/'link.log').open('w') as log:
        return subprocess.run(
            [sys.executable, '-m', 'tools.aot.build', '--kernel-source', str(tree/'kernel'), '--work', str(tree/'build'),
             '--inputs', str(tree/'inputs'), '--config', str(tree/'kernel.config'), '--manifest', str(manifest),
             '--pahole', 'scripts/pahole-globals.sh', '--link-only', '--jobs', str(jobs)],
            cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, env=dict(os.environ, PAHOLE_BINARY=str(tree/'pahole'))).returncode


def boot(tree, out):
    raw = out/'raw'
    with (out/'boot.log').open('w') as log:
        code = subprocess.run([sys.executable, '-m', 'tools.eval.measure', '--config', str(tree/'inputs/measurement.json'),
                               '--out', str(out/'measure'), '--raw', str(raw)],
                              cwd=ROOT, stdout=log, stderr=subprocess.STDOUT).returncode
    signature = ''
    serial = raw/'boot/00-aot-serial.log.gz'
    if serial.is_file():
        text = gzip.open(serial, 'rb').read().decode(errors='replace')
        found = re.search(r'^RIP: 0010:\S+|Kernel panic[^\n]*', text, re.M)
        signature = found.group(0) if found else ''
    return code, signature


def smoke(tree, out):
    """Boot the installed subset and Native base through the shared guest runner.

    The existing functional workload checks its own results; compare its
    deterministic fields, retaining elapsed times only as diagnostic output.
    This does not publish the measurement framework's six numbers.
    """
    from concurrent.futures import ThreadPoolExecutor
    from tools.kvm_guest import guest
    modes = ('syscall','file-mask','page-fault','context-switch','file-fault','c-paths')
    launch = ('set -e\n/bin/busybox mkdir -p /tmp\n'
              '/bin/busybox mount -t tmpfs none /tmp\n' +
              ''.join('/low-level '+mode+' > /output/'+mode+'\n' for mode in modes))
    def one(image):
        destination = out/image
        guest(destination/'staging', destination, tree/'inputs'/(image+'.bzImage'),
              {'low-level':tree/'inputs/workloads/low-level'}, launch, 'run',
              cpus=4, memory_mib=2048, timeout_seconds=120, retire_staging=True)
        return image, {mode:gzip.decompress((destination/'run'/(mode+'.gz')).read_bytes()).decode().strip().split(',')[:3]
                       for mode in modes}
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = dict(pool.map(one, ('native','aot')))
    report = dict(functional_outputs=results, equal=results['native']==results['aot'],
                  scope='Two real KVM boots, functional fields only; not coverage or performance measurement')
    out.joinpath('smoke.json').write_text(json.dumps(report, indent=2)+'\n')
    if not report['equal']:
        raise RuntimeError('subset functional outputs differ; see '+str(out/'smoke.json'))
    return report


def subset(tree, cohort, out, jobs):
    """Refresh and boot one affected class, then restore the sole full image.

    Source units and prepared objects use the same persistent canonical paths.
    Raw subset plans/exports stay evidence. At every link the one AOT image
    is replaced in place; no second image or Native build is created.
    """
    from tools.aot.lower_unit import tools, lower_batch, collect
    from tools.aot.census import prepare
    from tools.aot.prepare_image_inputs import prepare_entry
    from tools.aot.bind_koperations import TargetBindings
    from tools.aot.capture_sites import bind
    out.mkdir(parents=True, exist_ok=True)
    native, compiler = tree/'inputs/native.vmlinux',tree/'compiler'
    records = json.loads(cohort.read_text())
    tools(compiler, native)  # Includes abi.so and subprograms.so in shared PLUGINS.
    outcomes = lower_batch(compiler,native,records,jobs)
    (out/'lowering.json').write_text(json.dumps(outcomes,indent=2)+'\n')
    # The packaging reader consumes the index; refresh it after canonical
    # per-unit results, so a stale compiled label cannot reuse an old object.
    collect(tree/'units',tree/'src')
    resolver = TargetBindings(native,census=compiler/'census-unit',ids=compiler/'koperation-ids')
    prepared = out/'prepared'
    prepare(tree/'units',tree/'inputs/native.o',tree/'inputs/prepared',
        compiler/'census-unit',compiler/'bpf-codegen',jobs=jobs,
        native_symbols=tree/'inputs/native-callable-symbols.txt',
        object_arguments=compiler/'types.so',
        selection={row['function'] for row in records},report_output=prepared,
        finalize_entry=lambda entry:prepare_entry(entry,{},codegen=compiler/'bpf-codegen',resolver=resolver))
    entries = json.loads((prepared/'entries.json').read_text())
    (prepared/'pools.json').write_text(json.dumps({e['object']:e['constant_pool']
        for e in entries if e.get('constant_pool')},indent=2)+'\n')
    export = out/'export'
    command = [sys.executable,'-m','tools.aot.export',
        '--files',str(prepared/'export/files.json'),'--constant-pools',str(prepared/'pools.json'),
        '--driver',str(tree/'inputs/exporter/image_export'),'--kernel-image',str(tree/'inputs/native.bzImage'),
        '--run',str(out/'export-guest'),'--output',str(export),'--native',str(tree/'inputs/native.o'),
        '--objtool',str(tree/'build/tools/objtool/objtool'),'--config',str(tree/'kernel.config'),
        '--source-config',str(tree/'kernel.config'),'--memory-mib','8192','--load-jobs','4',
        '--cpus','4','--timeout-seconds','300']
    with (out/'export.log').open('w') as log:
        subprocess.run(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True)
    bound = export/'bound-manifest.json'
    bind(tree/'inputs/native.o',tree/'inputs/prepared',export/'manifest.json',compiler/'census-unit',bound)
    return install_subset(tree,json.loads(bound.read_text()),out,jobs)


def install_subset(tree, rows, out, jobs):
    """Install/boot one subset and restore the same sole full image."""
    full = json.loads((tree/'inputs/export/bound-manifest.json').read_text())
    result = dict(scope='Affected-unit subset; no full export or coverage claim')
    # Restoration is a relink of the retained known-good full manifest, not a
    # second kept image or a claim that those old objects use the new compiler.
    try:
        result['subset_link'] = link(tree,rows,out/'subset-link',jobs)
        if result['subset_link']:
            raise RuntimeError('subset link failed; see '+str(out/'subset-link/link.log'))
        # Retain diagnostics before restoration replaces the sole AOT image.
        # These tools report differences; no difference threshold gates load.
        manifest = out/'subset-manifest.json'
        manifest.write_text(json.dumps(rows,indent=2)+'\n')
        commands = [
            ('special', [sys.executable,str(ROOT/'tools/aot/compare_bodies.py'),
                str(tree/'inputs/native.vmlinux'),str(tree/'inputs/aot.vmlinux'),
                str(tree/'inputs/feature-bits.tsv'),'--manifest',str(manifest),
                '--out',str(out/'subset-special')]),
            ('frames', [sys.executable,str(ROOT/'experiments/usecases/uc1-specialized/codegen/e2-whole-chain/stackuse.py'),
                str(tree/'inputs/native.vmlinux'),str(tree/'inputs/aot.vmlinux'),
                '--pressure-cohort',str(manifest),'--out',str(out/'subset-frames')])]
        def report(item):
            name,command=item
            with (out/('subset-'+name+'.log')).open('w') as log:
                subprocess.run(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True)
        with ThreadPoolExecutor(max_workers=2) as workers:
            list(workers.map(report,commands))
        result['subset_body_reports'] = dict(special=str(out/'subset-special'),
                                            frames=str(out/'subset-frames'))
        result['subset_boot'] = smoke(tree,out/'subset-boot')
    finally:
        result['restore_link'] = link(tree,full,out/'restore-link',jobs)
        if result['restore_link'] == 0:
            result['restore_boot'] = smoke(tree,out/'restore-boot')
        (out/'subset-result.json').write_text(json.dumps(result,indent=2)+'\n')
    if result['restore_link']:
        raise RuntimeError('full-image restoration link failed; see '+str(out/'restore-link/link.log'))
    print(json.dumps(result))


def resume_subset(tree, exported, out, jobs):
    """Reuse a completed focused export after a later adapter failure."""
    from tools.aot.capture_sites import bind
    out.mkdir(parents=True,exist_ok=True)
    bound = out/'bound-manifest.json'
    # The subset report owns metadata; Source IR remains in the ONE
    # canonical prepared directory, not in the report's numbered folders.
    bind(tree/'inputs/native.o',tree/'inputs/prepared',exported/'manifest.json',
         tree/'compiler/census-unit',bound)
    return install_subset(tree,json.loads(bound.read_text()),out,jobs)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--cohort', type=Path, help='one affected-unit JSON cohort: refresh, subset boot and restore')
    parser.add_argument('--exported-subset', type=Path, help='resume a completed subset export after preparation')
    parser.add_argument('--smoke-only', action='store_true', help='compare the installed image and Native without relinking')
    parser.add_argument('--jobs', type=int, default=os.cpu_count())
    args = parser.parse_args()
    tree, out = args.tree.resolve(), args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if args.smoke_only:
        print(json.dumps(smoke(tree, out)))
        return
    if args.exported_subset:
        resume_subset(tree,args.exported_subset,out,args.jobs)
        return
    if args.cohort:
        subset(tree,args.cohort,out,args.jobs)
        return
    groups = programs(json.loads((tree/'inputs/export/bound-manifest.json').read_text()))
    with (out/'steps.csv').open('w', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(['step', 'programs', 'link', 'boot', 'seconds', 'signature'])

        def trial(name, chosen):
            start = time.monotonic()
            step = out/name
            linked = link(tree, [row for group in chosen for row in group], step)
            code, signature = boot(tree, step) if linked == 0 else (-1, '')
            writer.writerow([name, len(chosen), linked, code, round(time.monotonic() - start), signature])
            stream.flush()
            return linked, code, signature

        result = dict(programs=len(groups))
        linked, code, signature = trial('all', groups)
        result.update(whole=dict(link=linked, boot=code, signature=signature))
        if linked == 0 and code != 0:
            low, high, step = 0, len(groups), 0
            while high - low > 1 and result.get('stopped') is None:
                middle, step = (low + high) // 2, step + 1
                linked, code, signature = trial(f'step-{step:02d}', groups[:middle])
                if linked:
                    result['stopped'] = f'link failed at step {step}'
                elif code:
                    high = middle
                else:
                    low = middle
            culprit = groups[high - 1]
            linked, code, signature = trial('alone', [culprit])
            result.update(prefix=high, culprit=[row['function'] for row in culprit],
                          objects=sorted({row['object'] for row in culprit}),
                          alone=dict(link=linked, boot=code, signature=signature))
        result['relink'] = link(tree, [row for group in groups for row in group], out/'final')
        (out/'result.json').write_text(json.dumps(result, indent=2) + '\n')
        print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
