# Lane R status

- Task: one C++ real-entry build of the pinned cohort, then substitute all
  accepted functions together in four-vCPU KVM with native-identical output.
- No removed generator restored/called. Python only orchestrates/reports/tests.
- Native ABI remains the preparation default (778-object reference baseline).
  Typed-export mode retains the native export and a separate tracing load root.
- Integrated I's native-global pass after indirect lowering, before V's BTF
  recovery and private ABI/constant-table lowering. Live native storage is
  imported through .ksyms; compiler-owned state stays private. No initializer
  copies of mutable native state or emitted integer addresses replace imports.
- Fresh 13-plugin snapshot **46662a6d**, LLVM 18.1.3, same 1,031 cut units:
  **784 built / 205 codegen / 40 entry / 2 lower / 0 link / 0 entry_abi**.
  All first compiler outcomes unchanged from the prior typed-export round.
- Host libbpf open **0 -> 784**, all with exactly one load entry. Prior first
  failures (681 export-section, 68 native-global relocation, 35 extern BTF)
  are absent. Opening establishes neither stock admission nor execution.
- Two host integration fixtures pass: actual wide-export object opening and
  native-global control (-4005) -> live-import opening (0), unchanged cut input.
- Raw **results/r-unified-export-text-20261005/**: complete build/outcomes,
  comparison, effective recipe/revision, compiler entry JSON, C audit tables
  and logs. Completed large logs compressed individually as .log.gz.
- Exact 784 ELF outputs retained in **.build/r-f696-route/unified/objects.tar.gz**
  (217 MiB); tar byte comparison passed before removing loose outputs.
  Restore: tar -xzf .build/r-f696-route/unified/objects.tar.gz -C
  .build/r-f696-route/unified (one shell command). Shared cut inputs retained.
- S's BTF marshalling interface landed (9f6d7363; follow-up slot correction).
  It differs from I's native typed-lease proposal; typed_enter/typed_exit and
  compatible fault/export selection remain absent. The C++ scalar-slot pass
  still excludes pointer arguments and wide results. No compatible guest yet.
- Unified accepted/loaded/running/exercised/calls/fallbacks/output equality
  remain unmeasured; no direct-entry full-cohort KVM this round.
- Historical diagnostic KVM remains **31 composed / 29 exercised / 792 calls /
  0 fallbacks**, identical BusyBox output; **31 -> 31**. Raw archive
  results/r-native-object-route-20261005.tar.gz, final/console.log member.
- Next: rebuild against matching BTF when S/I agree and implement the same
  executable entry, then load every candidate and substitute all accepted ones.
- Reused one compiler work directory; raw IR/images stay out of results.
  Shared disk returned to 79%; another lane still reads the retained cut units.
