# Scheduler body measurements, 2026-10-15

The largest measured cost is PELT's expanded constant lookup. Recovering its
source table saves0.61–1.82ns/call through a direct binding. Removing a
register save in `calc_load_n` has mixed timing results. Coverage is63/135
admitted bodies; checks, native calls and saved loop state cannot yet be
ranked across the other72.

The frozen cohort is WK's [074803Z scheduler table](../../../../../archive/history/wk-runs/wk-sched-compiler-refresh-20261015T074803Z/functions-01.csv):
827 originals /560 compiled /135 own-body admitted /91 closed, compiler
`ba37b2996ec26ce025bb4d2ffbd8037a3675021e`, admission image
`88c947901ce935adf098c32dd67b4e0b2f740fb73ee4da4cf1b42a66bdfa37a5`.
All135 lowered source units are retained in WK's adjacent source archive.
All63 timed functions remain admitted in the later completed `093420Z`
table; its four gains/four losses concern untimed members and are recorded
in [cohort-drift.csv](cohort-drift.csv). The `103846Z` refresh was pending
when checked. Timings retain the frozen inputs rather than mixing revisions.

Raw evidence: `results/proto-sched-body-cost-20261015-01/`. Final baseline
arms are `09-native`/`10-compiled`; final changes are
`13-paired-native`/`14-paired-compiled`. Receipts, guest output, verifier
logs, JIT bytes and every sample are compressed there.

The borrowed execution image `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`
has SHA256 `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`:
Linux7.1.8-00269-gb809cfaaf37b-dirty #63, GCC13.3.0. It differs from WK's
admission image and is not pristine upstream Linux. Body generation uses
LLVM18.1.3, BPF CPUv3; the carrier uses this image's Kbuild. Ordinary kernel
verification and JIT are unchanged, with the1,000,000-instruction limit.
Four-vCPU/1-GiB KVM guests run native and compiled arms separately; the
controller is pinned toCPU0. Both arms report `kvm-clock`; paired runs
record it before and after each orientation.

## Measurement

C++ `shape.cpp` clones real bodies into global `u64 body(u64,u64,u64,u64)`.
Used scalar parameters retain their position and original width; unused
formals become zero only when LLVM shows no uses. Returns are zero extended,
void becomes zero. Both arms use this adapter: these are not the original
public ABIs or real-entry replacements. The normal admission root calls the
BTF global; it is never called as a scalar function. Every attempted
publication of root index0 is refused.

Native bodies come from focused extraction of canonical original Linux IR
`/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc`, read in place. Only
transitively used immutable initializers are cloned. The native PELT oracle
retains its original32-entry table; it is not built from the lowered BPF
switch. Both body adapters have the execution kernel's return-thunk/IBT
protection; native retains its original frame policy. The post-clone
optimizer pipeline is only `globaldce,verify`.

The carrier validates the scalar global prototype, pins its parent, resolves
the JIT target and patches Linux static calls before timing. Tasks RCU drains
old non-sleeping task-context calls before release. Calls have no lock,
atomic, lookup, reference operation or reader registration. The diagnostic
controller mutex surrounds the complete timing window. This native carrier
is a measurement fixture, not a product runtime or a general object ABI.

Actual machine code retains a call on every iteration. `ktime_get_ns`
brackets1 or1,024 calls, including common argument reloads, accumulation,
loop and clocks; no guessed empty-loop cost is subtracted. Each cohort has
127 single-call windows and31 batched windows. Three compiled copies are
loaded in turn, rotating mode order. The compiled guest also times native
controls. No outliers or negative contrasts are dropped. These are hot fixed
inputs, not a real scheduler input distribution.

## Baseline

Input tuples for cohorts0–3 are `(0,0,0,0)`, `(1,256,512,1)`,
`(31,512,768,7)`, `(63,1023,1024,2147483647)`. `inventory.csv` retains each
original signature; PELT uses the first three words and `calc_load_n`'s
fourth argument is32-bit `n`.

All189 loads admit, maximum1,476 processed instructions. There are398,160
timing windows and1,008 matching reference records. The controller checks
every window against its original native result; the report joins separate
native results too. Of63 bodies,59 are empty/constant in this source
configuration. Across their236 function/cohort pairs, the median
compiled-minus-separate-native contrast is+0.303ns, range−2.158…+0.840ns.
This variation is retained, not claimed as speedup.

The four nontrivial bodies, representative median ns/call (median of three
compiled-copy medians versus one separate native control):

| Body | Cohort1 compiled/native | Cohort3 compiled/native | Largest positive gap over all4 cohorts |
|---|---:|---:|---:|
| `__accumulate_pelt_segments` | 5.186 /3.066 | 7.305 /3.975 | +3.330 |
| `calc_load_n` | 4.590 /3.672 | 49.736 /50.850 | +1.514 |
| `sugov_effective_cpu_perf` | 3.076 /2.461 | 3.672 /2.461 | +1.211 |
| `to_ratio` | 8.516 /8.564 | 7.900 /7.959 | +0.596 |

Full results are in `comparison.csv`; same-guest paired contrasts are in
`differences.csv`. The anomalous native `sugov` cohort0 interval4.912ns
versus compiled3.076ns remains recorded; it does not establish a speedup.
Batched p99 examples (median compiled-copy p99/separate native p99) are
PELT cohort3 23.975/3.984, `calc_load_n` cohort3 82.526/81.806 and `to_ratio`
cohort1 14.824/8.574ns. These are tails of **window averages**, not individual
call tails. `latency.csv` also retains single-call quantiles including the
two-clock floor. Frequency, host scheduling and placement remain possible
confounds; sub-ns cross-guest contrasts are not isolated instruction prices.

