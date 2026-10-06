# U status (2026-10-06)

- Current canonical pin: 6531fb1b5, 1,006 BusyBox-executed functions,
  Clang/LLVM 18.1.3, per-function native cut and standard stock verifier.
- Latest full KVM candidate: 790 compiled /22 admitted and bound /20 clean
  exercised, versus R's matched control 790 /22 /21. All 790 stock verdicts
  and first diagnostics are identical. kernfs_active was uncalled in the
  candidate; tracefs_d_revalidate was uncalled in both. No gain claimed.
- Native permission 234 unchanged; container offsets 120 unchanged;
  distinct-kfunc limit 18 unchanged; KOperation permission 3 unchanged.
  Composed: 1,829 compiled calls, zero fallbacks, equal BusyBox stdout,
  no first divergence. Dynamic native-call D_L is still unavailable.
- C++ read-only effect summaries now propagate through direct call closures.
  Unknown calls, recursion, writes, atomics and volatile effects stay excluded.
  Matching body summaries 2,027->2,169; five more eligible native IDs.
  With previous pure-intrinsic work, generated IDs 164->172 plus four
  context wrappers. COMMON total 77+176=253, below unchanged 256 bound.
  Host call-graph regression passes; every object rebuilt against actual BTF.
- Remaining first denied imports: 142 mutation/context contracts, 67 pointer
  lifetimes, 12 buffer contracts; other classes total 13. Prototype-only
  registration cannot supply the missing effects and lifetime constraints.
  Details: READONLY-CLOSURE.md; raw
  results/u-readonly-closure-20261006.tar.gz.
- Earlier COMMON registration moved permission 250->221 on the old 981-root
  pin, admission unchanged; REGISTRATION-COMMON.md. Earlier provider binding
  gave 756 /23 /21 versus 756 /21 /20 on that pin; two can_vma_merge entries
  newly ran. PROVIDER-DEPENDENCIES.md; raw u-provider-bind-20261006.tar.gz.
- One own active kernel build remains; completed raw results and cut outputs
  are compressed. Kernel/LTO and KVM use shared locks; four workers, 2 GiB.
- Next: use current admitted providers to reduce native edges; generate
  mutation/lifetime contracts for remaining denied calls, then containers.
