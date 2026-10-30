# W2: complete prepared source entry transaction

Measurement status: **diagnostic**. This after-boot entry transaction does
not establish AOT execution from boot. See
[measurement.md](../../../docs/measurement.md).

W2 is complete for the configured source image. The code is merged, `make test`
passes, and the full entry transaction works in KVM. One L1 `bpf_link` publishes
all 2,639 prepared native entry points. BusyBox runs while they are installed;
detaching restores all 2,639 entries. Native and linked boots both return zero
and produce `EBPFOS`, followed by the sorted lines `1`, `2`, `3`.

The configured catalog contains 22,678 C/LLVM function members. Its tiers are:

| Tier | Function members |
|---|---:|
| Verified eBPF | 0 |
| Trusted eBPF | 2,640 |
| Native | 20,038 |

The trusted member count includes one attached member without a separate entry.
All prepared entry programs record the trusted tier. Their load and execution
carry the source/compiler assumption, without a verifier safety proof.
Native exceptions retain their whole native function bodies in place.

| Native exception class | Function members |
|---|---:|
| component is not replaceable in the discovered image | 17576 |
| source extraction refused component | 1562 |
| compiler refused component | 900 |

These are source catalog counts, separate from the canonical 20,965-body
compiler/verifier census. Source coverage and the BusyBox execution window
are distinct: this run establishes the complete prepared entry transaction.
Per-call timing and broader workloads belong to W3.

The implementation uses the upstream verifier/JIT and modified upstream LLVM
BPF target. Generic fixes preserve exact native names, original C imports,
compiler frame sizes, immutable data sharing, no-return boundaries, full C
prototypes for implicit-argument helpers, and original context transfers in
the trusted tier. Verified exports retain their proof and context requirements.
The loader completes every object load before the single publication and
restores the original workload file allowance before exec.

[Config](config.json) records the matching source, native image, compiler,
encoder and preparation recipe. Source inputs are retained under
`/workspaces/wk-inputs/w2-context/`. The execution image is kernel
`11a101e08056755e3d3b90bc5122ea3d7ea77321` plus the recorded context patch,
merged as kernel `d1cb4b20aec446408b4648090350a32e4fc9080d` and parent
`360666d7a0ecb8360d2370d95fce500470c28ada`.

Raw KVM output is under `results/wk-w2-current-build/whole-link-16/`:
`comparison.csv`, both `busybox.stdout.gz` files and the linked
`owner.stdout.gz` record the match, publication and restoration.
`results/wk-w2-current-build/make-test-context.log` records the passing full
host and compiler suites. Earlier raw failures remain with their
[run extracts](runs.csv).

At completion, the one evaluation command started a fresh full canonical
census against a frozen copy of this kernel, with approved scopes A through F,
four compiler jobs and one KVM guest at a time. Its raw directory is
`results/wk-20261029T024158Z/`; the command and compiler identity are retained
in `results/wk-w2-current-build/milestone-census.log` and that run's records.
It is still running. Its future verifier counts do not change the trusted
execution result above.
