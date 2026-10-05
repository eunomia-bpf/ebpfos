# Lane R status

- Production is C++ LLVM/libbpf; Python orchestrates/reports/tests only.
  No removed generators, source/IR regex, kernel rewrites or verifier changes.
- Latest completed: frozen 26081f95a pin, 991 roots / 106,078 source trace events;
  LLVM 18.1.3 / C++ 17f92ccf. Later canonical/compiler landings are excluded.
- U's generated tracing-import authority reaches normal native Kbuild (073d922a).
  Live-image BTF produces the same 27-entry include as bootstrap.
- Cut units 179; built 143; all 143 attempted on the stock verifier in real
  four-vCPU / 3 GiB KVM. No alternate route build or ELF post-processing.
- Stock admitted 22; exact-object reload loads/binds all 22 together.
  Exercised 19; clean running 18. Compiled calls 6,629; native fallbacks 17.
  All fallbacks: sigaction_compat_abi (two compiled calls), excluded from 18.
  is_mergeable_anon_vma, kernfs_active, tracefs_d_revalidate uncalled/excluded.
- BusyBox stdout identical, first divergence -1; both QEMU exits and composed
  guest exit zero. Every binding clears/drains/resumes before comparison.
  Counters include control/background activity; imports/trace share unknown.
  No general correctness, fault injection or partially effectful replay proof.
- First stages: extract 812, verifier/load 118, codegen 18, entry 17,
  resolve three, lower one, workload four, clean running 18; total 991.
  Largest: unavailable write_ibpb import 808; asm_load_gs_index two and
  blake2s_compress_avx512 two. This assembly import/authority path needs
  generic compilation with verifier-visible effect contracts.
  Later: other/interleaved verifier 51, typed containers 21, bounds/loops nine;
  native kfunc permission three, variable BTF three. No pending/ELF-open case.
- Fixed source/runtime BTF conflation: final authority/field declarations use
  runtime_btf, source ABI stays frozen. Five host regressions pass.
  One extraction interrupted before codegen/KVM; --reuse-native-build resumed
  the frozen recipe/image. Include unchanged; this repair alone changes no count.
- Raw results/r-unified-260-20261005.tar.gz: both raw/decoded guests, commands,
  hashes, build.tsv, stock-loads.tsv, report/end-to-end.tsv, first-stage totals,
  import hubs, interrupted extraction and host tests. Per-provider calls and
  actual image SHA-256 in runtime/NATIVE-COHORT.md. No removed generator used.
- Vs R a306: built 758 -> 143, admitted/bound 17 -> 22, exercised 15 -> 19,
  clean running 14 -> 18 (+4). Authority cut/cohort/image/compiler changed;
  not a paired gain. Excluded imports counted; native fallbacks remain 17.
- Completed results archived; own obsolete bitcode/source/build output pruned;
  shared cut inputs and exact ELFs retained. Disk now about 79%, down from 90%.
- Next: newest M2 pin + committed S/I/U interfaces; target write_ibpb's 808
  import failures. Rebuild real entries, load all objects and compose all admissions.
