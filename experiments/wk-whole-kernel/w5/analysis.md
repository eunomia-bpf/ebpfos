# W5: source canary and matching kernel comparisons

W5 is complete for the staged source image. The code is merged as
`02289ff18180ca9f38569cfbf569e43e64fe63b8`, the full test suite passes,
and the source canary plus eight matching benchmark boots pass in KVM.
Native exceptions remain; the low-level C paths in W4 are still native.

The configured C/LLVM catalog contains 23,053 function members:

| Tier | Source members |
|---|---:|
| Verified eBPF | 0 |
| Trusted eBPF | 2,712 |
| Native | 20,341 |

One trusted member is attached without a separate entry. Every linked boot
publishes all 2,711 prepared entries through one L1 transaction and restores
all of them. Native exceptions comprise 17,855 members whose discovered
component cannot be replaced, 1,583 source-extraction refusals and 903
compiler refusals. The raw reasons and complete membership remain in the
prepared bundle. These counts describe this sched_ext/cgroup-enabled source
image, separate from W2's configuration and the canonical verifier census.
Trusted entries retain the original source/compiler assumption and carry
no verifier safety proof.

The canary keeps the entire prepared entry set installed globally. Inside
one cgroup, it selects another resident copy of the original compiled mmap
component, together with two verified marker versions of getpgid/getsid.
The markers make selection observable; they are experimental changed bodies,
separate from the original-source tier counts. A peer keeps its original
selection. The mmap/copy-on-write workload matches before selection, in the
canary, after the canary command fails with status 7 and rolls back, and after
the global entries are restored. This exercises a real compiled syscall
wrapper; it does not establish eBPF execution of the page-fault handler.
Cgroup selection uses the existing syscall boundary, not private copies of
whole callee graphs. Raw: `results/wk-w5-canary-full-02/`.

The comparison uses the same kernel configuration and workloads in four
arms: native Linux, the full prepared trusted entry set, upstream livepatch
of the original lcm source body, and upstream scx_simple. Each arm gets two
independent boots; the order rotates between cycles. All workload outputs
match the native arm of their cycle. All 768 expected hash digests are
present, both full transactions restore, both livepatch arms disable/unload,
and both scheduler arms transition from enabled back to disabled.

The table gives the median of the two per-boot medians:

| Measurement | Native | Full trusted set | Livepatch lcm | sched_ext |
|---|---:|---:|---:|---:|
| lcm, ns/call | 28.4586 | 30.2690 | 47.9367 | 28.5420 |
| getpid, ns/call | 54.6687 | 54.8787 | 54.2564 | 54.5009 |
| Parallel 512 MiB hash job, ms | 175.4760 | 181.2119 | 177.3932 | 185.9127 |
| Mapping/fault/copy-on-write job, ms | 63.3829 | 71.4194 | 65.5492 | 72.0065 |
| Pinned pipe job, ns/roundtrip | 2364.49 | 2466.45 | 2355.72 | 3685.28 |

For lcm, each native module caller makes 131,072 varying calls; the first
two of nine samples are excluded per boot. Timing includes the common loop,
XOR and original imports such as native gcd. getpid uses seven batches of
1,048,576 calls on one allowed CPU and includes the userspace loop and syscall
wrapper. The hash job runs eight workers, each hashing a 16 MiB file four
times, with three job samples per boot. The fault and pipe jobs include their
setup, validation, fork and wait work. The pipe job has 2,048 roundtrips.

[Per-cycle paired ratios](summary.csv) are calculated before taking their
median. They are 1.0637 for the full set's lcm call loop and 1.0327 for its
hash workload; livepatch's lcm ratio is 1.6845 and sched_ext's hash ratio is
1.0595. The arms replace different amounts of kernel code. These results do
not isolate entry-jump overhead or establish general performance rankings.
There are only two independent boots per arm on a shared host. In particular,
fault-job and sched_ext pipe-job ratios vary substantially between cycles.

The first configured full transaction refused before publication because a
native C-prototype lookup used the dummy load program's hook. It missed
implicit-argument kfuncs registered only for sched_ext. The generic lookup
now searches registered hooks for retained C-prototype metadata while
ordinary BPF call permissions keep their flag/filter lookup. The regression,
full source transaction and nested canary pass. This is merged in kernel
`b0fb7a37caa505845fe548608a0abc83352ab0d2`; the failed raw run remains at
`results/wk-w5-canary-full-01/`.

The execution image uses frozen kernel source
`11a101e08056755e3d3b90bc5122ea3d7ea77321` plus the retained trusted-context
and hook-prototype patches, with SCHED_CLASS_EXT, CGROUPS and CGROUP_SCHED
enabled. Its exact image, IR, BTF, config, patches, recipe and compiled bundle
are retained under `/workspaces/wk-inputs/w5-scx-implicit/`.
Native Clang reports Ubuntu 18.1.3 (1ubuntu1); the modified upstream LLVM
BPF target is the W2-retained `/workspaces/wk-inputs/w2-unreachable/bpf-codegen`.
[Config](config.json) records the actual tools and inputs. Run the matching
comparison through `python3 -m tools.eval image-workloads --config CONFIG
--out results/RUN`. Raw is `results/wk-w5-comparison-01/`.

[Measurements](measurements.csv), [comparisons](comparison.csv),
[summary](summary.csv) and [run extracts](runs.csv) retain the results.
`results/wk-w5-build/make-test-implicit.log` records 1,607 host tests passed,
10 skipped, 84 deselected; compiler tests: 346 passed, 201 unsupported.
The one W2-completion census remains in flight against its separate frozen
snapshot. No new verified-admission census is claimed for this configuration.
