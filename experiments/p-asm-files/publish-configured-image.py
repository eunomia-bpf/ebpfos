#!/usr/bin/env python3
"""Publish P's completed WK baseline; never publish a partial batch."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import tarfile
import time

ROOT = Path(__file__).resolve().parents[2]
PATHS = ['experiments/p-asm-files/BATCH.md', 'experiments/p-asm-files/STATUS.md']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, required=True)
    parser.add_argument('--wait', action='store_true', help='wait for the producer to close its archive and remove its raw directory')
    args = parser.parse_args()
    archive = args.archive.resolve()
    directory = archive.with_name(archive.name.removesuffix('.tar.gz'))
    if args.wait:
        while not archive.exists() or directory.exists(): time.sleep(10)
    prefix = directory.name
    with tarfile.open(archive) as saved:
        def read(name):
            return json.load(gzip.GzipFile(fileobj=saved.extractfile(prefix+'/'+name)))
        summary = read('summary.json.gz')
        identity = read('identity.json.gz')
        assembly = read('assembly-report.json.gz')
        rows = []
        for name in ['per-function.jsonl.gz', 'auxiliary-functions.jsonl.gz']:
            with gzip.GzipFile(fileobj=saved.extractfile(prefix+'/'+name)) as stream:
                rows.extend(json.loads(line) for line in stream)
        profile = json.load(saved.extractfile(prefix+'/inline-mc.json'))
    # The completed producer measures every original body, with named stock
    # verdicts. A prefix or missing member is not a whole-image baseline.
    if summary['diagnostic'] or summary['measured'] != 20965:
        raise RuntimeError('refusing to publish an incomplete image measurement')
    # Observed failure: numeric KOperation IDs from another BTF/image can
    # bind a different operation. Preserve the actual batch identity.
    kernel = Path(identity['kernel_build'])
    for name, path in [('vmlinux.btf', kernel/'vmlinux'),
                       ('image.bzImage', kernel/'arch/x86/boot/bzImage')]:
        digest = hashlib.sha256()
        with path.open('rb') as stream:
            for chunk in iter(lambda: stream.read(1 << 20), b''): digest.update(chunk)
        if digest.hexdigest() != identity['input'][name]:
            raise RuntimeError(f'{name} changed after compilation; recompile before publishing this image baseline')
    by_name = {row['function']: row for row in rows}
    bodies = [by_name[name] for name in assembly['definitions']]
    compiled = sum(row['compiled'] for row in bodies)
    admitted = sum(row['admitted'] for row in bodies)
    families = {row['opcode']: row for row in profile['families']}
    raw = str(archive.relative_to(ROOT))
    image = identity['input']['image.bzImage'][:12]
    report = f'''# Assembly batch

Frozen-compiler diagnostic WK baseline: **{summary['compiled']:,}/20,965 compiled /
{summary['admitted']:,}/20,965 own-body admitted /
{summary['closure_complete']:,}/20,965 closure-complete**. Auxiliary functions:
{summary['auxiliary']['compiled']}/{summary['auxiliary']['measured']} compiled,
{summary['auxiliary']['admitted']} admitted. LLVM 18.1.3; stock verifier on
U's L1 KVM image SHA256 `{image}`, limits unchanged. All-eBPF boot/BusyBox
is untested. This is a separate image baseline; no canonical admission delta
or new instruction-rule acceptance is claimed. This frozen compiler still
used the removed assembly-template fallback after MC rejection; these counts
do not establish MC-only compilation. [Canonical WK status](../wk-whole-kernel/STATUS.md).

All **{assembly['selected']} real assembly catalog rows** (66 attributed,
54 decoded extents) were attempted together: **{assembly['lifted']} lifted /
{assembly['assembly_aliases']} weak C-body alias obligations /
{assembly['unavailable']} unavailable**. Static-call trampolines belong to SC.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Remove assembly-template fallback after MC rejection | Corrected-compiler WK admission pending; 1,929 sites in 1,029 functions retained explicitly in the full-image compiler replay | No new opcode semantics; 31 host constraint controls pass; old compiler fails the alignment/shared-bit regression. Raw: `results/p-fallback-audit-20261009.tar.gz` |
| Frozen inline/file compiler with matching U L1 descriptor BTF/image, including the removed template fallback | First full baseline: {summary['admitted']:,} original own bodies admitted; {compiled}/29 lifted file bodies compile, {admitted}/29 admit. No comparable prior delta | Existing local arithmetic and exchange families: 1,024 separate native/eBPF KVM pairs each, zero differences; no instruction rule changes in this batch |
| Shared YMM shuffle scratch and SHA register-alias coverage (already committed) | Earlier matched replay: +0 source admissions; 27/29 compile, eight admit | One representative family each: 1,024 native/eBPF KVM pairs, zero differences, canonical stock admission |
| Discard caller-range assumptions and spill trials | +0 source bodies; no trial code shipped | Compiler diagnostics for caller ranges; paired stock loads for earlier spill trials |

Remaining MC families: MOV **{families['MOV']['sites']:,} sites /
{families['MOV']['functions']:,} functions**; INC **{families['INC']['sites']:,} /
{families['INC']['functions']:,}**. {profile['bound_koperations']:,} sites are
already bound KOperations; {profile['failures'].get('MC parse failed',0)} MC
parser failures remain explicit. Full family counts and stock/compiler failures
are in the compressed batch.

Open core requirements: exception/machine-check recovery (nofault copies,
`copy_mc_enhanced_fast_string`); CPU storage identity (`_prb_read_valid`:
`cpu_number`, whose source address is also serialized by `bpf_do_misc_fixups`;
`native_sched_clock`: `cyc2ns`); P7/P8 task-stack context (`__switch_to_asm`).
SHA-RORX and BLAKE AVX-512 still exceed the unchanged BPF stack limit.

The extractor's declaration-only debug metadata was repaired using V's
`f4d44355`; all missing units were compiled, preserving 10,218 completed
units. Original failure logs, before/after extractors, source snapshots,
input hashes, per-function tables and real KVM logs: `{raw}`.
Canonical IR/BTF/images are referenced, never copied into outputs.

Family evidence: `results/p-local-arithmetic-kvm-20261008.tar.gz`,
`results/p-local-exchanges-kvm-20261008.tar.gz`,
`results/p-shuffle-final-kvm-20261008.tar.gz`,
`results/p-sha-alias-kvm-20261008.tar.gz`. Discarded trials:
`results/p-core-gs-20261008.tar.gz`, `results/p-shuffle-xmm-20261008.tar.gz`.

Rerun: `python3 experiments/p-asm-files/run-configured-image.py --kernel-build .build/u-endstate-kernel --jobs 8 --load-jobs 3`.
'''
    subprocess.run(['git', 'status', '--short'], cwd=ROOT, check=True)
    dirty = subprocess.check_output(['git', 'status', '--porcelain', '--', *PATHS],
                                    cwd=ROOT, text=True)
    if dirty:
        draft = archive.with_name(prefix+'-publication.md')
        draft.write_text(report)
        raise RuntimeError(f'report paths have uncommitted changes; preserved them, saved completed report to {draft}:\n{dirty}')
    (ROOT/PATHS[0]).write_text(report)
    (ROOT/PATHS[1]).write_text('# Assembly-file functions\n\nCurrent all-body and whole-image results: [assembly batch](BATCH.md).\n\nEarlier closure pilots are retained in git history.\n')
    while (ROOT/'.git/index.lock').exists(): time.sleep(1)
    subprocess.run(['git', 'add', '--', *PATHS], cwd=ROOT, check=True)
    subprocess.run(['git', 'commit', '--only', '-m', 'Report complete configured-image MC and stock KVM batch', '--', *PATHS], cwd=ROOT, check=True)
    subprocess.run(['git', 'push', 'origin', 'main'], cwd=ROOT, check=True)
    print(json.dumps({key:summary[key] for key in ['compiled','admitted','closure_complete']}), flush=True)


if __name__ == '__main__': main()