| Contributor | Measured evidence / limitation |
|---|---|
| Constant-table code generation | Largest positive body gap: PELT's two scalarized lookups produce66 branches/1,255 bytes; native102 bytes plus128-byte table. Paired recovery consistently helps. |
| Register pressure | Next-largest positive body gap: short `calc_load_n`;156-byte JIT saves `RBX`,135-byte native allocation differs. Removing that save gives mixed total timings, not an isolated save price. |
| Other arithmetic | `sugov` uses two branches versus native conditional moves; `to_ratio` JIT saves `RAX/RDX` around division and repeats a zero check. Nonzero division timing is close to native; no causal rewrite measured. |
| Inserted NULL checks | Zero in timed63. Whole135 inventory has48 `null.use` sites in36 bodies; their cost is unmeasured. |
| Native/iterator calls | Zero in timed63. Whole135 inventory has9 native-entry call sites in5 functions and15 iterator kfunc sites in `__pick_last_entity`; no dynamic boundary timing here. |
| Saved loop state | `calc_load_n` retains its whole loop, without a split or state buffer. Four other inventoried loops are untimed; no saved-state ranking. |

`code-shape.csv` describes207 actual JIT bodies. None has explicit stack-slot
memory operands. `RBX`'s callee save and division temporaries are not LLVM
stack-slot spills. Ordinary JIT frame/entry work remains; its ns price is
not isolated. Inventory counts are static sites, not dynamic frequencies;
`declared_calls` includes iterators, whereas `native_boundary_calls` requires
actual compiler `ebpfos.native.entry` metadata.

## Compiler changes

[The handoff](handoff.md) gives exact IR conditions and resumption shapes.
`changes.cpp` recognizes patterns, not names. Base and changed globals are
loaded together and timed in both static-call orientations, in three copies.
Four warm windows of4,096 calls precede each cohort. Only these paired runs
establish change effects; the baseline has a different warmup recipe.

Paired ns/call differences are medians of six per-copy/orientation medians:

| Change | Cohort0 | Cohort1 | Cohort2 | Cohort3 | Actual body code |
|---|---:|---:|---:|---:|---|
| PELT bounded immutable table | −0.757 | −0.605 | −1.519 | −1.821 | 1,255→197 bytes;66→4 branches;216→41 BPF slots;128 data bytes |
| Factor `x*a+(2048-x)*b` | −0.151 | −0.156 | 0.000 | −0.801 |156→160 bytes;33→34 slots; `RBX` save removed |
| Reuse shifted loop value | +0.005 | 0.000 | 0.000 | −0.225 |156→154 bytes;33→32 slots; `RBX` save remains |

All24 table strata improve, range−2.432…−0.293ns. Changed table marginal
medians are4.741/4.756/4.736/5.044ns versus same-guest native
3.076/3.076/3.076/3.984ns. The residual gap is not a pure frame price.
Factoring strata span−1.094…+0.684ns; sign varies despite removal of the
save. Shift reuse has one+10.244ns stratum and no general win. Recommend
table preservation first; the second change is a register-pressure candidate,
not a general speed rule. No loop limit, budget or saved continuation is added.

Nine paired objects admit, maximum2,997 processed instructions. All10,248
validation records match:1,464 separate-native and8,784 compiled records.
Distinct cases are864 PELT cases and300 for each loop change, covering zero,
width maxima, unsigned underflow, table/default transitions and large `n`.
These bounded checks are not a proof of general equivalence. Every timed
and warm result also matches; all nine root-index publications are refused
before either patch. Changes add36,024 timing windows. `changes-*.csv`
retains admission, tails, unfavorable copies, bindings and clocks.

## Coverage and failures

`coverage.csv` accounts for all135 frozen admissions:52 untimed functions
have used object pointers;20 more use globals/per-CPU state or assembly
context. Examples: `calc_global_load` writes live load state, `wait_bit_init`
initializes a global table. Scalar bindings provide none of their allocation,
initialization, lifetime, ownership, lock or context facts. Their contracts
and costs remain open for V/P/RT; no fabricated pointer, native fallback or
absent-body zero is reported as compiled execution. This is the concrete
limit on the requested whole-set ranking.

Attempts01–04 retain initializer-mapping, pass/debug metadata, standalone
InstCombine fixpoint and carrier indentation failures. No optimizer/verifier
budget was increased. Initial complete arms06/07 were **withdrawn for
performance**: the native extraction omitted return-thunk/IBT protection.
Build08 rebuilt all63 native bodies with matching hardening and frame policy;
only09/10 supply final baseline timings. The rejected results and actual
module/disassembly remain in `initial-unhardened-*`.

Paired build12 supplies the final clock/warmup/edge-case/worklist corrections.
The published table pattern additionally rejects unrepresentable bounds and
unsupported element widths; a final host rebuild confirms identical candidate
IR for all three timed cases, apart from file labels. That restriction has
no effect on the measured objects. Raw sources and failures remain compressed;
owned scratch is archived with readback verification, and retired only after
analysis and extracts are pushed. Canonical IR, BTF and images are borrowed.
