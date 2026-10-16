# Check the word address of an atomic instruction

## Question

Can a bounds check admit the scheduler's lowered atomic bit update when the
complete real Linux global contains one64-bit word? The earlier word check
covered ordinary loads/stores and deliberately excluded atomic consumers.

## Setup

Inspect all778 compiled source units among WK062409Z's827 scheduler originals,
frozen compiler `fab7fa73a`, LLVM18.1.3/BPFv4 and image `4523b5a21be1`.
[The C++ pass](check.cpp) matches a dynamic64-bit word GEP at byte0 of a real
`.ksyms` allocation of exactly8 bytes, consumed only by64-bit LLVM atomics or
existing lowered instruction operands whose descriptor declares an eight-byte
write. At each actual operation, test `word_index != 0`; on success use the
constant-zero address. Keep the original operation, bit selection, ordering,
width, source writer rows and storage. No copied word, saved state or resume.

The diagnostic failure policy returns -ERANGE bits from a32–64-bit integer
interface outside callback reachability, otherwise uses the image's existing
terminal UD2 operation. Neither integer width nor this check establishes error
propagation, cleanup or Linux equivalence on a taken failure path.

## Result

**272/827 named original bodies admit, versus271 on the same WK checkpoint:
one gain,0 losses.** The new body is `dirty_sched_domain_sysctl`. Compilation
remains778;348 bodies reject,158 are not reached and49 do not compile.
All778 units are inspected; five change and affect ten linked root programs.
All ten get fresh ordinary KVM loads. Six retain unavailable native bindings,
three reject earlier pointer stores, one complete program admits. Old evidence
is discarded for every affected program; unchanged complete programs retain
their original named witnesses. [Counts](counts.csv), [all827](functions.csv),
[sites](sites.csv), [fresh attempts](new-loads.csv).

Nine [host controls](host-controls.csv) pass, including missing write-footprint,
private/larger storage, escaping/nonzero addresses, constant indices, repeat
stability and preservation of an LLVM atomic's operation/order/scope/alignment.

The same-image timing fixture performs an atomic fetch-OR on the actual
`sd_sysctl_cpus` word. It compares the new in-function bound with an existing
checked `arg:max:63` caller contract. The compiler grants the two fixture
writers only the original exact eight-byte source write. Each timed window
contains128 calls; all returned old-word sums and full final words match the
independent model. This prices the check around a fetch-OR, not the source
BTS instruction or the complete scheduler/native function.

**1,134 windows /145,152 timed calls** pass across three loaded copies, with
six executed out-of-range controls preserving the entire word and three
invalid `arg:max:63` callers refused. There are24 successful two-function
program loads. Paired median additions for bits0/31/63 are0/0.078/0.078ns,
per-copy medians0–0.156ns, paired p95 at most0.156ns. The loaded worker grows
11→12 BPF slots and81→87 JIT bytes. This small net difference includes removed
variable-address work and is close to the window resolution; it is not a
claim of a free comparison. [Timing](cost-summary.csv), [samples](cost-samples.csv),
[code extents](cost-code.csv), [loads](cost-loads.csv).

## What it teaches

An access-check pass must inspect lowered atomic address operands as well as
ordinary load/store operands. Check before the operation and make the normal
address constant without expanding or weakening the atomic instruction.

Adding an error result after whole-function optimization can leave callers
using the old constant return. An executed negative caught that fixture bug;
the successful diagnostic retains a dynamic old-word result. The production
pass needs an earlier insertion point or an error mechanism already represented
in callers. The original void scheduler body remains load-only here.

[Short analysis and U/V/P/WK handoff](analysis.md). No scheduler source execution,
BusyBox non-failure, replacement, verifier/JIT/limit change or whole-image run.
The retained image's historical2048 subprogram cap differs from upstream256;
new objects do not require it. Raw:
`results/proto-sched-atomic-word-checks-20261016-01/`.

Run `run.py --out results/<fresh> --stage` with `build`, `shape`, `prepare`,
`load`; run `host-controls.py --raw`, `cost.py --out`, then `report.py --raw`.
Canonical IR/BTF/images and the WK source archive are read in place. The
optional `--arm all-checks` combines the three earlier guard rules with this
new one on the same source archive; its result is reported separately when
complete, never added to the older compiler's counts.
