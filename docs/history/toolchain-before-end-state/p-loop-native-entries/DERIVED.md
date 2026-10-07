# Trip counts beyond numeric iterators (2026-10-05)

Knowing a ScalarEvolution trip count previously excluded a loop from
`p-loop-steps`, even when `p-loop-iterators` could not represent its span.
Input-sized and large finite loops were therefore left without either
transformation. The C++ passes now share the numeric iterator's existing
span test. A known trip count only excludes checkpointing when that test
succeeds; otherwise the existing 64-iteration resumable split applies.
The source exit predicate remains intact. No trip count is truncated and no
verifier or constructor limit is increased.

## Kernel roots

LLVM API inventory finds 25 single, non-nested roots with a known exact
backedge count; ten exceed the numeric iterator's representable span.
Paired builds of those ten with the original native-entry diagnostic recipe
newly checkpoint four roots:

| Root | Checkpoint bytes | Compiled before / after |
| --- | ---: | --- |
| `___free_pages` | 4 | Yes / yes |
| `folio_add_new_anon_rmap` | 40 | Yes / yes |
| `kernel_init_pages` | 8 | Yes / yes |
| `prep_compound_page` | 8 | Yes / yes |

The remaining six retain other checkpoint preflight exclusions; all ten
already compile in this diagnostic. This is **zero newly compiled roots**,
not four admissions. Raw `results/p-loop-derived-20261005/` contains
`inventory.tsv`, `selected-{before,after}/` and `selected-comparison.json`.

## Verification

**11,000 native differential cases pass**, including 2,000 new input-sized
and large-bound cases. These exercise zero iterations, 1, 63, 64, 65, 128,
129 and 1,024, plus random inputs. Entire outputs, input counters, continuation
counts and the once-only prelude/postlude match the original C. The large-bound
fixture starts near its endpoint; these comparisons do not execute every
possible large trip count. Both new fixtures have a known ScalarEvolution
backedge count and are left unchanged by the previous plugin. LLVM verification
and direct BPF emission pass. Existing loaded-pointer/nested/oversized-frame
exclusions pass. Raw `native-final.log` and `{dynamic,wide}-{scev,before,after}.log`.

The numeric-iterator regression also passes **11,000 native cases** and
retains its oversized-span exclusion. Raw `iterators.log`.

Four-vCPU KVM reuses the existing Linux 7.1.8 step-scope image, SHA-256
`20bbd77d6db9d085d9060944b074376f7f731d5d05cb52be7ba647db2d3336cc`.
The original input-sized parent loop rejects at **1,000,001 processed
instructions**, against the unchanged 1,000,000 limit. Stepped child / parent
admit at **723 / 877**. **280 parent calls / 600 entries** and **600 nested
child calls / 1,200 entries** preserve final values, same-CPU execution,
once-only prelude/completion, one binding lease and one stock statistic per
logical invocation. The parent checkpoints 24 bytes, including its original
limit; the child checkpoints 16. Guest exit is zero. Raw
`kvm-paired/{console.log,qemu-exit.txt}` and `kvm-paired-driver.log`.
These fixtures contribute **zero BusyBox substitutions**.

An initial fixture compilation eliminated an effect-free sum loop into an
unsupported `__multi3` expression. Its failure remains in `kvm-driver.log`.
The final fixed source fixture writes its intermediate result each iteration,
so the test measures an observable loop. No product rewrite hides that failure.
The earlier passing scalar-control variant remains under `kvm-final/`.

## Cohort measurement

The frozen authority-cut comparison rebuilds all 1,031 roots: **13 to 13
compiled (+0)**, with 843 extraction, 168 entry and seven codegen failures.
All 13 emitted objects are byte-identical to the preceding pointer landing.
Its paired, matching-image stock result **5 to 5 admitted (+0)** is cited
from `results/p-loop-pointers-20261005/stock/comparison.json`; no new cohort
stock guest is claimed. Composed execution remains unmeasured. Raw
`canonical/{build.tsv,summary.json}`, `comparison.json`, `object-comparison.json`.

The newer R typed-export cohort is also rebuilt with only the loop plugin
changed, against M2's completed `46662a6d` recipe:

| Typed-export outcome | Before | After | Change |
| --- | ---: | ---: | ---: |
| Compiled | 784 | 784 | 0 |
| Stock admitted | 6 | 6 | 0 |
| Codegen failures | 205 | 205 | 0 |
| Entry failures | 40 | 40 | 0 |
| Lowering failures | 2 | 2 | 0 |
| Composed/running | Unmeasured | Unmeasured | Unmeasured |

There are no compiled gains, losses or stage changes. **779 of 784 objects**
are byte-identical to the actual objects copied into M2's completed stock
guest, so their existing verdicts are cited from
`results/m2-unified-typed-load-20261005/`. The five differing objects are
`complete_walk`, `serial8250_default_handle_irq`,
`serial8250_handle_irq_locked`, `serial8250_modem_status` and
`serial8250_start_tx`. They are reloaded in a paired four-vCPU KVM guest
using the matching original f696 image, SHA-256
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`.
All ten before/after loads reject on missing `bpf_ebpfos_component_fault`.
The admitted delta is therefore **zero**; no new full-cohort guest or
execution is claimed. Guest measurement reaches `F_GUEST_END`; host SIGTERM
after completion handles the pinned image's non-exiting poweroff.

Raw `typed-export/{build.tsv,summary.json}`, `typed-export-comparison.json`,
`typed-export-object-comparison.json`, `stock-changed/{comparison.json,guest.log}`
and `stock-changed-host-exit.txt` retain the measurements. Verbose completed
LLVM failures are compressed without deletion of their contents; paths are
listed in `compressed-logs.json`. This recipe differs from the scalar
authority-recut diagnostic. Host opens are not admissions.
No deleted Python generator is used. Kernel/build images are reused and
large IR and image outputs stay outside results.

Next: propagation through the producer's published context wrapper, which
currently counts as an ordinary caller of the typed entry. The conservative
caller check intentionally excludes such chains until their continuation
semantics are handled. A fixed fixture through the real C++ route-entry and
publish-entry producers checkpoints 24 bytes before publication, and remains
unchanged afterward. This is a host diagnostic, not a guest result; raw
`published-{entry,published}-loops.log` and producer logs retain that evidence.
Remaining x86 stops in the typed-export cohort must
be ranked from that cohort rather than the older seven-root scalar cut.
