# VMA page-protection component under BusyBox

The runtime now loads and switches the original Linux `vma_set_page_prot`
and `vma_wants_writenotify` together with their closed helper
`vma_fs_can_writeback`. These roots are reached during BusyBox's mmap work
and both admit in WK's completed open-boundary table. The setter owns live
`vm_area_struct.vm_page_prot`; its predicate traverses the operations table,
file, mapping, inode, superblock and backing-device state. Keeping its helper
in the same object closes the calls without a new native import or KOperation.

This is a private typed component entry exercised alongside BusyBox. Linux's
live mmap calls still execute in the native L1 kernel. The measurement adds
two original BusyBox functions to the private runtime cohort; the helper is
included for closure and receives no additional BusyBox coverage credit.
Current-checker private originals rise from eight to ten, historical private
originals from 24 to 26; sixteen historical originals await current-checker
recheck. **Live Linux routes replaced remain zero.** This does not establish
80% replacement of BusyBox's execution paths.

## Inputs and actual execution

The selected source modules and both reference WK rows are retained in
`results/rt-protection-selection-20261014-02/`. Reference verdicts come from
WK's completed `20261014T093522Z` BusyBox measurement (1012 functions), whose
prepared module was retired. Actual selected source comes from the available
`20261014T112157Z/prepared/linked.bc`; selected original native bodies come
from canonical `20261006-2d3e88d9f/linked-ir.bc`. Both are read in place and
only the selected modules are retained. A fresh load here checks the actual
objects; this is not a same-input causal WK compiler comparison. The
[selection CSV](protection-group-selection.csv) retains reference row IDs and
hashes separately from the [actual context](protection-group-context.csv).

Final raw execution is `results/rt-protection-group-20261014-03/`:
compressed logs, full histories, verifier output, emitted objects, selected
inputs and a compressed work archive containing actual tools and generated
source. Each guest has four vCPUs and 1 GiB RAM. The L1 image is Linux 7.1.8,
`.build/wk-typed-store-20261014T092314Z/image/arch/x86/boot/bzImage`, SHA256
`2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`.
It includes the generic 215e4ffe8 argument-checking correction. The actual
LLVM 18.1.3 component and C-runtime compiler recipes are restored independently
from `rt-dentry-selection-20261014-01` and
`rt-vm-registered-direct-20261013-02`; the context CSV records their identities.
No verifier rule or budget changes, image copy, whole-image batch, new native
registration or new KOperation is used.

`run_protection.py` orchestrates C++ LLVM component selection, source-prototype
and physical-ABI checks, ordinary lowering, BTF contracts and ELF preparation.
Each version is a separate BPF object containing the two originals and their
closed helper. Calls are direct subprogram calls. Version2 uses the existing
O3 preparation; the original function bodies are never rewritten in Python.
The C fixture sets up the owned graph and observes calls; it does not implement
the Linux algorithms. The C++ libbpf controller is test transport. Loading,
entry registration, drain, ledger rollback, publication and removal use the
existing product C runtime compiled to eBPF. The native arm runs the original
Linux bodies and corresponding native control code in a different guest; it
also load-checks the prepared BPF objects, without using them for source
execution. The compiled arm has no native source fallback.

Linux's actual 16-entry `protection_map`, all-ones `__supported_pte_mask` and
zero `noop_backing_dev_info` definitions survive selection. The independent
extractor checks both original source modules' initializers. No declarations
are replaced by fabricated zero definitions. The four mutable sections
(owned 3328 bytes, hold 24 bytes, mask 8 bytes and noop 808 bytes) retain their map
IDs and extents across all nine loads. The constant protection table remains
in the object. These are retained initializer values, not a claim that the
fixture reproduces full-kernel CPU initialization of every protection bit.

## Differential result

Both separate guests complete with identical full histories:

| Observation | Native | Compiled eBPF |
| --- | ---: | ---: |
| Loads / closes / publications (including initial) | 9 / 9 / 9 | 9 / 9 / 9 |
| Requests / direct original calls | 144 / 432 | 144 / 432 |
| Held calls / switches / publication rollbacks | 8 / 8 / 8 | 8 / 8 / 8 |
| Expected refusals / failures | 49 / 0 | 49 / 0 |
| Flags patterns / mapping cases | 32 / 5 | 32 / 5 |
| Protection changes / positive direct predicates / positive nested decisions | 41 / 3 / 3 | 41 / 3 / 3 |

All 19 comparisons pass. BusyBox completes all 128 file-workload rounds per
guest; its native kernel trace contains 5,696 / 5,619 predicate events. Those
events establish workload reach in native Linux, not compiled routing.

`extract_protection.py` independently computes the protection-table lookup,
preserved PTE bits, protection-key bits, shared/write tests, mapping exclusions
and writeback result. It reconstructs every normalized owned byte, including
zero padding, NULL callback cells, all six object references, held partial
progress and every completed call. Pointer normalization converts only exact
addresses of the owned objects to offsets; unknown values remain an invalid
sentinel rather than being dereferenced. Twenty-seven C/C++ size/offset facts
agree with emitted BTF; the anonymous flags union also uses the BTF-generated
source offset. The [differential checks](protection-group-differential.csv),
[decoded states](protection-group-states.csv), complete cases and ownership
CSVs retain the evidence. Every committed CSV is at most 1 MB.

