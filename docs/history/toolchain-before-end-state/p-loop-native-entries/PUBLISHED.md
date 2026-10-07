# Resumable loops through published typed entries (2026-10-05)

The unified typed-export recipe runs the C++ admission-root producer before
loop splitting. Previously, its call into the typed entry counted as an
ordinary caller, so `p-loop-steps` excluded the source root. The pass now
recognizes the producer's context decoder and allows the existing private
continuation to return through it to L1.

The wrapper must discard the typed result, return constant zero, and have
one block with no stores, volatile/atomic loads or other calls. Argument
loads must address the unchanged context through constant offsets. Ordinary
callers of either entry still exclude checkpointing. The exported typed
entry guards completion and retains its source ABI; the admission root gains
the resumable marker. Only the typed entry receives the existing private
implementation marker, preserving component-linker ownership semantics.
No loop predicate, verifier budget or kernel interface changes.

## Verification

The actual C++ route-entry and publish-entry producers run in unified order.
**6,000 native differential cases pass** across void, unsigned and signed
returns, with zero/1/63/64/65/128/129/1,024 boundary counts and random inputs.
Both typed and published invocations preserve complete memory, once-only
preludes and exact continuation counts. Typed invocations also compare final
return values. Published invocations discard that value and return zero.
LLVM verification and direct BPF emission pass. Effectful/volatile wrappers,
ordinary callers of either boundary and ABI-owned byval storage remain
unchanged. Raw `results/p-loop-published-20261005/native-entry-final.log`.
The existing scalar, snapshot and affine-pointer differential passes another
**11,000 cases**; raw `native-steps.log`.

The new published-wrapper branch also runs in four-vCPU KVM through the
public context/u32 direct slot, using both actual C++ producers. A fixture-only
C++ tool selects the raw-tracepoint admission section **after** loop splitting;
it changes neither the generated wrapper nor its function type or instructions.
This is a context-entry test, not native C ABI substitution. The fixed source
stores observable loop state, checks its CPU every iteration, and is called
serially across four CPUs. It contains no canonical native addresses.

The unchanged source rejects at the stock jump-complexity limit (8,193 jumps,
163,876 processed instructions). The split program admits at **3,915** processed
instructions, including its typed subprogram, and completes **280 calls /
57,192 source iterations**. Complete memory, source preludes/completion, CPU,
public return zero, binding leases and stock invocation statistics match.
The checkpoint is 24 bytes. Guest exit is zero. Raw
`results/p-loop-published-20261005/kvm-published-final/` includes objects,
disassembly, lifted fixture IR and console output; the driver log records
actual producer reports. An initial control-test failure is retained under
`kvm-published/`: it only recognized instruction-budget/infinite-loop failures,
and was extended to recognize this observed stock jump-complexity rejection.
No stock limit or rejection is changed.

The existing direct-slot regression also passes: child/parent admit at
723/877, with 280 parent calls / 600 entries and 600 nested child calls /
1,200 entries. It retains exact values, same CPU and once-only effects,
leases and statistics. Raw `kvm-regression/console.log`. Both guests reuse
Linux 7.1.8 with the existing step scope, image SHA-256
`20bbd77d6db9d085d9060944b074376f7f731d5d05cb52be7ba647db2d3336cc`.
Neither fixture adds a BusyBox substitution.

## Cohort

The paired rebuild freezes the archived **1,031-root f696 cohort** from
M2's completed typed-export stock-load recipe (`46662a6d`). All C++ compiler
plugins are held fixed except the loop pass. The shared canonical table was
repinned during this work; the frozen list keeps this a like-for-like
comparison. No compiler input hash changed during the final build.

| Outcome | Before | After | Change |
| --- | ---: | ---: | ---: |
| Compiled | 784 | 784 | 0 |
| Stock admitted | 6 | 6 | 0 |
| Codegen failures | 205 | 205 | 0 |
| Entry failures | 40 | 40 | 0 |
| Lowering failures | 2 | 2 | 0 |
| Composed/running | Unmeasured | Unmeasured | Unmeasured |

There are no compiled gains, losses or stage changes. The previous published
recipe emitted no checkpoint marker; the new one checkpoints **20 roots**,
19 of which already compiled. `flush_tlb_func` retains its x86 codegen failure.
These are compiler readiness changes, not new admissions:

| Root | Checkpoint bytes | Compiled before / after |
| --- | ---: | --- |
| `___free_pages` | 4 | Yes / yes |
| `call_timer_fn` | 8 | Yes / yes |
| `deactivate_super` | 4 | Yes / yes |
| `down_read` | 16 | Yes / yes |
| `down_read_killable` | 16 | Yes / yes |
| `down_read_trylock` | 8 | Yes / yes |
| `flush_tlb_func` | 40 | No / no (codegen) |
| `folio_add_new_anon_rmap` | 40 | Yes / yes |
| `free_pid` | 4 | Yes / yes |
| `handle_edge_irq` | 1 | Yes / yes |
| `kernel_init_pages` | 8 | Yes / yes |
| `legitimize_links` | 4 | Yes / yes |
| `mutex_trylock` | 24 | Yes / yes |
| `prep_compound_page` | 8 | Yes / yes |
| `set_dumpable` | 8 | Yes / yes |
| `terminate_walk` | 4 | Yes / yes |
| `tick_handle_periodic` | 16 | Yes / yes |
| `tlb_remove_table_rcu` | 4 | Yes / yes |
| `try_release_thread_stack_to_cache` | 16 | Yes / yes |
| `wait_for_space` | 1 | Yes / yes |

**761 emitted objects** are byte-identical to the actual objects copied into
M2's completed stock guest; their existing outcomes are cited. All **23
changed objects** are reloaded before/after in a paired four-vCPU KVM guest
against the original matching f696 image, SHA-256
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`.
All 46 loads reject. The six previous admissions are in the unchanged group,
so the admitted delta is **zero**. This is a changed-object reload plus cited
unchanged outcomes, not a new full-cohort guest. No cohort object is executed
or published. After `F_GUEST_END`, only the completed owned QEMU is terminated
to handle the pinned image's non-exiting poweroff; the recorded host status is
zero. The earlier parser failures and aborted input/marker preparation runs
are preserved separately from the final measurement.

Raw `results/p-loop-published-20261005/` contains `pinned-cohort.tsv`,
`compiler-config.json`, `input-hashes.json`, `cohort/{build.tsv,summary.json}`,
`checkpointed.json`, `object-comparison.json`, `comparison.json` and
`stock-changed/{comparison.json,guest.log,guest-wire.log}`. Completed verbose
LLVM failures are compressed without losing their contents; paths and sizes
are recorded in `compressed-logs.json`.

The current de109 pin has **1,015 roots**, with a compatibility reload of
**773 joined old objects / 6 admitted**, and 242 pending builds. Its fresh
matching-image compiler round is R's next measurement. This archived f696
comparison supplies no gain for that newer cohort, and its composed count
also remains unmeasured. Latest checkpoint:
`results/m2-repin-de109-20261005/report` (`c3cbc63f3aec`).

No deleted Python product generator is used; orchestration only invokes
C++ producers. One reused kernel build serves the fixture. Images and large
IR remain outside results. Zero new BusyBox substitutions from the fixture.
