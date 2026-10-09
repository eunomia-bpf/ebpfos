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
| Decode CMOV16/32/64 register and memory operands; select from the existing flags, preserve aliases and read memory unconditionally | WK pending; matched whole-image replay removes 211 CMOV64 sites in 171 functions, including core `strncpy_from_user`; zero functions leave or re-enter assembly | 46 host controls; 1,024 separate native/eBPF KVM pairs, zero differences; all 16 conditions and register widths, canonical stock admission. Raw: `results/p-cmov-20261009.tar.gz`, `results/p-cmov-kvm-20261009.tar.gz` |
| Join source alignment only after every entry path establishes it; retain proved offset residues through indexed GEPs and pointer selects | WK pending; matched whole-image replay lowers two CMPXCHG64 and one INC32 site. Zero functions leave or re-enter assembly; no admission gain claimed | 45 host controls: unchecked loop entry, omitted predecessor access, differing bases/residues, selected SSA identity. XCHG32/64 family: old compiler fails codegen; 1,024 separate native/eBPF KVM pairs, zero differences; L1 execution and canonical stock admission. Raw: `results/p-merged-align-20261009.tar.gz`, `results/p-merged-align-kvm-20261009.tar.gz` |
| Reuse alignment from a guaranteed later source access in the same basic block; stop at possible exits and volatile stores | WK pending; matched whole-image replay lowers 24 sites. Eight functions leave assembly, three core (`__mutex_remove_waiter`, `ring_buffer_empty_cpu`, `trace_pid_list_clear`); none re-enter. No admission gain claimed | 43 host controls, including non-returning/unwinding calls, conditional accesses and volatile stops. XCHG32/64 family: previous compiler fails codegen; 1,024 separate native/eBPF KVM pairs, zero differences; L1 execution and canonical stock admission. Raw: `results/p-following-align-20261009.tar.gz`, `results/p-following-align-kvm-20261009.tar.gz` |
| Require proven natural alignment for implicit/explicit LOCK XCHG32/64, preserve source clobbers and volatility, retry after optimization | WK pending; safety repair retains 96 more XCHG sites in a matched whole-image replay. One function leaves assembly; 18 re-enter, two core (`kswapd_clear_hopeless`, `ptep_clear_flush`). No admission gain claimed | 42 host controls; old compiler assigns alignment to an unproved pointer. 1,024 separate native/eBPF KVM pairs, zero differences; old/intermediate/final words and neighbors checked. L1 execution image; canonical stock admission (canonical execution returned EOPNOTSUPP). Raw: `results/p-xchg-proof-20261009.tar.gz`, `results/p-xchg-proof-kvm-20261009.tar.gz` |
| Retry MC memory rules after normal optimization exposes register-derived addresses | WK pending; matched whole-image MC replay lowers 23 sites. Four functions leave assembly, including core `finish_fault`; none re-enter. No admission gain claimed | 41 MC and 38 WK host controls. Arithmetic, compare-exchange, byte-logical and private-bit families: 1,024 separate native/eBPF KVM pairs each, zero differences; canonical stock admission. Raw: `results/p-late-mc-20261009.tar.gz`, `results/p-late-memory-kvm-20261009.tar.gz` |
| Bind CF/NC for private BTS/BTR/BTC; prove the effective word remains inside the same allocation, including loops | WK pending. Matched whole-image replay: BTR64mr retains four fewer sites, BTS64mi8 ten fewer, BTS64mr 21 more. One function leaves assembly; nine re-enter, two core (`folio_add_lru_vma`, `reusable_anon_vma`). No admission gain claimed | 40 host controls; previous compiler splits an unbounded private-base index. 1,024 separate native/eBPF KVM pairs, zero differences; CF/NC, neighboring words and loop iterations checked; canonical stock admission. Raw: `results/p-private-bit-flags-20261009.tar.gz`, `results/p-private-bit-flags-kvm-20261009.tar.gz` |
| Return SF/ZF from the updated byte in LOCK OR/AND/XOR | WK pending; matched whole-image replay lowers 38 sites. Ten functions leave nonempty assembly, including core `find_lock_entries` and `folio_referenced`; no admission gain claimed | 39 host controls; previous compiler retains these flag sites. 1,024 separate native/eBPF KVM pairs, zero differences; byte flags, full words and neighbors checked; canonical stock admission. Raw: `results/p-byte-flags-20261009.tar.gz`, `results/p-byte-flags-kvm-20261009.tar.gz` |
| Atomic scalar-region extension for LOCK byte masks (trial removed) | No additional MC lowerings; zero functions leave assembly. No admission measurement for this removed trial | Differential test not run; 39 host controls pass. Raw: `results/p-atomic-regions-20261009.tar.gz` |
| Reuse alignment from dominating LLVM atomics and nonempty copies/fills | WK pending; matched whole-image replay lowers 21 sites, including core `put_ucounts` CMPXCHG. Zero functions leave nonempty assembly; no admission gain claimed. All 120 file rows attempted: 29 lifted / 47 aliases / 44 unavailable | 38 host controls; old compiler fails the atomic alignment control. 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission. Raw: `results/p-atomic-access-align-20261009.tar.gz`, `results/p-atomic-access-align-kvm-20261009.tar.gz` |
| Reuse a dominating scalar region for LOCK byte OR/AND/XOR | WK pending; matched whole-image replay lowers 62 sites. Eight functions leave nonempty assembly, three core (`__cpa_process_fault`, `alloc_pmd_page`, `alloc_pte_page`); no admission gain claimed. All 120 file rows still attempted: 29 lifted / 47 aliases / 44 unavailable | 37 host controls; old compiler fails the new region control. 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission. Raw: `results/p-byte-regions-20261009.tar.gz`, `results/p-byte-regions-kvm-20261009.tar.gz` |
| Preserve bounded source GEP indices for GS MOV32/64 | WK pending; matched full-image replay: +0 sites, zero functions leave assembly. CPU-storage identity remains unresolved for `cyc2ns`; all 120 file rows still attempted: 29 lifted / 47 aliases / 44 unavailable | 36 host controls, 84 C++ storage checks; 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission. Raw: `results/p-indexed-gs-20261009.tar.gz`, `results/p-indexed-gs-kvm-20261009.tar.gz` |
| Assemble original module bodies in memory when census-time objects are missing | WK pending; all 120 rows replayed together: 29 lifted / 47 C aliases / 44 unavailable, two additional bodies (`int3_selftest_callee`, `nop_func`). `int3_selftest_asm` now reaches its explicit INT3 requirement; no admission gain claimed | Nine host controls; module MOV32/64 family: 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission. Raw: `results/p-module-source-20261009.tar.gz`, `results/p-module-writes-kvm-20261009.tar.gz` |
| Reuse dominating-access alignment for LOCK BTS/BTR/BTC | WK pending; matched full-image replay lowers 113 sites. 23 callers leave nonempty assembly, five core (`__wakeup_flusher_threads_bdi`, `filemap_check_errors`, `folio_clear_dirty_for_io`, `isolate_lru_folios`, `print_trace_fmt`); no admission gain claimed | 35 host controls; previous compiler fails the new alignment control. 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission. Raw: `results/p-locked-bits-align-20261009.tar.gz`, `results/p-locked-bits-global-kvm-20261009.tar.gz`; rejected variable-stack fixture retained in `results/p-locked-bits-align-kvm-20261009.tar.gz` |
| Decode aligned LOCK AND/XOR memory forms; bind literal `i`/`e` operands | WK pending; matched full-image replay lowers seven sites in five callers, four core (`__schedule`, both rwsem slow paths, `up_read`). All retain other assembly; no admission gain claimed | 35 host controls; 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission. Raw: `results/p-locked-logical-20261009.tar.gz`, `results/p-locked-logical-kvm-20261009.tar.gz` |
| Derive locked-memory alignment from dominating LLVM accesses; require it for CMPXCHG | WK admission pending. Matched full-image MC replay: 372 additional sites lower, 614 unproved CMPXCHG sites retained; 107 functions leave nonempty inline assembly, 18 re-enter | 34 host controls; old compiler fails CMPXCHG regression. 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission. Raw: `results/p-source-local-align-20261009.tar.gz`, `results/p-source-local-align-atomic-kvm-20261009.tar.gz` |
| Normalize a standalone MC LOCK prefix for arithmetic, XADD and CMPXCHG | +0 full-image MC replacements; corrected WK admission pending, no acceptance claimed | 32 host controls; 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission. Raw: `results/p-lock-prefix-kvm-20261009.tar.gz` |
| Remove template fallback after MC rejection | Corrected-compiler WK admission pending; 1,929 sites in 1,029 functions retained explicitly in full-image replay | No new opcode semantics; 31 host controls pass; old compiler fails alignment/shared-bit regression |
| Whole configured image through WK with the recorded frozen compiler | {summary['admitted']:,} original bodies admit; {compiled}/{assembly['lifted']} lifted file bodies compile, {admitted}/{assembly['lifted']} admit. Separate image baseline; no per-rule gain claimed | Existing instruction-family KVM results above; full image is admission-only |
| Previously committed YMM shuffle scratch and SHA register aliases | Earlier matched replay: +0 source admissions, 27/29 compile, eight admit | One representative per family: 1,024 native/eBPF KVM pairs each, zero differences |

Open core requirements: exception recovery (nofault copies, machine-check
copies); CPU storage identity (`_prb_read_valid`, `native_sched_clock`);
alignment proof or an unaligned LOCK KOperation (`_raw_spin_lock`, `_raw_write_lock`);
P7/P8 task-stack context (`__switch_to_asm`). SHA-RORX and BLAKE AVX-512
exceed the unchanged BPF stack limit. All-eBPF boot/BusyBox is untested.

Earlier frozen baseline (`results/p-mc-configured-20261008T233556Z.tar.gz`):
14,464 compiled / 2,491 own-body admitted / 2,335 closure-complete. It contains
the removed template fallback and unproved CMPXCHG alignment and cannot
establish corrected MC compilation.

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
