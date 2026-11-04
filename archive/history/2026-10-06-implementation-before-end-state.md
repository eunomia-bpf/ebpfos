# Implementation TODO

The one current TODO. Architecture: [`design.md`](design.md). Abandoned paths:
[`history/2026-10-01-abandoned-paths.md`](history/2026-10-01-abandoned-paths.md).
Raw evidence goes under `results/<run>/` (untracked).

## Goal

Fully automatic compilation of existing kernel code into eBPF components that
run on the stock verifier and take over live objects. Main metric: of the
kernel functions a BusyBox run executes (one canonical matching-image set,
`experiments/m2-busybox-set/STATUS.md`), how many run composed in KVM in
place of their native version with output identical to native. Compiled and
verifier-admitted counts are supporting numbers. Each function is its own
unit: callees that exist natively are imports (compiled export when
available, otherwise a counted native call), so progress accumulates per
function instead of per call tree. Canonical inputs live on the PVC, never
under `/tmp`. Admission comes from static proof by the stock verifier: type
information our lowering loses is carried or recovered from BTF. Runtime
checks are not a main path; any runtime-checked fallback is explicit, counted
apart from verified functions, and falls back to native on failure instead of
returning substitute values.

## Current numbers (2026-10-04)

- V's fresh pinned-image reload (2026-10-05, compiler form integration
  `81e40e4b`): **891 compiled / 221 admitted programs**, zero verdict changes
  against the normalized source-audited selection; 222 previously included
  an empty object. First rejection classes **(a)/(b)/(c) 101/56/513**.
  All 30 targeted invalid-form retries now emit valid forms, but admit zero;
  BTF-typed entries for all 101 (a) rows compile 100 and admit zero. No
  composed gain. Raw `results/v-type-lowering-20261004/`; details and current
  terminal table in `experiments/v-verifier/STATUS.md`.
- Per-function cut (U, `0679b774`) on the re-pinned 1,031-function cohort
  (`/workspaces/canonical/20261004-f696333e3/`): 855 compile to BPF and 140
  pass the stock verifier, versus 265 / 95 when each unit carries its whole
  call closure. The wall is now admission: 324 native imports are not
  registered kfuncs, 369 pointer-type, 178 libbpf-open, 63 invalid-access
  first failures (`experiments/u-imports/CLOSURE-CUT.md`).
- The new canonical matching-image set has 1,031 BusyBox-executed functions
  and 109,968 calls, all exact-joined to the linked IR from Linux `f696333e3`.
  Its image, IR, map and BTF are pinned under
  `/workspaces/canonical/20261004-f696333e3/`. The ordinary standard closure
  phase compiled **265/1,031** and admitted **95/1,031** on the stock verifier;
  the selected external-BTF retry added six admissions. The completed standard
  closure baseline is **265 compiled / 101 admitted** across four four-vCPU
  KVM batches (`experiments/m2-busybox-set/STATUS.md`).
- The previous 999-function cohort compiled 260 to BPF and admitted 101 on
  the stock verifier in the standard pipeline (`c7172f31`). Lane I's separate
  typed-dispatch pipeline compiled 276 and admitted 109 (`677feac1`). These
  counts are not comparable with the new image and function set; no composed
  function gain was claimed from either admission census.
- On the previous cohort, U's guest-feature-aware section pass gained one verifier admission over the
  comparable section-off round (260/101 versus 260/100). Later P/U/Q rounds
  through `c7172f31` remain 260/101; P changed five first-failure classes
  without changing codegen or admission.
- Composed run (R, `73047ba6`): 22 verified providers substituted in a 4-vCPU
  KVM BusyBox run; 20 received calls, 399 compiled calls, zero fallbacks,
  output identical to native (`runtime/composed-canonical.md`). Per-call cost
  (S): native 2.45 ns, redirected 211 ns, linked 13.75 ns; BusyBox 6.553 ms
  native vs 6.777 ms with 19 providers composed.
- Pipe-write call path (`experiments/m2-busybox-set/slice.md`): 4/16
  compiled, 3/16 verified.
- Previous-cohort standard-driver residue: 671 stop at `unmapped_x86_operation`; 159 compile but are
  unadmitted (75 `unresolved_external_btf`, 34 pointer type, 31 invalid
  access, 12 unknown opcode, and seven other first failures).

