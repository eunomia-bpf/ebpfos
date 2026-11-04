# Per-process policy on ordinary file mappings, 2026-10-16

Two BusyBox process groups now use different verified split policies on real
Linux file-backed VMAs, while sharing the same backing files and page cache.
The diagnostic binds the process-selected function pointer once, after mmap,
into a copy of Linux's `generic_file_vm_ops`. It preserves `vm_file`, private
data, and all original fault callbacks. Linux's unmodified `__split_vma` calls
the selected policy directly through its existing operations slot.

Separate native and compiled four-CPU/2-GB KVM guests each pass:

| Observation | Per guest |
|---|---:|
| New/older private-mapping policy checks across five evolution/rollback phases | 360 / 10 |
| Shared-mapping policy checks by final child owners | 2 |
| Fork children writing private COW pages; parent and backing file unchanged | 20 / 81,920 written bytes |
| Shared-page alias bytes checked across both groups and five phases | 122,880 |
| Final backing-file bytes checked | 24,576 |
| Binding error controls | 6 |
| Earlier diagnostic-object policy regression checks | 630 |

The shared mapping in each group retains its original policy while the
process selects later versions. Both mappings address the same 12,288-byte
regular file. Pipe barriers order writes and observations; final ordinary
file reads confirm shared writes and absence of private COW writes. Source
programs and table handles close before the last-owner checks. The two file
policy graphs remain alive with mappings alone, then child mappings alone,
and disappear after the last unmap. VMA open/close references hold the view;
split/fork share that owner. The close callback also prevents VMA merging.

One live compiled RT manager keeps the actual `special_mapping_split` entry
linked throughout all three workloads. Entry jump-target readbacks, switch,
restore, and close pass. Its publisher handles sixteen requests: six tables
publish and ten refuse; entry/publisher roots verify at 176/21 processed
instructions. Policies reuse the original Linux constant-denial body and an
intentional allow variant, freshly verified at 6/8 instructions with two
functions each. Neither policy's VMA pointer is dereferenced. The callback
has no native fallback; shared page-cache and COW algorithms remain native
Linux in this diagnostic.

Compiled per-call batch medians are **2.344 ns deny / 2.451 ns allow**; native
medians are **1.523 / 2.422 ns**. Each uses 1,024 windows of 1,024 calls with a
real bound VMA. VMA lookup/locking precedes the timed callback loop. These are
window averages including loop overhead, not single-call tails or isolated
instruction prices. The retained 71-byte prefix of `__split_vma`, through its
indirect policy call and return-value branch, is byte-identical to the prior
image. Binding adds zero per-call version-selection instructions; the stock
JIT's function prologue remains. This is not a zero-cycle-overhead or speedup
claim. [Costs](../../archive/experiments/pp-process-versions/file-data/costs.csv), [caller comparison](../../archive/experiments/pp-process-versions/file-data/call-path.csv).

Anonymous mappings use a null operations pointer as their classification;
shmem also relies on operations-table identity. Both refuse this attachment,
as do partial VMAs, an already bound VMA, and missing/unrelated view handles.
The guest mounts ordinary ramfs for files using the generic operations table.
This extends the earlier vmalloc-backed carrier to real file faults and COW;
it does not implement general anonymous-memory, filesystem-specific operations,
shared scheduler policy, or arbitrary per-process direct calls. The native C
attachment owner remains experimental; only RT publication and the selected
policy functions execute as verified eBPF here.

Final raw execution: `results/pp-file-views-20261016-02/`; the earlier paired
`-01/` passes but overwrites its earlier cohort's verifier/JIT filenames.
The final run retains those outputs separately. Native image raw:
`results/pp-file-image-20261016-{01,02}/`. Attempt 01 fails before boot when a
new header-local `mmap_write_unlock` duplicates an existing registered name;
namespacing the diagnostic's private instance fixes the link. No registration
is dropped. The image appends only the view-service and diagnostic C objects
to the retained native RT aggregate, with normal Linux linking/BTF generation.
No eBPF whole-image batch, kernel source change, or budget change is made.

Both guests identify Linux 7.1.8 #6 / Clang-LLD 18.1.3, CONFIG_NET=n, with the
retained pair-entry API and historical 2,048-subprogram cap. Small policy graphs
do not establish pristine upstream-budget admission. Exact new image, native
objects, tool snapshot, disassembly, policy objects, verifier output, commands,
guest output and host compiler versions are compressed under the cited roots.
The unchanged matching SDK is retained at
`results/pp-rt-image-20261016-04/native-sdk.tar.gz`.
[Outcomes](../../archive/experiments/pp-process-versions/file-data/outcomes.csv), [phases](../../archive/experiments/pp-process-versions/file-data/phases.csv),
[COW](../../archive/experiments/pp-process-versions/file-data/cow.csv), [sharing](../../archive/experiments/pp-process-versions/file-data/sharing.csv),
[lifetime](../../archive/experiments/pp-process-versions/file-data/lifetime.csv), [refusals](../../archive/experiments/pp-process-versions/file-data/refusals.csv),
[RT journal](../../archive/experiments/pp-process-versions/file-data/rt-integration.csv), [requests](../../archive/experiments/pp-process-versions/file-data/requests.csv)
and [attempts](../../archive/experiments/pp-process-versions/file-data/attempts.csv) are reproduced by `file_report.py`.

After evidence commit `c2ef8505e` reached origin/main, the owned build tree was
removed with no live cwd/file/mapping references. The
[retirement extract](../../archive/experiments/pp-process-versions/file-data/build-retirement.csv) records 504,147,968
allocated bytes of removed outputs. Exact image/raw evidence and borrowed
inputs remain; there are no `.build/pp-*` trees. Raw retirement record:
`results/pp-file-views-20261016-02/build-retirement.json.gz`.
