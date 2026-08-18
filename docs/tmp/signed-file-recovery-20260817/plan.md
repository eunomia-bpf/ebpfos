# Experiment Plan: RQ1 signed live-file recovery

## Research Question

- RQ exactly as written in the paper: **RQ1 — Theory:** What local
  compatibility, state, authority, concurrency, and failure conditions are
  sufficient for component replacement to preserve whole-application
  observable traces under composition?
- Specific uncertainty tested here: whether the real tmpfs replacement path
  enforces the signed component identity, exact predecessor, policy generation,
  and typed authority conditions already represented in the model, and records
  successful publications as `CONSUMED`, rather than succeeding through the
  legacy raw-prog/map ioctl path.
- Why the answer matters: the existing Native -> V1 -> V2 -> E3 -> E4 KVM run
  establishes state and continuity but bypasses signed admission. A later
  split/merge component-graph experiment would not be credible while that
  authority boundary is optional on its claim-bearing path.

## Paper-Value Admission

- Planned role: supporting, and a dependency for the decisive provider-split
  experiment.
- Largest credible paper story this experiment could unlock: Linux starts a
  live object under a signed native bootstrap identity, then a verified eBPF
  component chain replaces and recovers it without restarting its application
  or amplifying authority.
- Strongest reviewer reject argument or load-bearing uncertainty addressed:
  the artifact's strongest migration can presently bypass signed artifact and
  authority admission by passing raw program/map FDs.
- Independent evidence added beyond existing runs and published results:
  kernel-verified PKCS#7 policy and descriptor identity, exact predecessor
  digests, consumed grants, and V2 transition ioctls on the real BusyBox/open-FD
  workload.
- Why the result is not tautological, already settled, or dominated: package
  verification, V2 ioctls, and live migration have passed separately, but they
  have not run as one end-to-end authority-preserving transition.
- Paper decision if positive: admit signed admission as the authority basis for
  the next read/write-provider split cell; retain the legacy run only as a
  mechanism ablation.
- Paper decision if contradictory, mixed, or inconclusive: do not claim RQ1
  authority preservation for the file slice and do not begin split/merge work;
  localize the first divergence among policy activation, sealing, predecessor
  claim, state transfer, or recovery publication.
- Best alternative experiment and why this one has higher decision value: a
  direct read/write split has higher novelty but lower present decision value,
  because any positive result could still be explained by the same unsigned
  control-plane bypass.

## Expected And Alternative Outcomes

- Current expected answer: the fault-test package can enforce Native E0 ->
  admitted V2 E2 -> admitted faulting E3 -> admitted fresh V2 E4 while the
  existing application PID/FD remains usable, final bytes match the syscall
  oracle, every successfully published grant ends in `CONSUMED`, and
  retired-provider counters remain frozen. Policy rotation intentionally
  drains the generation-1 E2 route until the admitted generation-2 recovery
  publishes; E2 history is therefore established before rotation, while the
  same application PID/FD remains alive across that bounded drain. This cell
  observes post-publication
  `CONSUMED` state; it does not claim a causally isolated consumed-grant reuse
  experiment.
- Strongest competing explanation: the admission machinery is only compatible
  with isolated loader tests; policy-generation change or exact predecessor
  binding breaks the concurrent state-transfer/recovery path.
- Result that would contradict the expectation: any legacy gate during the
  signed phase, acceptance of a wrong active-content digest, an incorrect
  descriptor/predecessor publication, application-visible failure,
  state/oracle mismatch, or post-retirement call.

## Published Precedent And Real Assets

- Closest published protocol: the project's existing KVM live-file protocol;
  the relevant comparison is a mechanism conformance/ablation, not a new
  performance claim against an external OS.
- Official system/model/data/benchmark/tool and version: pinned eBPFOS Linux
  7.1.8 tree, BusyBox guest, fault-test admission package, QEMU/KVM, and the
  existing host-side syscall-history checker.
