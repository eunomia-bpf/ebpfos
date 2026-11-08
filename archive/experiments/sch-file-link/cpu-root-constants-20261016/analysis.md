# Materialize CPU-root constants before image relocation

**Scheduler234/827 linked;276 bindings together, unchanged.** Core90/331,
fair25/87, rt5/42, deadline17/76. All23 file counts: [files.csv](files.csv);
[all827 functions](functions.csv). No file is complete. Raw output:
`results/sch-cpu-roots-20261016-01/`.

The previous image linker refuses all16 retained originals with `CPU root use
needs symbolic source emission`. Exact before-tool replay reproduces16/16.
The C++ repair uses LLVM's constant-expression materializer before the existing
allocation-coordinate checks. Nested GEP/ptrtoint/arithmetic and PHI predecessor
uses now face the same original storage/layout, span and escape checks as
instruction operands. It adds no pointer, index, trust, lifetime or writer fact.
Initializers and whole-root escapes still refuse. Existing source guards and
control-flow edges remain. The57 original host controls and65 extended controls
pass, including moved allocations, invalid spans, padding, initializer escapes
and whole-root escapes. [Controls](controls.csv).

Fresh ordinary preparation takes all16 past image relocation;8 reach ELF and
8 retain subsequent preparation failures. Materialization adds2–10 IR
instructions per original; these images have unchanged CPU coordinates, while
image-local descriptor/BTF identities are rebound. This is compiler progress,
**zero new linked functions**. [Every arrival and raw diagnostic](arrivals.csv).
The emitted candidates retain actual failures: CPU-offset arithmetic/index
bounds, subtraction of template pointer bits from a scalar, untrusted loaded
root-domain locking, or governor storage writability. There is no verifier,
kernel, budget, source or registration change.

Two hypotheses were tested and withdrawn. Extending the CPU selector to a
whole-area root changes none of the8 emitted ELF files: these retained units
already call the checked CPU producer. Revalidating prebound CPU offsets also
changes no object. Its redundant KVM repeat was stopped and has no completed
result credit. LLVM dead-instruction elimination passes11 focused fixtures and
2056 host return/store/call-count comparisons, plus the existing12 loop,
12 Boolean-call and13 atomic controls. However, it also changes none of the8
original ELFs. The alleged dead load feeds a later Linux NULL comparison;
LLVM correctly retains it. All selector, prebound-revalidation and dead-code
product edits are withdrawn. [Identical objects](object-comparisons.csv),
[diagnostics](diagnostics.csv), [control scopes](control-counts.csv). A diagnostic
C++ ID/pointer mismatch was corrected; a separate Clang18 frontend SIGSEGV left
the CPU-storage CLI suite unrun. Its preprocessed input and recipe are retained;
no cause or passing-suite claim is inferred.

The published repair's two owned four-CPU/2GB KVM arms admit, link in place and
restore all276 preceding bindings. Each records8 new load failures and zero
cold-link/controller errors; positive workload passes and forced failure rolls
back as intended. All4164 entry-byte observations match. Two further completed
positive/failure pairs for the withdrawn hypotheses reproduce the same counts
and byte checks. [All six arms](arms.csv), [entry bytes](entry-bytes.csv).
No individual hit, scheduler return/state equivalence or cost is measured.
The separate native oracle remains
`results/sch-native-link-20261016-01/baseline-kvm/native/`.
Execution uses the same Linux7.1.8 build6 image, LLVM18.1.3/BPFv4 and unchanged
historical2048 subprogram cap; this is not pristine stock256. No whole-image
batch or new image was run.

P/SC: `yield_to` retains runtime target-set establishment for checked status
p4967. Fair's `select_idle_core` and `sched_balance_rq` retain native packet-ABI
boundaries; `active_load_balance_cpu_stop` requires the normal inline-body
input. RT/SC: `find_lowest_rq` needs `cpupri_find_fitness`; `find_later_rq` needs
`cpudl_find`; deadline migration needs `find_lock_later_rq` and checked status
p5186. U/V: CPU producer replacement leaves the source integer NULL comparison
live, root-domain loads still lack lock-call trust, and governor storage still
lacks write access. These are remaining contracts, not authority to waive
checks. Core's earlier boundaries remain recorded in the preceding reports.

Compilation columns reuse WK's807/827 census from
`archive/history/wk-runs/wk-sched-compiler-refresh-20261016T110548Z/`; SCH freshly
prepares only these16 originals. The guest offer contains284 functions:
276 prior bindings plus8 fresh candidates. The stable276-function
`current-functions.json.gz` handoff reuses every preceding artifact path.
Three readback-tested archives preserve exact compiler sources/tools, scoped
inputs/intermediates, runtime and orchestration. Borrowed SDK binary source
references remain the preceding SCH archives. [Archives](archives.csv).
After feature commit `fd3566550` was pushed, all three archives passed a
second full readback and the owned build tree was deleted. All828 stable
artifact paths remain for276 functions; zero SCH build trees remain. Borrowed
and raw evidence remain in place. [Retirement](retirement.csv).