- LK (`74dd5061`): source-IR component linker and contract/dependency planner;
  four-vCPU KVM verifies three synthetic global members once each in one
  carrier and binds one stock freplace export into two importers. The pinned
  two-member cohort probe compiles 2/2 but admits 0/2 versus the per-function
  2/2 baseline: global CPU arguments expose a real CPU-mask bounds rejection.
  Stock freplace refuses extension-to-extension attachment and link update;
  arbitrary dynamic graphs and epoch-safe relinking are not implemented.
  No linked BusyBox composed gain is claimed
  ([report](../experiments/lk-component-linker/STATUS.md)).

## Current phase: design before rollout (2026-10-06)

Status at the switch: 1,020-function cohort, about 840 compile to BPF, 26 pass
the stock verifier, 23 run in place with identical output; 813 stop at load.
The load failures are kernel idioms the verifier cannot follow (locks taken and
released across functions, allocation with ownership moving into kernel
structures, lists and container-of, per-CPU and RCU pointers, user copies,
tagged pointers, unbounded loops, writes to kernel fields), not scattered
compiler bugs. A function passes only when every idiom it uses is handled, so
fixing failures by error message moved the count by one or two per day. The
broad per-message rollout is stopped. Three steps, in order:

1. **Idiom census (measurement only).** For every cohort function, the idioms
   it uses, detected from LLVM IR by a C++ pass; per idiom, the functions that
   use it; and for each idiom set S, how many functions would pass if S were
   handled (functions whose blocking idioms all lie in S). This ranks the
   design work by predicted payoff.
2. **Idiom designs, each proven before rollout.** For each top idiom, a
   written mapping onto a form the stock verifier already understands
   (paired operations tracked as references for locks, owned objects and
   ownership transfer for allocation, typed casts and iterators for lists and
   container-of, the verifier's per-CPU and RCU pointer kinds, user-copy
   operations with fault results), what L1 provides versus the compiler, and
   why it is sound; then proof on two or three real cohort functions in KVM
   with the stock verifier. No rollout until the design passes its pilots.
3. **One complete component first.** After the designs, a small whole
   component (eventfd) runs entirely as eBPF in place under a stress workload
   with identical behavior, before breadth resumes. Idioms with no sound
   mapping stay native, counted, and are reported.

## First: cut closures at native callees

`split.cpp` puts each root's whole same-LTO-unit direct-call closure into its
unit, so one unlowered form anywhere in the closure stops the root. In
`results/m2-canonical-fullfeatures-20261003` on the previous cohort, of 671 roots stopped at
`unmapped_x86_operation` only 53 have the form in their own body; 618 are
blocked only by a callee. A few hub callees block most roots: `prb_reserve`
245 (64-bit cmpxchg), `switch_mm_irqs_off` 112, `___d_drop` 63, the two TLB
flush functions 62, `extract_entropy` 17, `refill_sheaf` 15, `__d_lookup` 12.
Two fixes run together: U makes each function its own unit, importing a callee
that exists natively as its compiled export or a counted native call (`D_L`);
P and Q rank lowering work by roots unblocked, hub callees first.

## Current plan: lift inline assembly generically

Lowering matched whole asm template strings, one rule per text such as
`movl %gs:$1, $0`. The image has thousands of templates over a small
instruction vocabulary, so each rule moved 0-3 functions. The canonical
minimal image has `CONFIG_JUMP_LABEL=n` and `CONFIG_BUG=n`; its section sites
are `.smp_locks` 5,892, `.discard.*` 2,406, `.altinstructions` 1,693 and
`__ex_table` 926 (the static-key 824 / WARN-BUG 772 counts in the frontier
report came from the 2026-10-01 default-config baseline). Replacement, in
pass order:

1. Section-convention pass (U), from the entry layouts in the pinned kernel
   headers: `.smp_locks` and `.discard.*` are dropped; `.altinstructions`
   selects the variant for the target CPU's feature bits; `__ex_table` becomes
   a fault-tolerant access plus a fixup branch; for fuller configs,
   `__jump_table` reads the key and branches and `__bug_table` becomes a warn
   call or a trap. Static calls (63 of 73 missing-BTF first failures in an
   earlier snapshot) are
   indirect calls through their key and belong to lane I.
