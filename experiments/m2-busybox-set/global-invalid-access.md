# Whole-kernel invalid-access audit (2026-10-02)

The corrected matching-image census has 3,762 first failures labeled
`verifier_invalid_access`: 3,746 in vmlinux, 13 in the seven module units,
and three from the later empty-asm correction. The saved four-vCPU KVM guest
logs contain a matching diagnostic for every row.

| First verifier diagnostic | Functions |
| --- | ---: |
| `R* invalid mem access 'scalar'` | 3,756 |
| `invalid access to map value` with offset outside value size | 6 |

The audit finds a nearby `R*=0` state for the same failing register in 3,638
of the 3,756 scalar cases; 118 lack one in the preceding 2,000 log
characters. This is a log-context heuristic, not proof of the pointer's
origin. F's synthetic entry passes null for untagged pointer arguments, so
many of these first failures can reflect the load-test entry rather than the
eventual component route. The six map bounds cases are separate: the
verifier gives an out-of-range offset against a generated data map, for
example `topology_get_primary_thread` at offset 316 in a 316-byte value.

The next generic measurement needs typed entry handles and real route
arguments for selected functions. These rows do not predict how many such
functions would pass afterward, and no verifier semantics were changed.
Arena compat isolation is not verification; synthetic-entry load admission
is not live takeover.

Raw audit tables are under `results/m2-global-invalid-access-20261002/`;
the original guest logs are in `results/m2-whole-kernel-20261001/` and the
corrected 49-function guest log is in
`results/m2-global-empty-asm-20261002/`. The generic script
`tools/componentizer/whole_kernel/audit_invalid_access.py` now accepts a
guest directory and labels map bounds separately.
