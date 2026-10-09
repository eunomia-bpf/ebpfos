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
    raw = str(archive.relative_to(ROOT))
    image = identity['input']['image.bzImage'][:12]
    report = f'''# Assembly batch

Configured-image whole batch: **{summary['compiled']:,}/20,965
compiled / {summary['admitted']:,} own-body admitted /
{summary['closure_complete']:,} closure-complete**. Auxiliary bodies:
{summary['auxiliary']['compiled']}/{summary['auxiliary']['measured']} compile,
{summary['auxiliary']['admitted']} admit. LLVM 18.1.3; matching U L1 image
SHA256 `{image}`, stock KVM verifier, limits unchanged. Frozen compiler source
SHA256 `{identity["source_key"][:12]}`; raw compiler sources and identities are
in the archive. This is a separate image baseline; no canonical admission
delta or per-rule attribution is claimed.
[Canonical WK results](../wk-whole-kernel/STATUS.md).

All **{assembly['selected']} real assembly rows** were attempted together:
**{assembly['lifted']} lifted / {assembly['assembly_aliases']} weak C-body
alias obligations / {assembly['unavailable']} unavailable**. SC owns trampolines.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Bind unproved-alignment scalar XCHG32/64 to existing exchange recipes; retain implicit LOCK, old words, source clobbers and typed pointer exchanges | WK admission pending. Matched replay removes 63 XCHG sites (50 word, 13 qword): seven functions leave assembly, three core (`kswapd_clear_hopeless`, `ptep_clear_flush`, `shrink_slab`); none re-enter | 56 host controls; previous compiler fails family codegen; 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission; deliberately misaligned 32/64-bit words rejected. Raw: `results/p-xchg-kop-20261009.tar.gz`, `results/p-xchg-kop-kvm-20261009.tar.gz` |
| Bind unproved-alignment scalar LOCK CMPXCHG32/64 to existing opcode recipes; derive ZF from the observed old word and keep pointer exchanges typed | WK admission pending. Matched replay removes 615 CMPXCHG sites (72 word, 543 qword): 21 functions leave assembly, six core (including `_raw_spin_lock`, `__file_ref_put`, `nbcon_emit_next_record`); none re-enter | 55 host controls; previous compiler fails family codegen; 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission; deliberately misaligned 32/64-bit words rejected. Raw: `results/p-cmp-kop-20261009.tar.gz`, `results/p-cmp-kop-kvm-20261009.tar.gz` |
| Bind unproved-alignment LOCK XADD32 to the existing atomic32 fetch-add recipe; preserve source operands, old word and requested clobbers | WK admission pending. Matched replay removes 352 XADD32 sites: 172 functions leave assembly, 11 core (including `_raw_read_lock`, `rwsem_mark_wake`, `wake_up_q`); none re-enter | 54 host controls; previous compiler fails family codegen; 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission; deliberately misaligned 32/64-bit words rejected. Raw: `results/p-xadd32-kop-20261009.tar.gz`, `results/p-xadd32-kop-kvm-20261009.tar.gz` |
| Bind XADD32/64 register-width modifiers; use the existing LOCK XADD64 descriptor when IR alignment is unproved | WK admission pending. Matched replay removes all 139 XADD64 sites: 46 functions leave assembly, eight core (including `fput`, `up_read`, `up_write`); none re-enter. 55 sites use ordinary BPF atomics, 84 use the opcode descriptor | 53 host controls; previous compiler fails family codegen; 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission; deliberately misaligned word rejected. Raw: `results/p-xadd-kop-20261009.tar.gz`, `results/p-xadd-kop-kvm-20261009.tar.gz` |
| Require proved source alignment for LOCK XADD32/64; preserve volatility and requested memory clobbers; keep unlocked XADD as one local effect | Safety repair, no admission gain claimed. Matched replay retains 352 more XADD32 sites: 172 functions re-enter assembly (11 core; six previously admitted); seven leave. WK admission delta pending | 50 host controls; old compiler invents alignment and drops clobbers; 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission. Raw: `results/p-xadd-proof-20261009.tar.gz`, `results/p-xadd-proof-kvm-20261009.tar.gz` |
| Bind LOCK byte AND/OR/XOR without requiring a compiler memory clobber; retain clobbers when present and the existing containing-word proof | WK pending; matched image replay retains 76 fewer AND8 sites. 13 functions leave assembly, two core (`__pte_alloc`, `__unmap_pmd_range`); none re-enter | 49 host controls; previous compiler fails codegen; 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission. Raw: `results/p-byte-clobber-20261009.tar.gz`, `results/p-byte-clobber-kvm-20261009.tar.gz` |
| Prove alignment from a matching later access on every finite continuation; stop at exits, possible non-return, unwinding and unchecked cycles | WK pending; matched image replay lowers five sites. Two functions leave assembly (`do_call_rcu_ttrace`, `insert_page_into_pte_locked`), neither in the recorded core set; none re-enter | 48 host controls; previous compiler fails codegen; 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission. Raw: `results/p-following-paths-20261009.tar.gz`, `results/p-following-paths-kvm-20261009.tar.gz` |
| Preserve source memory clobbers around GS MOV8/16/32/64 loads; retain CPU-storage binding and unsupported exception contexts | Constraint-preservation repair; no admission gain claimed. Matched image replay: zero functions leave or re-enter assembly; WK admission pending | 51 host controls; old compiler drops both barriers; 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission. Raw: `results/p-gs-clobber-20261009.tar.gz`, `results/p-gs-clobber-kvm-20261009.tar.gz` |
| Bind integral AS0 pointer operands to LOCK CMPXCHG64 without erasing their types; preserve source volatility and memory clobbers | WK pending; matched whole-image replay retains 139 fewer CMPXCHG64 sites. 22 functions leave assembly, two core (`__mutex_unlock_slowpath`, `add_page_to_zone_llist`); none re-enter | 47 host controls; previous compiler fails codegen; 1,024 separate native/eBPF KVM pairs, zero differences, canonical stock admission. Raw: `results/p-pointer-cmp-20261009.tar.gz`, `results/p-pointer-cmp-kvm-20261009.tar.gz` |
| Decode all real assembly rows together; bind observed caller registers and configured sections | {compiled}/{assembly['lifted']} lifted file bodies compile; {admitted} admit on this configured image. Totals, not a newly-admitted delta | Existing separate native/eBPF KVM families: `results/p-module-writes-kvm-20261009.tar.gz`, `results/p-sha-alias-kvm-20261008.tar.gz`; full rows and stock failures in `{raw}` |
| Decode CMOV16/32/64 register and memory operands; select from the existing flags, preserve aliases and read memory unconditionally | WK pending; matched whole-image replay removes 211 CMOV64 sites in 171 functions, including core `strncpy_from_user`; zero functions leave or re-enter assembly | 46 host controls; 1,024 separate native/eBPF KVM pairs, zero differences; all 16 conditions and register widths, canonical stock admission. Raw: `results/p-cmov-20261009.tar.gz`, `results/p-cmov-kvm-20261009.tar.gz` |

Core requirements: exception recovery, GS CPU-storage identity and P7/P8
task-stack context. The existing atomic32 fetch-add recipe now binds unproved-alignment
LOCK XADD32 sites; 58 XADD32 forms remain explicit in the matched replay.
SC owns static-call trampolines and indirect calls.
SHA-RORX/BLAKE AVX-512 exceed the unchanged BPF stack limit.
All-eBPF boot/BusyBox remains untested.

Raw compiler failures, named stock verdicts, sources and image identities:
`{raw}`. MC-only audit: `results/p-fallback-audit-20261009.tar.gz`.
Family tests: `results/p-local-arithmetic-kvm-20261008.tar.gz`,
`results/p-local-exchanges-kvm-20261008.tar.gz`,
`results/p-shuffle-final-kvm-20261008.tar.gz`,
`results/p-sha-alias-kvm-20261008.tar.gz`. Canonical IR/BTF/images are referenced.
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
