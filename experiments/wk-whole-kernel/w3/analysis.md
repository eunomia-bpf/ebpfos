# W3: full source image workloads and call costs

W3 is complete for the staged source image: code is merged as
`5744bcbc3050a9c341f1f53be4afd1212e8e4fff`, `make test` passes, and the
workloads run in real KVM. Three separate native/linked boot pairs use the
matching W2 kernel and full prepared bundle. Each linked arm publishes and
restores all 2,639 entries through one L1 transaction.

BusyBox, functional syscall results, anonymous page faults with copy-on-write,
and pinned pipe context switches match native output. Seven timed getpid
batches match their result aggregates. Nine direct lcm call batches match
the native checksum 435254198272. Three parallel SHA-256 jobs per arm each
produce all 32 expected digests of the 16 MiB zero input. No workload fails.

| Measurement | Native median | Linked median | Linked/native |
|---|---:|---:|---:|
| lcm call loop, ns/call | 28.5165 | 29.6637 | 1.0402 |
| getpid loop, ns/call | 55.5290 | 57.6064 | 1.0374 |
| Parallel 512 MiB hash job, ms | 184.0547 | 187.4721 | 1.0186 |

The lcm measurement uses an identical native module caller in both arms.
Its exported source body belongs to the trusted entry set. Each batch makes
131,072 varying calls with preemption disabled and interrupts enabled;
the first two of nine batches are excluded in each arm. Timing includes the
common loop, XOR and original native imports, including gcd. It is not an
isolated entry-jump cost.

The getpid timer surrounds 1,048,576 calls on one allowed CPU; affinity setup
and aggregate validation occur outside it. Its median uses all seven batches.
The window includes the userspace loop and libc syscall wrapper. The getpid
handler remains native: this measures the mixed image's syscall cost, not an
eBPF syscall-handler implementation. W4 covers the low-level C paths.

The hash job is the existing scheduler comparison workload: eight workers,
four 16 MiB SHA-256 operations each. Its median uses three jobs per arm. Wall
time includes the common userspace hashing and process work. These are single
boot pairs with within-boot samples, on a shared host; no statistical
significance or isolated kernel-instruction cost is claimed.

The [W2 tier declaration](../w2/analysis.md) remains unchanged: 0 verified,
2,640 trusted and 20,038 native source members. Trusted execution assumes the
original source and compiler; it carries no verifier safety proof. The tests
do not establish execution of every entry or an all-verified kernel.

[Config](config.json), [direct-call config](call-config.json), and
[hash config](hash-config.json) use `/workspaces/wk-inputs/w2-context/` and
matching reusable measurement inputs under `/workspaces/wk-inputs/w3/`.
Run `python3 -m tools.eval image-workloads --config CONFIG --out results/RUN`
for each config. [Measurements](measurements.csv) retain all raw timing
samples and [run extracts](runs.csv) record each execution.
Raw output is retained in `results/wk-w3-full-image-01/`,
`results/wk-w3-source-calls-01/`, and `results/wk-w3-hash-01/`.
The passing test log is `results/wk-w2-current-build/make-test-w3.log`
(1,604 host tests passed; compiler tests: 346 passed, 201 unsupported).
The focused workload comparison test also passes after the separate timing
file support. The W2 completion census continues against this unchanged
kernel snapshot; no duplicate census is started.