- What is reused: unmodified workload process, open tmpfs FD, deterministic
  writer schedule, streaming snapshot/delta transfer, E3 mutation/fault, E4
  recovery, trace oracle, and retired-provider counters.
- Necessary deviations or custom glue: embed only the public signed package in
  initramfs and link the existing package helper into the streaming test so
  grant FDs remain in the process that submits V2 transitions. Private signing
  material remains outside the image.

## Comparison

- Proposed system or method: signed fault-test package plus policy activation,
  seal, V2 replace/recovery, and admission-status evidence.
- Main baselines and the competing position each represents: no external main
  baseline is required for this protocol-conformance claim. The current legacy
  raw-FD migration is an ablation showing what the signed mechanism adds.
- Why each main baseline needs a matched run instead of citation alone: the
  legacy control already has a canonical matched KVM run at the same kernel and
  workload; its retained result is sufficient for this supporting cell.
- Controls or ablations, labeled separately: the retained legacy E0 -> V1 ->
  V2 -> E3 -> E4 result `goal-e3-final-20260817T184959Z` at parent
  `ce6842a5929bd8eea421c6ebeab2b458bbd590ae` and kernel
  `96ac9a5280c4469fe9102e2622fd809239208ad1`; and one isolated
  wrong-active-identity negative control. If this implementation changes the
  kernel, kernel config, workload, or oracle, the legacy ablation must be rerun
  at the final SHAs.
- Conclusion if each main baseline matches or wins: matching continuity/state
  with signed admission supports the mechanism; a legacy-only pass means the
  authority claim remains unsupported.
- Information, tuning, and compute fairness: identical guest/workload/checker;
  only admission packaging and transition API differ.
- Split or leakage rule when relevant: no learned data or tuning. The public
  package is immutable per run and its private key is never in Git/initramfs.

## Workloads And Metrics

- Real workloads or tasks: the existing BusyBox writer processes continuously
  append through the same open tmpfs file while state is copied, cut over,
  faulted, recovered, and retired.
- Primary metrics: binary pass/fail for policy activation, sealed identities,
  exact predecessor, admission generation/digest/state, uninterrupted PID/FD,
  exactly-once syscall history, final-byte oracle, E3 forensic mutation, fresh
  E4 identity, and zero movement in retired-provider call counters.
- Correctness check or ground truth: host checker reconstructs bytes from
  ptrace/syscall history and compares them with the guest artifact; kernel
  admission status/info provides identity and grant state.
- Repetitions, seeds, and uncertainty: one real preflight followed by three
  clean KVM boots with the canonical deterministic schedule. This is protocol
  conformance, not a latency estimate.
- Cost estimate when material: one rebuild and roughly 20--40 minutes for the
  preflight plus three boots on Will.

## Planned Runs

| Run group | Role | Workload | System/method | Repetitions | Decision consequence |
|---|---|---|---|---:|---|
| prior legacy | ablation | continuous BusyBox/open tmpfs FD | raw prog/map FDs and legacy ioctls | retained 1 | Does not support signed authority |
| signed preflight | dependency | same workload, signed Native -> E2 -> E3 -> E4 | package helper and V2 ioctls | 1 | Localize integration failures |
| signed canonical | proposed | same full schedule and host oracle | fault-test signed chain | 3 | All valid passes admit provider-split work |
| wrong active identity | negative control | valid E2 -> E3/E4 recovery grants and route/epoch, wrong active-content digest | V2 recovery begin | integrated | Must return `EXDEV`; both grants must remain `FRESH` |

## Execution

- Authoritative command or workflow: `EBPFOS_ADMISSION_PROFILE=fault-test
  RUN_ID=<id> make KERNEL_OUT=.build/kernel-x86_64-fault-signed-20260817g
  kvm-test` in the Will dev container. The matched production control uses
  `EBPFOS_ADMISSION_PROFILE=production` and
  `KERNEL_OUT=.build/kernel-x86_64-production-signed-final-20260817`.
