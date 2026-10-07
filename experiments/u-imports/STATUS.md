# U status — 2026-10-07

- Transitional removal completed against the end-state design.
- Inventory/result: [removal record](../../docs/history/2026-10-06-transitional-removal.md).
- Kernel `29b9b93fd` pushed first: 52 paths deleted, 12 mixed files cleaned;
  retained nucleus and full LLVM `bzImage` build pass.
- Native imports/registrations/counters, caller entries/slots/helpers, native
  substitution/takeover, staged writeback and arena pipelines removed.
- C++ splitter keeps one source function/unit or a complete source closure.
  Component linker binds compiled exports only; missing exports/type versions
  fail explicitly. Lifter, BTF/idiom analyses and KOperations remain.
- Native service fallbacks removed from lifting/type/section/continuation passes.
  Container/spin candidates supply analysis only; no admission claim.
- Generic publication, epochs, explicit step state, migration and rollback
  remain reference algorithms; compiling the runtime itself is still required.
- Host checks pass: compiled-unit ABI/pointee/state conflicts, source/alias
  closures, contracts/SCCs, helper BTF, type recovery, scope and continuations,
  opcode/section/assembly-call differentials, 24 KOperation data tests,
  runtime transactions, ELF program sets and component entrypoint linking.
- Raw: `results/u-transitional-removal-20261006/`; no KVM run claimed.
- Retired runtime/toolchain reports archived in `docs/history/`.
  Unfinished borrowed native-argument work dropped; obsolete own caches removed.
- Headline unchanged: latest M2 establishes 0/21,462 closure-complete functions;
  admission share and all-eBPF BusyBox boot unmeasured. Cleanup adds no admission.
- Follow-up: native pointer-global/per-CPU storage recovery and stale arena/
  binding drivers removed; exact compiled storage definitions remain.
- Ten storage diagnostics, BTF/KOperation idempotence and 20,000-call compiled
  linking pass. Raw: `results/u-endstate-storage-20261007/`; no KVM gain.
- Field writes join U's effect idioms; M2 owns switching safety design.
- Next: effect idiom closure pilots (writes first), with separate native
  Linux differential oracles; general owned shared-object writes unresolved.
