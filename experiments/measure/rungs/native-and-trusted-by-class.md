# What stays trusted (unverified) by class, across the published images

Each row counts C definitions whose final body is the trusted tier of that image, grouped by the verifier diagnostic that ended its verification. The export keeps each body's own terminating diagnostic; `tools/eval/refusals.py` names the class. Definitions are counted once, so the classes add up to the image's trusted count.

| Class | 01-minimal | 03-filesystems | 02-network | Image where it is largest |
|---|---:|---:|---:|---|
| other | 5668 | 8543 | 707 | 03-filesystems |
| pointer_provenance | 4763 | 5878 | 7661 | 02-network |
| memory_bounds | 1496 | 925 | 1038 | 01-minimal |
| verifier_limit | 216 | 1063 | 1071 | 02-network |
| offset_bounds | 336 | 449 | 981 | 02-network |
| loop_bound | 357 | 522 | 849 | 02-network |
| memory_write_authority | 354 | 610 | 760 | 02-network |
| no_diagnostic | 34 | 83 | 319 | 02-network |
| program_context | 170 | 243 | 272 | 02-network |
| call_structure | 107 | 212 | 196 | 03-filesystems |
| register_initialization | 110 | 144 | 171 | 02-network |
| stack | 27 | 49 | 52 | 02-network |
| ownership | 30 | 37 | 44 | 02-network |
| btf_prototype | 35 | 44 | 39 | 03-filesystems |
| btf_metadata | 31 | 1 | 0 | 01-minimal |
| pointer_member_access | 27 | 2 | 4 | 01-minimal |
| memory_alignment | 0 | 0 | 21 | 02-network |
| native_variadic_abi | 3 | 0 | 0 | 01-minimal |
| return_abi | 2 | 2 | 2 | 01-minimal |
| **total trusted** | **13766** | **18807** | **14187** | |

| Image | verified | trusted | native | why native |
|---|---:|---:|---:|---|
| 01-minimal | 7,559 | 13,766 | 2 | `futex_unlock_pi` (export errno 14), `early_init_intel` (~ -524) |
| 03-filesystems | 11,093 | 18,807 | 4 | `check_kfunc_call` (-12 recursion), `x64_sys_call` (-12), `futex_unlock_pi` (errno 14), `futex_wake_op` (-524) |
| 02-network | 3,250 | 14,187 | unknown | boot failed in the export's own `mark_rodata_ro` path, so no native set is claimed |

The 02-network column comes from the retained export of run `2026-11-13-02`
(`experiments/measure/rungs/02-network/2026-11-13-02/`), whose boot failed;
it is a diagnostic of that export, not a published rung result.

Reading:

- `other` falls sharply in the network image (8,543 filesystems, 5,668 minimal, 707 network), while `pointer_provenance` rises to the largest class there (7,661) and stays `R1 invalid mem access 'scalar'`. The network image's added definitions land mostly in `pointer_provenance`, `offset_bounds` and `loop_bound`.
- `memory_bounds` does not scale with the image: it is lowest in filesystems (925), 1,038 in network and highest in 01-minimal (1,496).
- `verifier_limit` sits near 1,070 in both larger images (216 in 01-minimal), with one dominant cause, `BPF program is too large. Processed 32000001 insn`, and 2 distinct causes there. That is the instruction budget, not a per-function defect, and it is the largest single generic lever after `pointer_provenance` and `other`.
- `native` holds only functions whose *export* failed (errno 14 at the JIT object writer) or whose load failed with a pipeline errno; every one is named above, so
  nothing stays native anonymously.
- These are trusted, not verified: no verifier safety claim attaches to the rows. The live-replaceable number is the separate measurement (number 5) and is still open for all three images.