For each held call, the first predicate has actually returned and the setter
has not started. The compiled runtime closes admission and refuses drain,
publication, code release and another entry while that call remains in flight.
After actual return, a deliberate conflict in the second registration forces
the first registration's inverse. Complete registry and owned state match the
pre-publication state. A fresh drain and publication rebind both entries in
one epoch; the next call completes in the new version using the same state.
Final removal applies the registration inverses and leaves no owned registry
cells. These are runtime entry registrations; the Linux functions do not
register timers or work items. Source callback/work/timer inventory and live
Linux entry integration remain open.

The direct predicates cover true and false returns. All final predicates are
false after the setter has dealt with write notification, as expected for
these callback-free cases. The operations pointer is both NULL and an owned
zero-callback table. **Non-NULL `page_mkwrite`/`pfn_mkwrite` callbacks are not
covered**: no fabricated function address or unchecked function value is used.
This configuration compiles out soft-dirty/userfault conditions from the
selected original predicate; no coverage of absent source branches is claimed.

The unchanged compiled runtime's executable sections equal the preceding
admitted signal code-only runtime. Its fresh verifier load still processes 4990
instructions. The two original roots are checked independently as global
functions; the helper implementation is checked in its callers' context.
Component versions consume 1,207 / 1,230 processed instructions under the
unchanged 1,000,000 limit, with 610 / 608 translated slots and 12 function
records. The two roots receive independent checked-prototype receipts in
every load. [Verifier CSV](protection-group-verifier.csv) and
[program records](protection-group-programs.csv) retain all nine loads per
guest, including distinct program IDs and one persistent owned map ID.

## Timing and remaining work

| Transport observation | Native median | Compiled median |
| --- | ---: | ---: |
| Prepare/load next object | 39.735 ms | 30.554 ms |
| Successful publication | 1.500 µs | 7.160 µs |
| Closed interval including held return, failed publication and retry | 679.536 µs | 477.478 µs |
| Retire old program reference | 78.902 µs | 91.398 µs |
| Ordinary three-call request | 2.050 µs | 3.345 µs |

Each switch statistic has eight samples; ordinary requests have 128. Compiled
ordinary transport ranges from 1.270 to 876.563 µs, so load and scheduling
variation are substantial. [Timings](protection-group-timings.csv) and per-mode
ordinary/switch CSVs retain ranges and every observation.

These observations include test transport, controller scheduling, map reads
and the deliberate failed publication/retry. Preparation includes verifier
loading before admission closes. Ordinary samples time the three-call fixture
request, rather than isolating runtime cost; entry reservation/release are
outside that interval. Neither zero overhead nor a native speedup follows.
The source call path contains direct calls and no binding lookup. Full-context
quiescent-state discovery and automatic Linux entry routing remain open.

## Failed and diagnostic attempts

[Attempts](protection-group-attempts.csv) retain all five raw roots:

- `results/rt-protection-selection-20261014-01/`: selecting only the two roots
  leaves `vma_fs_can_writeback` as an unresolved import. No guest execution.
  The next selection includes all three original members and retains globals.
- `results/rt-protection-selection-20261014-02/`: closed selection and header
  probe; a host C check rejects assigning an integer to `vma_flags_t`.
  The fixture uses its real `__vma_flags[0]` word. This does not change the
  original const `vm_flags` source declaration or function write contracts.
- `results/rt-protection-group-20261014-01/`: a stale copied fixture type list
  requests a nonexistent `protection_struct`; host header generation refuses
  before any guest. The final runner names all seven actual source records.
- `results/rt-protection-group-20261014-02/`: separate KVM histories match 144
  requests and all switching/rollback controls. The independent model covers
  three positive nested write-notify decisions, but all direct predicate
  returns are false. This coverage gap leads to valid original-table seeds
  in addition to arbitrary-bit seeds. The initial failed fixture declaration
  and corrected source are both retained; the corrected C was captured before
  the runner compiled its entries. A reporting assertion initially expected
  an independent receipt for the private helper; the actual log verifies it
  in caller context, so the report requires the two real global-root receipts.
- `results/rt-protection-group-20261014-03/`: final separate pair, including
  both direct predicate results and complete independent reconstruction.

No old failure or bounded fixture result is a proof of whole-kernel safety.
The group's layout migration, all live users/aliases/locks, source effects,
physical reclamation and general runtime self-replacement remain open.

Reproduce with retained selected inputs, without restoring canonical images:

```sh
python3 archive/experiments/rt-component-runtime/run_protection.py --out results/NEW-PROTECTION
python3 archive/experiments/rt-component-runtime/extract_protection.py --run results/NEW-PROTECTION
```
