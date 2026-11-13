# What stays trusted (unverified) by class, across the published images

Each row counts C definitions whose final body is the trusted tier of that image, grouped by the verifier diagnostic that ended its verification. The export keeps each body's own terminating diagnostic; `tools/eval/refusals.py` names the class. Definitions are counted once, so the classes add up to the image's trusted count.

| Class | 01-minimal | 03-filesystems | Image where it is largest |
|---|---:|---:|---|
| other | 5668 | 8543 | 03-filesystems |
| pointer_provenance | 4763 | 5878 | 03-filesystems |
| memory_bounds | 1496 | 925 | 01-minimal |
| verifier_limit | 216 | 1063 | 03-filesystems |
| memory_write_authority | 354 | 610 | 03-filesystems |
| loop_bound | 357 | 522 | 03-filesystems |
| offset_bounds | 336 | 449 | 03-filesystems |
| program_context | 170 | 243 | 03-filesystems |
| call_structure | 107 | 212 | 03-filesystems |
| register_initialization | 110 | 144 | 03-filesystems |
| no_diagnostic | 34 | 83 | 03-filesystems |
| stack | 27 | 49 | 03-filesystems |
| btf_prototype | 35 | 44 | 03-filesystems |
| ownership | 30 | 37 | 03-filesystems |
| btf_metadata | 31 | 1 | 01-minimal |
| pointer_member_access | 27 | 2 | 01-minimal |
| native_variadic_abi | 3 | 0 | 01-minimal |
| return_abi | 2 | 2 | 03-filesystems |
| **total trusted** | **13766** | **18807** | |

| Image | verified | trusted | native | why native |
|---|---:|---:|---:|---|
| 01-minimal | 7,559 | 13,766 | 2 | `futex_unlock_pi` (export errno 14), `early_init_intel` (~ -524) |
| 03-filesystems | 11,093 | 18,807 | 4 | `check_kfunc_call` (-12 recursion), `x64_sys_call` (-12), `futex_unlock_pi` (errno 14), `futex_wake_op` (-524) |

Reading:

- The largest class in both images is `other`, whose most frequent cause is `program of this type cannot use helper bpf_unspec#0` (one of 81 distinct causes in
  03-filesystems, of 58 in 01-minimal); `pointer_provenance`, most often `R1 invalid mem access 'scalar'`, is second in both.
- `memory_bounds` is the one class with fewer definitions in the larger image (1,496 -> 925) while the image's trusted total grows by 5,041; the file systems image's
  added definitions land mostly in `other`, `pointer_provenance` and `verifier_limit`.
- `verifier_limit` grows nearly fivefold (216 -> 1,063) with one dominant cause, `BPF program is too large. Processed 32000001 insn`, recorded as 2 distinct causes in
  the file systems image. That is the instruction budget, not a per-function defect, and it is the largest single generic lever after `other` and `pointer_provenance`.
- `native` holds only functions whose *export* failed (errno 14 at the JIT object writer) or whose load failed with a pipeline errno; every one is named above, so
  nothing stays native anonymously.
- These are trusted, not verified: no verifier safety claim attaches to the rows. The live-replaceable number is the separate measurement (number 5) and is still open for both images.
