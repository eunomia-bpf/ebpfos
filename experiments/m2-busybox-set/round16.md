# Same-image BusyBox census with round-16 KOperations

The pinned `08c459978` Clang/LLVM 18.1.3 image and real four-vCPU KVM
BusyBox trace are the same as `clean-line-pinned.md`. Image SHA-256:
`d8757ca022232c9e5fa2f0525fcf2be35291531dc27bb9d1273d77ba448bb67c`.
The F/P/U/arena compiler passes remain pinned to
`d9d9aace1c202d0658e1e014aeefa3e434b937c0`; only the strict KOperation
lowering table changed from round 7 (SHA-256
`728a0926177ea104b88071a7b429218ecf1975dacbed13b1fbea9a448ca55c91`)
to committed round 16 (SHA-256
`77b7c3bdd27b3671fd7e5c4ca77b3c75636342d586d7e3cf9b5dd519ec35b6ec`).
The matching-image KOperation BTF IDs and BTF line normalizer were retained.

| Measure | Round 7 | Round 16 |
| --- | ---: | ---: |
| Selected function names | 977 | 977 |
| Traced names with exact IR join | 976 | 976 |
| Traced names compiled to BPF | 72 | 72 |
| Traced names accepted by stock verifier | 10 | 10 |
| All selected BPF objects | 73 | 73 |
| All selected verifier admissions | 11 | 11 |
| Traced `unmapped_x86_operation` first failures | 862 | 862 |

Every one of the 977 selected names had the same BPF, guest-load, verifier,
first-failure and KOperation-class outcome in both runs. The one untraced
selected control was `task_work_match`. All 73 round-16 emitted objects were
submitted to the matching-image stock loader in a real four-vCPU KVM guest;
all case results completed before `F_GUEST_END`. This table adds no admission.
The exact-form frontier under this table has 181 distinct unmapped forms and
25 traced functions with just one such form in their same-IR direct-call
closure (`round16-frontier.md`).

Raw round-16 split, compiler and guest logs, and exact-form frontier:
`results/m2-busybox-r16-20261002/`. Prior round-7 raw run:
`results/m2-busybox-clean-line-census-20261002/`. The trace window excludes
boot before tracefs and ftrace omits inline or uninstrumented functions.
Verifier admission is not live component execution; arena compat isolation
is not verification.
