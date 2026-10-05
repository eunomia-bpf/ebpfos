# P status (2026-10-05)

- Lane: C++ LLVM x86 instruction lifting and resumable loop splitting.
- Latest: proven numeric iterators now visit original source leaf loops;
  disjoint leaves reuse one stack slot (two for large proven bounds).
  Exit cleanup is preserved; fixes discovery-only __zap_vma_range stack loss.
- Seven new native fixtures / 7,000 comparisons; cleanup/non-overlap/storage
  reuse checked. Existing 12,000 comparisons and 12 large-bound cases pass.
  Old traversal fails the new fixture. LLVM/BPF emission passes.
- R array pin: 1,062 roots, LLVM 18.1.3, kernel dd9ff6c42, producer 49127d63.
  **791/21/18 -> 791/22/19 compiled/admitted/clean running**.
- Guard-only control **791/22/18**: new rule adds zero compiled/admitted.
  All 22 admitted objects identical; observed +1 running is previously
  uncalled cycles_to_nsec_safe. No causal compiler running gain claimed.
- +1 admission vs R comes from prior 6032268b: reusable_anon_vma,
  14 compiled calls / zero fallback. All earlier admissions retained.
- All 22 bound together, 19 exercised / 1,836 calls / zero fallback;
  BusyBox native-equal, divergence -1, both real four-vCPU KVM exits zero.
- Rebuilt 82 candidate roots; 36 new lowerings in 17 roots, nine compiled
  and still rejected. 51 changed objects; no compiled gains or losses.
  14 first bounds_or_loop rejects remain. Summary loop-inner-iterators.md.
- Raw: results/p-inner-iterators-20261005.tar.gz; includes initial stack
  regression, control/final recipes, failures, native tests and all guests.
- Resumable steps currently cover one natural scalar retry, scalar PHIs/
  snapshots and affine argument pointers, <=64 iterations/64 bytes per step.
  Prelude/effects initialize once; proven bounds use stock numeric iterators.
- Open: loaded/non-affine persistent pointers, multiple/nested resumable
  loops, three tree walks/hrtimer_active, borrowed stack/resource scopes.
- X86: memory BT32/64 lifted by MC opcode, 800,000 native comparisons;
  exact read rule retired (ddc043ee, x86-bit-test.md). Q owns architecture;
  U owns sections. No new assembly rule in this loop step.
- Next: typed persistent state for the actual infinite-loop rejects;
  rank x86 residue on R's next completed pin, preserving root evidence.
- Own obsolete outputs retired; completed results/objects compressed.
  R image reused; no large IR/images in raw or removed generator calls.
