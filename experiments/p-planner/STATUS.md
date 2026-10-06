# P status (2026-10-06)

- Lane: C++ LLVM opcode lifting and resumable loop splitting.
- Landed step: nested/sibling natural-loop graph checkpoints, one shared
  64-backedge budget / <=64-byte frame, original predicates and final return.
- Loaded pointers require native BTF metadata and read-only uses; resume
  uses stock bpf_rdonly_cast, untrusted/read-only, no acquired reference.
- Prelude/volatile snapshots retained; result published only at completion.
  Pointer captures drop private-step nocapture/noalias promises.
  Proven bounds retain numeric iterators; no native fallback on a yield.
- MC PAUSE becomes a compiler memory barrier; exact kop_pause rule retired.
  Ready template retained as native fixture; fences/sections unchanged.
- Seven graph fixtures / 7,000 comparisons, two pointer exclusions;
  PAUSE / 200,000. Existing step/entry tests and LLVM/BPF/snapshot builds pass.
- Matching 981-root R cut: **755/23/20 -> 755/24/22**
  compiled/stock admitted/clean running. No compiled/admitted losses.
- hrtimer_active is the only new admission: two headers / 24 bytes,
  12 compiled calls / zero fallback. Guest yield not observed.
- Observed +2 running includes kernfs_active coverage-only (32 vs zero
  calls); its object and all 23 prior admitted objects are byte-identical.
  Attributable gain: +0 compiled / +1 admitted / +1 running.
- Candidate: 24 bound together / 22 exercised / 6,027 calls / zero fallback;
  native BusyBox-equal, divergence -1, all locked 2-GiB KVM exits zero.
- Other graph splits: ktime_expiry_to_cycles (scalar expected FP),
  ktime_get_coarse_real_ts64_mg (UNKNOWN time-effect output), still rejected.
- Initial incomplete cut/ID mismatch/u32 budget failures retained.
  Complete cut freezes 970 units / 11 unavailable; three no_cfi failures.
- Raw: results/p-loop-live-20261006.tar.gz; summary loop-graph-steps.md.
- Pair: LLVM 18.1.3 / Linux 7.1.8 / kernel 9acfc86b3, frozen R image.
  Current M2 pin is 992 / c850; next R round integrates this step.
- Next: persistent writable tree pointers, then stack/output effect adapters;
  borrowed stack/resource scopes and irreducible/oversized frames excluded.
- MCInst emitter residue zero in this pair; physical-register/user-thunk
  constraints remain; U owns sections and Q architecture.
- Own obsolete IR/guest outputs retired; raw has no large IR/images,
  deleted product Python generators or source/IR regexes. No Kbuild.