2. Instruction lifter (P): each template is parsed with LLVM's X86 MC parser
   and translated per opcode into IR; LOCK read-modify-write becomes atomics,
   `%gs:` operands per-CPU base plus offset, fences ordered atomics. Opcodes
   with no eBPF meaning become one KOperation per opcode. Exact-text rules
   are retired once the lifter reproduces them.
3. The residue is reported per opcode or convention, not per template.

## Lanes

| Lane | Model | Work | Oracle |
|---|---|---|---|
| M2 | assistant (assistant model) | Idiom census (phase step 1) | Per-function idiom sets, per-idiom counts, predicted functions passing per idiom set |
| U | assistant (assistant model) | Effect idiom designs and pilots: locking (including interrupt state), allocation and ownership transfer, reference counts | Design notes plus two or three real functions per idiom admitted by the stock verifier in KVM |
| V | assistant (assistant model) | Type idiom designs and pilots: lists and container-of, per-CPU and RCU pointers, user copies, tagged pointers | Design notes plus two or three real functions per idiom admitted by the stock verifier in KVM |
| P, Q, I, R, S, M3, LK | — | Stopped for the design phase (their last results are recorded in STATUS files) | — |
| contributor duty | contributor (cluster `ebpfos-supervisor`, local-large with local-small subagents only, no assistant) | Differential tests of what the C++ pipeline produces: lifted instructions against native execution, and composed BusyBox output against native. The Python package generators (`tools/componentizer/package/*.py` and the other 81 removed in `bf36c005`) are gone by design; never restore or call them; package differentials resume when the C++ pipeline emits packages | Mismatches reported as defects with the failing input |

Done: K (kernel delta reduced to L1, `554d10e`), E2 (ownership analysis),
G (BTF-generated state migration), first KOperation (`xadd64`, `95f9ecd`),
per-function substitution route (R, `5a5deabe`), differentials for every
passing generated package (char, dummy, veth; the per-run evidence gate was
dropped so a kernel gitlink move no longer forces a re-differential, and
`run-package-differentials.sh` regenerates the packages with the current
generator, checks each mask still equals the manifest, and re-differentials
them), and for every lifted asm opcode (the aggregate runs every per-opcode
execution differential, not just the core lifter test),
`experiments/a-asm` inventory. Paused: X (paper draft `d439246`; experiments
first). Stopped: Z, M1, W, F, E1, H, C, E3, T.

## Key results so far

- Kernel delta is L1-only, unsigned, upstream 1M complexity limit (`configs/KERNEL-DELTA.md`).
- `make kvm-test` passes in real 4-vCPU KVM. `make busybox-kvm` builds a
  1.7 MB minimal kernel (`configs/busybox-minimal.config`) in about 76 s and
  runs BusyBox in 4-vCPU KVM.
- First source-derived takeovers in KVM: all six post-init `dummy` ops,
  `/dev/null`, `/dev/zero`, `/dev/full` read/write/llseek, `null_blk`
  no-storage, `veth` and `dummy` generated packages, with fault fallback and
  return to native.
- Differential tests (`tools/difftest`): generated char, `dummy` and `veth`
  packages match native in real KVM with 0 divergences at seeds 7, 99 and
  1234; one real defect found and fixed (16 KiB read budget clamp).
- G: BTF-generated state migration round-trips a live eventfd and pipe in
  KVM, including blocked readers/writers and abort back to native.
- E2: 12 object classes, 571 crossings, 36 transaction families; only 15.6%
  have a static lock/RCU scope.
- F: closure vs per-function compilation both verify 4/64 on eventfd, pipe
  and brd; size is not the bottleneck, imports and pointer types are.
- First KOperation (`xadd64`): eBPF proof sequence accepted by the stock
  verifier, native instruction bound to it, executed in KVM.
- Composed execution: R's ftrace-based per-function substitution ran
  BusyBox with 4 compiled functions in place of native ones, output
  identical (`5a5deabe`, `54d5b535`).
- Assembly inventory (`experiments/a-asm`): 148 `.S` files / 1809 forms and
  162 inline-asm files / 936 forms on `arch/x86`, plus the x86 assembly the
  build compiles outside `arch/x86`.
