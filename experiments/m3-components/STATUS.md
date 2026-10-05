# M3 C++ component toolchain (2026-10-05)

- Product port complete: E2/P LLVM passes supply structured facts; C++ discovery
  and libbpf BTF model compute components, field ownership and layout versions.
  LLVM migration pass emits code. Python only orchestrates/reports/tests.
  No retired Python generators restored or invoked; no source/IR text parsing.
- Latest census uses canonical.json pin `20261005-12cafedb2`, matching IR/BTF/ELF.
  Runner retains the measured list beside the captured pin; replay check passed.
- Components: 1,608 (unchanged vs previous pin): 1,114 single-source candidates,
  484 shared/unresolved, 10 table-only. Median/max member functions 2/769.
  Bound tables 994 (990 typed); unassigned/tied tables 1,633 (+11).
  Typed/unresolved imports 17,121/190 (+21/-23 vs previous pin).
- BusyBox: 571/1,004 assigned; 245 multi-component, 433 unassigned.
  Previous cohort had 567/997: +4 assignments across measured image cohorts.
- Field publication for U: 9,738 rows (unchanged), 6,463 candidates (unchanged),
  2,400 ambiguous and 875 no-writer (unchanged). No ambiguous owner selected.
  Layout versions unchanged; 11 former table assignments lack exact writers.
  BTF IDs are image-local; U/LK must regenerate declarations for this pin.
- Raw census: `results/m3-census-12ca-20261005.tar.gz`; counts/deltas and input
  pin in census.json. Large facts/JSON stay in reused `.build/` directories.
- Removed 428 MiB of obsolete M3 outputs and archived completed results;
  retained only m3-cpp-port and m3-discovery-inputs under .build.
- Real Clang IR/BTF regressions previously passed registration, offset bounds,
  tagged type versions and ambiguity. U consumer binds field versions to BTF;
  stale-version fixture emits zero declarations, valid same-input rows unchanged.
- Four-vCPU migration evidence is historical, on the earlier pin:
  `results/m3-tag-contract-20261005.tar.gz`, member
  `m3-tag-contract-20261005/kvm/guest.log`. Sixteen live pipe buffers migrate
  40→48 bytes at G quiesce; epochs 1/2/3, normal/fault rollback restore data.
  Arena compatibility isolates; it does not verify the migrated graph.
  Original pipe methods stay native; aliases/lifetime/synchronization unproved.
- No new KVM or unified running gain measured in this census; zero credited.
- Next: consume refreshed component/type versions in U/LK. M3 port and its
  versioned migration outcome are complete; README.md/CPP-PORT.md reproduce it.