- Executable authority sequence and assertions:
  1. activate policy g1 and assert policy status generation/digest;
  2. enroll the file and assert a generation-1 signed-native binding with the
     expected nonzero content/policy digests via `FILE_ADMISSION_STATUS`;
  3. seal E2, assert its `ADMISSION_INFO` is `FRESH`/generation 1, publish it,
     then assert both `CONSUMED` and the active E2 identity/digest;
  4. establish E2's real write history under g1, activate g2, and assert policy
     status generation/digest while the active E2 generation-1 identity remains
     unchanged and enters the rotation drain;
  5. seal E3/E4 and assert both are `FRESH`/generation 2; first submit a valid
     V2 recovery request with only the active-content digest changed, assert
     exactly `EXDEV`, and re-query both grants as `FRESH`; then submit the
     correct request, arm recovery, and assert E3 and E4 become `CONSUMED` and
     the published E4 identity is generation 2 with the sealed digest. This
     negative control tests the active-identity CAS; exact descriptor
     predecessor is evidenced by the successful signed chain, not by a
     separately isolated negative test.
- Real preflight case: one full signed boot with all existing recovery,
  forensic, retirement, and final `EBPFOS_TEST_PASS` markers plus new admission
  markers.
- Full completion rule: `tests/component-gen/check.sh`,
  `tests/admission-shell/check.sh`, and `tests/admission-loader/check.sh` pass;
  preflight and three canonical boots exit zero; every host oracle and required
  marker passes; the isolated wrong-active-digest attempt returns exactly
  `EXDEV` and leaves both recovery grants `FRESH`.
- Public-package boundary check: for every canonical initramfs, record the
  sorted `cpio -t` inventory and SHA-256. Extract it into a disposable
  directory and assert that `/opt/admission` contains only the copied package
  manifest, metadata, policies/signing payloads, descriptors/signing payloads,
  detached signatures, BPF objects, map images, load-check/request metadata,
  and public wire header. Reject any `private/`, private-key/root-key name,
  `.pem`, or file containing `PRIVATE KEY`. Record the check as a result marker;
  do not commit extracted payloads.
- Raw-result path: `results/<RUN_ID>/` for each run, including
  `initramfs-files.txt`, initramfs SHA-256, and inventory-check marker; use
  `docs/tmp/signed-file-recovery-20260817/result-review.md` for adjudication.
- Checkpoint or recovery approach: each boot is independent; retain failed raw
  result directories and resume from the first failing admission stage.

## Interpretation

- Positive result: signed authority conditions are executable on the real live
  file path and can become an invariant of the provider-split experiment.
- Negative or contradictory result: separate package/admission correctness from
  migration correctness and revise the mechanism before any broader claim.
- Mixed or inconclusive result: report the exact stage and preserve the legacy
  result as state/continuity-only evidence, not authority evidence.
- Target paper figure or table: an authority-chain row in the RQ1 evidence
  matrix; no standalone performance figure.

## Reproducibility Notes

- Software and data versions: parent/kernel Git SHAs and package provenance are
  recorded per result directory.
- Config and seed notes: fault-test profile, deterministic current writer
  schedule, KVM backend, and existing kernel config.
- Known deviations: this cell begins with the fault profile's signed V2 E2
  descriptor, so V1 schema evolution remains evidenced by the legacy ablation;
  the next experiment must not conflate that with a signed V1 chain.

## Outcome

The supporting cell passed. One preflight, three canonical fault-profile boots,
one clean-tree fault-profile boot, and the matched clean-tree production control
completed on Will. The integrated wrong-active-content-digest control returned
`EXDEV`; E2, E3, and E4 admission grants were `CONSUMED`; the public-package
inventory contained no private paths or private-key markers; and the production
Native -> V1 -> V2 -> E3 -> E4 path remained compatible. See
`result-review.md` for immutable identities, artifact hashes, failures found
during preflight, and the bounded interpretation.
