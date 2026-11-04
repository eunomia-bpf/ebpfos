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
[Current core hub requirements](HUBS.md).

All **{assembly['selected']} real assembly rows** were attempted together:
**{assembly['lifted']} lifted / {assembly['assembly_aliases']} weak C-body
alias obligations / {assembly['unavailable']} unavailable**. SC owns trampolines.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| MC-decoded MOV8/16/32/64 loads bind Linux exception types 3/20, typed source footprints and recovery successors | Full WK admission pending; matched compiler replay now compiles `sized_strscpy`. `copy_from_kernel_nofault` retains unbound fault outputs and GS; `_prb_read_valid` retains GS | 65 host controls; 1,024 separate native/eBPF KVM pairs, zero differences; stock seven-byte-map and null-source rejections. Valid typed sources only; recovery untested. Raw: `results/p-fault-loads-20261009.tar.gz` |
| Valued `asm goto` returns source registers and successor separately; register `SETcc` preserves other bytes and flags | 0 in matched image replay; core fault-recovery loads remain unavailable; WK admission pending | 64 host controls; previous compiler fails codegen; 1,024 separate native/eBPF KVM pairs with explicit SETC, zero differences; canonical stock admission. Raw: `results/p-valued-goto-20261009.tar.gz`, `results/p-valued-goto-kvm-setcc-20261009.tar.gz` |
| LOCK byte masks reuse a complete scalar read guaranteed on every continuation before any ordinary-memory write | WK pending; replay removes six sites, zero functions leave or enter assembly | 61 host controls; previous compiler fails codegen; 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission. Raw: `results/p-byte-following-20261009.tar.gz`, `results/p-byte-following-kvm-20261009.tar.gz` |
| Unlocked void BTS/BTR64 on shared words: bind existing local bit64 recipes; retain signed offsets and immediate wrapping | WK pending. Replay: 360 fewer sites; 71 functions leave assembly, 14 core (including `___d_drop`, `filemap_add_folio`, `xas_store`); none re-enter | 60 host controls; previous compiler fails codegen; 1,024 native/eBPF KVM pairs including unaligned words, zero differences; canonical admission and out-of-bounds rejection. Raw: `results/p-local-bits-kop-20261009.tar.gz`, `results/p-local-bits-kop-kvm-20261009.tar.gz` |
| LOCK BTS/BTR64: bind existing bit64 recipes and image ABI when source alignment is unknown; preserve signed bit offsets, immediate wrapping and CF | WK pending. Matched replay: 169 fewer BTS/BTR sites; 50 functions leave assembly, five core (`__do_fault`, `cpupri_set`, `dequeue_pushable_dl_task`, `enqueue_pushable_dl_task`, `trace_pid_list_set`); none re-enter | 59 host and 19 BTF ABI controls; previous compiler fails codegen; 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission; misaligned word rejected. Raw: `results/p-locked-bits-kop-20261009.tar.gz`, `results/p-locked-bits-kop-kvm-20261009.tar.gz` |
| LOCK ADD/SUB32/64: bind existing fetch-add recipe when source alignment is unknown; reconstruct SF/ZF from the old word and preserve operands/clobbers | WK pending. Matched replay: 75 fewer ADD/SUB sites; 25 functions leave assembly, six core (`file_free`, `folio_remove_rmap_ptes`, `folios_put_refs`, `gup_put_folio`, `pmd_install`, `queued_read_lock_slowpath`); none re-enter | 58 host controls; previous compiler fails codegen; 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission; both misaligned widths rejected. Raw: `results/p-addsub-kop-20261009.tar.gz`, `results/p-addsub-kop-kvm-20261009.tar.gz` |
| LOCK INC/DEC32/64: bind existing recipes when source alignment is unknown; preserve SF/ZF and clobbers | WK pending. Matched replay: 474 fewer INC/DEC sites; 198 functions leave assembly, 17 core; none re-enter | 57 host controls; previous compiler fails codegen; 1,024 native/eBPF KVM pairs, zero differences; canonical stock admission; both misaligned widths rejected. Raw: `results/p-incdec-kop-20261009.tar.gz`, `results/p-incdec-kop-kvm-20261009.tar.gz` |
| Bind unproved-alignment scalar XCHG32/64 to existing exchange recipes; retain implicit LOCK, old words, source clobbers and typed pointer exchanges | WK admission pending. Matched replay removes 63 XCHG sites (50 word, 13 qword): seven functions leave assembly, three core (`kswapd_clear_hopeless`, `ptep_clear_flush`, `shrink_slab`); none re-enter | 56 host controls; previous compiler fails family codegen; 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission; deliberately misaligned 32/64-bit words rejected. Raw: `results/p-xchg-kop-20261009.tar.gz`, `results/p-xchg-kop-kvm-20261009.tar.gz` |
| Bind unproved-alignment scalar LOCK CMPXCHG32/64 to existing opcode recipes; derive ZF from the observed old word and keep pointer exchanges typed | WK admission pending. Matched replay removes 615 CMPXCHG sites (72 word, 543 qword): 21 functions leave assembly, six core (including `_raw_spin_lock`, `__file_ref_put`, `nbcon_emit_next_record`); none re-enter | 55 host controls; previous compiler fails family codegen; 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission; deliberately misaligned 32/64-bit words rejected. Raw: `results/p-cmp-kop-20261009.tar.gz`, `results/p-cmp-kop-kvm-20261009.tar.gz` |
| Bind unproved-alignment LOCK XADD32 to the existing atomic32 fetch-add recipe; preserve source operands, old word and requested clobbers | WK admission pending. Matched replay removes 352 XADD32 sites: 172 functions leave assembly, 11 core (including `_raw_read_lock`, `rwsem_mark_wake`, `wake_up_q`); none re-enter | 54 host controls; previous compiler fails family codegen; 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission; deliberately misaligned 32/64-bit words rejected. Raw: `results/p-xadd32-kop-20261009.tar.gz`, `results/p-xadd32-kop-kvm-20261009.tar.gz` |
| Bind XADD32/64 register-width modifiers; use the existing LOCK XADD64 descriptor when IR alignment is unproved | WK admission pending. Matched replay removes all 139 XADD64 sites: 46 functions leave assembly, eight core (including `fput`, `up_read`, `up_write`); none re-enter. 55 sites use ordinary BPF atomics, 84 use the opcode descriptor | 53 host controls; previous compiler fails family codegen; 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission; deliberately misaligned word rejected. Raw: `results/p-xadd-kop-20261009.tar.gz`, `results/p-xadd-kop-kvm-20261009.tar.gz` |
| Decode all selected assembly rows together; bind caller registers and configured sections | {compiled}/{assembly['lifted']} lifted file bodies compile; {admitted} admit on this configured image. Totals, not a newly-admitted delta | Memory/register and SHA families: [p-module-writes-kvm-20261009.tar.gz record](../../archive/history/data/p-module-writes-kvm-20261009.tar.gz.md), [p-sha-alias-kvm-20261008.tar.gz record](../../archive/history/data/p-sha-alias-kvm-20261008.tar.gz.md); full rows in `{raw}` |

Core requirements: exception recovery, GS CPU-storage identity and P7/P8
task-stack context. Pointer-valued exchanges retain their types and source
alignment. SC owns trampolines and indirect calls. SHA-RORX/BLAKE AVX-512
exceed the unchanged BPF stack limit. All-eBPF boot/BusyBox remains untested.

Raw compiler failures, named stock verdicts, sources and image identities:
`{raw}`. MC-only audit: [p-fallback-audit-20261009.tar.gz record](../../archive/history/data/p-fallback-audit-20261009.tar.gz.md).
Family tests: [p-local-arithmetic-kvm-20261008.tar.gz record](../../archive/history/data/p-local-arithmetic-kvm-20261008.tar.gz.md),
[p-local-exchanges-kvm-20261008.tar.gz record](../../archive/history/data/p-local-exchanges-kvm-20261008.tar.gz.md),
[p-shuffle-final-kvm-20261008.tar.gz record](../../archive/history/data/p-shuffle-final-kvm-20261008.tar.gz.md),
[p-sha-alias-kvm-20261008.tar.gz record](../../archive/history/data/p-sha-alias-kvm-20261008.tar.gz.md). Canonical IR/BTF/images are referenced.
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
