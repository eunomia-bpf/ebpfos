# U: generic typed-store control, 2026-10-10

**Stopped on an admitted wrong value.** `NULL` into `task_struct.group_leader`
admits with valid BTF and writer authority, although stock reads classify this
field as a never-NULL RCU pointer. Verifier: **7 processed instructions** and
`Func#1 ('writer') is safe for any args that match its prototype`. Never executed.
Per the maintainer's instruction, the question returns to the maintainer. The
failed diagnostic patch is removed from the kernel checkout; no gitlink change
or compiler rollout. No narrow contract is newly introduced or subsumed.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Generic value/type/lifetime store check + function-scoped L1 field authority | **0 WK; candidate fails.** Scalar 7, incompatible pointee, address-space mismatch, partial store, missing/wrong-global authority, expired reference and RCU stores reject. Valid loaded-pointer insertion and independently checked real LRU writer also reject. | **64/64** actual canonical `device_is_bound` read outputs match separate native/BPF guests. **List topology/effects untested:** no pointer writer executed. |

## Evidence and scope

All guests use **four vCPUs**. Candidate: kernel base
`286c34d8b17eef102e5e6f235f85dc34032fb309` plus the
[archived diagnostic patch](../../tests/typed-pointer-stores/l1-control.patch),
canonical configuration plus existing L1 options, LLVM **18.1.3**, pahole **1.31**,
image **#34**, SHA
`183a83635c0c0c6d5dfdb795303c168c1f1bdd78a5342040887d36ff6c611a85`.
Native oracle: `/workspaces/canonical/20261006-2d3e88d9f/image.bzImage`, SHA
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Canonical IR/BTF/images were referenced in place. Three selected real functions
were prepared with C++/LLVM; no whole-image batch or verifier-budget change.
The fixture program type supplies genuine private object pointers and test-run
transport; it supplies no write-policy hook. Generic checks run before hooks.

[Main 33-case CSV](typed-pointer-stores-20261010.csv),
[wrong-null case CSV](typed-pointer-stores-nullability-20261010.csv),
[128 native/BPF output rows](typed-pointer-stores-differential-20261010.csv).
Each extract is below 10 KB. [All case messages and decision](../../docs/idioms/memory-model.md).

Raw **`results/u-typed-pointer-stores-20261010/`** (subsequently compressed to
`results/u-typed-pointer-stores-20261010.tar.gz`) contains:

- `global-matrix-complete-attempt/`: complete globals matrix, serial, summary,
  commands and full verifier logs. Actual LRU BTF is `GLOBAL`; its independent
  validation rejects at 13 processed instructions on unmodeled publication.
- Root `summary.json`, `candidate.serial.log`, `verifier-logs.tar.gz`,
  `extract.json`: final nullability counterexample. No native/BPF execution in
  this last probe. A missing `*.jit` glob interleaved tar stderr with base64;
  the full verifier archive was recovered by filtering base64-only lines.
  The original contaminated bytes remain alongside the unmodified serial.
- `initial-static-lru-attempt/`: excluded first attempt. LLVM IR external linkage
  alone retained static BTF because DWARF still had `SPFlagLocalToUnit`.
  Existing `normalizeDebugLinkage` repaired the diagnostic; no static fallback
  is counted in the final matrix.
- Preparation/build logs and commands, `source-identity.json`, `kernel.config`,
  `controller-executed.cpp`, `init-nullability.sh`:
  failed host attempts, corrected image build, patch and selected-unit hashes.
  The compiler initially used removed `bpf_reg_state::off`; this pin uses
  `var_off`. The plugin required PIC libbpf objects. One stale-input LTO build
  and an early preparatory process were stopped before guest launch; neither
  is a verifier result. No image or large IR is stored in raw results.

The full matrix rejects the specified adversarial cases but does **not**
establish general lifetime safety: it rejects live cross-object publication as
well. The additional wrong-null admission defeats this candidate's effective
nullability check. Implementation stopped immediately; restoring checkout and
publishing evidence are the only subsequent steps. [Reproduction](../../../tests/typed-pointer-stores/README.md).

Raw retirement: [five-row extract](typed-pointer-stores-retirement-20261010.csv).
After `2fd4a2c87` pushed the analysis and three key-data extracts, the raw archive
was checked byte-for-byte, then the raw directory and both rejected own builds
were removed. The initial archive lookup wrongly included `results/` outside
its explicit member root; `KeyError` prevented deletion, and the corrected
relative lookup passed. No canonical file or another workstream’s build was removed.
