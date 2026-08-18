# Result Review: RQ1 signed live-file recovery

## Decision

**Positive supporting result.** Signed policy, artifact identity, exact active
identity, predecessor binding, grant consumption, recovery, and retirement are
now exercised on the real open-file continuity path. This admits the planned
read/write-provider split experiment. It does not close RQ1, establish a signed
V1 transition, prove whole-kernel extinction, or make a performance claim.

## Valid Runs

All runs used KVM with four vCPUs and kernel submodule
`96ac9a5280c4469fe9102e2622fd809239208ad1` (`7.1.8-g96ac9a5280c4`). Raw
result directories remain on Will under `/workspaces/ebpfos/results/`.

| Run ID | Role | Source | Status | stdout SHA-256 |
|---|---|---|---|---|
| `signed-admission-preflight-20260817i` | integration preflight | `ce6842a` plus recorded dirty tree | completed/0 | `e224ca5706ff5672d377d007bb5205df3813303e1f7761ff741fdf8fd68b7ae4` |
| `signed-admission-canonical-1-20260817` | canonical 1 | same recorded pre-commit tree | completed/0 | `7a1d4999b9833c26926bb5cecde02c126c8eb52f33afb8247971bb377b702691` |
| `signed-admission-canonical-2-20260817` | canonical 2 | same recorded pre-commit tree | completed/0 | `d31e28130682ce2542886482d5fbbe92daec7436941244bbddcbf42e7ec41a47` |
| `signed-admission-canonical-3-20260817` | canonical 3 | same recorded pre-commit tree | completed/0 | `aa4a9b823a5011011545f6af1e145613d12a95db07a4e2b73b3e12058c24622a` |
| `signed-admission-clean-marker-final-20260817` | clean signed result | `9337b5fa4906a54699ce79835422e7e6db097201`, clean | completed/0 | `e0f105f881c930e3bae12e3d260729370e87fb746cf88ac915836821510590ee` |
| `legacy-control-clean-marker-final-20260817` | matched production ablation | `9337b5fa4906a54699ce79835422e7e6db097201`, clean | completed/0 | `d24141d24bba31fc41149dc47c67b6a796f3a17456789322fda5e46a240d2d71` |

The clean signed result used kernel-image SHA-256
`16b7f56f36fbc8202f414ce8858d83ba56e19b5351e643ddc8774ed591a8be09`
and initramfs SHA-256
`f14198ff9fed035f23183c3f4b27ed5d353b1d101bbdaea303c6df87ebae27c1`.
Its fault-profile package-manifest SHA-256 was
`a9c75d38cd3dc9c5f31777332181d224363b01f348c319d62f35098417b0bba2`.
The clean production control used kernel-image SHA-256
`5b700540721f0b64501a5272de7ba35ffc4ad6d44a425a6e367c71789564b8c6`,
initramfs SHA-256
`3a0718330b42c0d1c686257b3a876029694c7590d38515c2140fe38fef5f763e`,
and package-manifest SHA-256
`bfe36b61a3a17950ecfdcf5d6482c1eb5ffccb98afafd7c358f783af7477b045`.

## Protocol Evidence

The signed boots established the following conjunction:

- policy generation 1 enrolled the signed native identity and admitted E2;
- policy generation 2 admitted the faulting E3 and fresh E4;
- the deliberately wrong active-content digest returned exactly `EXDEV` and
  did not consume either recovery grant;
- the correct request consumed E2, E3, and E4 (`states=4,4,4`), published E4,
  preserved the application PID/open FDs, and satisfied the independent byte
  and syscall-history oracles;
- fault, forensic, retry, fresh-E4, retirement, provider-verifier, and aggregate
  pass markers were present on every valid boot;
- the signed initramfs inventory recorded
  `profile=fault-test private_paths=0 private_key_markers=0`.

The matched production boot retained `EBPFOS_STATEFUL_SLICE_PASS`,
`EBPFOS_NATIVE_BPF_GRAPH_PASS`, `EBPFOS_REAL_FILE_V1_TO_V2_PASS`, recovery,
refinement, provider-verifier, and final `EBPFOS_TEST_PASS` evidence.

## Validation

- `tests/component-gen/check.sh`: 47 tests passed.
- `tests/admission-shell/check.sh`: passed, including the final marker-order
  change.
- `tests/admission-loader/check.sh`: offline mutation suite passed.
- signed and production streaming binaries and init binaries compiled with
  warnings treated as errors.
- the parent repository and kernel submodule were clean for both final runs.

## Failures Found And Resolved

1. The original fault delay exceeded the verifier instruction budget. The
   audited bound was reduced from 16,384 to 8,192 iterations while retaining
   deterministic fault injection and a verifier estimate below one million.
2. Recovery arm correctly stages E4 while consuming E3; the status assertion
   was corrected to require that two-state result instead of treating E4 as
   absent.
3. Signed admission consumes route acquire IDs before the recovery fault. The
   concurrency oracle now uses the recorded E3-arm acquire ID rather than
   assuming the first global ID is one.
4. Run `signed-admission-clean-final-20260817` completed all guest assertions,
   but a kernel stack-depth printk split the retirement marker on the serial
   stream, so the host correctly recorded a failed evidence gate. Commit
   `9337b5f` emits that marker after cleanup; the subsequent clean signed and
   production runs both completed with an intact marker and exit code zero.

## Interpretation Boundary

This result removes the unsigned-control-plane explanation for the live-file
recovery cell. It is protocol-conformance evidence under a deterministic
workload, not a latency distribution. The signed path starts at V2, so signed
V1 schema evolution remains open. Raw logs, generated packages, and private
signing inputs are runtime evidence and stay out of Git; Git records their
identities, public boundary, commands, and adjudication.
