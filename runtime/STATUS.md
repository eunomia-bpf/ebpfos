# Lane R status

- Latest task: one native-cut/real-entry/compiler pipeline on the pinned 1,031
  cohort; compose every accepted object through S's direct entry in one KVM run.
- `bf36c005`/`c2f61029`: product code production is LLVM C++/libbpf tooling.
  Replaced unfinished Python generators with orchestration; removed type
  sharing/native relocation drafts and reverted R's unfinished legacy runner
  changes. M2's include-order edit remains intact.
- `unified_cohort.py`: C++ cut + C++ typed entry + ordered LLVM passes + one
  BPF codegen; stage tables and guest handoff. No IR/source/ELF text rewriting.
- Four host tests pass: actual LLVM entry/object emission, missing source,
  codegen rejection cleanup, and unmeasured execution without a guest runner.
- Whole pinned IR entry diagnostic: **1,013 emitted / 18 missing BTF FUNCs**,
  LLVM 18.1.3. Not native ABI compatibility, BPF emission or admission.
  Raw: `results/r-unified-direct-20261005/{entries.json,entry-failures.tsv,
  orchestration-tests.log,summary.json}`; API and result: `UNIFIED.md`.
- No complete C++ direct-entry cohort KVM round yet. Built/accepted/loaded/
  running/calls/fallbacks remain unmeasured; S's bound slot and loader are in
  integration. New driver does not reuse synthetic probe acceptance.
- Last completed diagnostic redirection KVM: **31 composed / 29 exercised /
  792 compiled calls / 0 native fallbacks/imports**, identical output, exit 0.
  Raw `results/r-native-object-route-20261005/final/`; this round **31 -> 31**
  measured composed, with no fresh execution claim.
- Old M2 split census: 892 built / 222 admitted (115 source-bearing), cited
  history only; those admissions do not establish real-argument execution.
- Deleted about 4 GiB of obsolete R cuts/prepared IR; disk now below 80%.
  Old draft is marked incomplete in `results/r-unified-cohort-20261005/`.
- `make kvm-test`: last 10/10 four-vCPU guests at
  `results/kvm-test-20261003T232442Z/`; not rerun this orchestration step.
- Next: consume the new direct-entry guest interface, run every newly built
  cohort object together and report first end-to-end failures and call counts.
