# Concurrent container versions on an AOT image

**Question.** Can two containers sharing Linux file data run different versions
of a real AOT component, then switch and roll back independently while their
workloads continue?

**Setup.** The supplied SECTION image boots, but its configuration lacks the
block, overlay and namespace support needed by this workload. The sole build
directory, `/workspaces/AOTDEMO-inputs/build`, therefore uses an extension of
SECTION's configuration with loop/ext4, overlayfs, cgroups, namespaces,
per-view mappings, automatic binding and reliable ORC unwinding enabled.
[config.json](config.json) records the inputs and commands.

The matching native capture supplies the kernel object, optimized LLVM input,
BTF and export guest. The existing source compiler rebuilds the unchanged
startup class and unchanged Linux `ovl_fsync`; the existing verifier-first
KVM exporter and ordinary AOT/Kbuild linker produce the tested image. This
retains the startup AOT route and puts the actual workload component in AOT
eBPF. It does not reproduce SECTION's complete exported cohort.

The final guest is Linux 7.1.8+, build #5, using real KVM with four virtual
CPUs and 2048 MiB memory. Native Clang/LLVM/LLD is 18.1.3; the production BPF
compiler inputs are frozen under
`/workspaces/IMAGE-inputs/compiler-20261031-lazy`. The kernel repair is
`69d81c4f186ef361df0bd9c1e1663b56e9d6c0e0`, based on `1ad6350c2`.
This shared checkout also had a linker-script edit; the tested overlay is
retained in `results/aotdemo/tested-kernel-overlay.patch`. A clean source
snapshot is not claimed. The immutable final image/BTF pair is
`/workspaces/AOTDEMO-inputs/component-aot-fixed.{bzImage,vmlinux}`.

Each container has its own cgroup, mount, PID and network namespaces and
overlay upper/work directories. Both overlays use the same ext4 lower
directory. Each worker opens the same lower-backed file once, keeps that
descriptor and mapping throughout, continuously reads and checks its bytes,
and calls `fsync`. The original AOT body returns success. The new version of
that real entry returns `-EAGAIN`, making version selection visible without
changing shared data or layouts. The existing image-link owner publishes
each cgroup rule. Publication and retirement use the existing kernel
quiescence mechanism while the workers continue.

**Repair.** The stronger component-AOT run exposed a regression hidden by
the earlier startup-only control: normal verification of the changed body
succeeded, but publication returned `EOPNOTSUPP`. Task views searched only
Linux ftrace records; the AOT entry is described by LIVEAOT's existing
immutable entry-site records. Global entry replacement and task views now
share L1's cold lookup. Only actual ftrace entries acquire ftrace ownership;
recorded AOT/native entries retain their existing NOKPROBE protection. This
is generic for all recorded entries. It adds no padding, reserved entry,
name list, invocation check or ordinary-call instruction.

**Results.** The final function check passes. Full extracts and failures are
retained in [results.csv](results.csv); raw final execution is
`results/aotdemo/final`, with pytest output in `results/aotdemo/final.log`.

| Phase | Container A: fsync errno | Container B: fsync errno |
|---|---:|---:|
| Before selection | 0 | 0 |
| Select B | 0 | 11 |
| Select A | 11 | 11 |
| Roll B back | 11 | 0 |
| Restore A | 0 | 0 |

The backing page frames and lower inode/device identity remain identical
between containers and across all phases. Separate namespace identities
remain distinct. Worker progress and byte checks pass throughout; neither
file is reopened for a switch. Both normal load receipts record verified
execution and successful kernel-rule publication/restoration. The original
AOT `ovl_fsync` retains its honest trusted verdict after normal verifier
rejection (`-EACCES`); the changed body verifies normally. The function check
requires `ovl_fsync` itself in the linked AOT entry records.

| Operation | Control interval, ms | Through both worker checks, ms |
|---|---:|---:|
| Select B | 233.465 | 233.824 |
| Select A | 536.128 | 536.640 |
| Roll B back | 1.408 | 1.789 |
| Restore A | 0.789 | 1.181 |

These are elapsed intervals from this run, not bare mapping-update latency.
Selection includes guest verification, JIT, loading, publication and owner
readiness; rollback includes owner shutdown and detach. Exact nanoseconds
are retained in `results/aotdemo/final/scope-aot/switches.csv.gz` and the lane CSV.

| Check | Result |
|---|---|
| Existing focused image and native-entry host checks | Pass |
| Matching startup and original overlay exports through the KVM JIT | Pass; real verifier rejections and trusted verdicts retained |
| Earlier native and startup-only AOT container controls | Pass; recorded separately from the component-AOT result |
| Component-AOT container demo before entry-lookup repair | Fail at publication; retained regression evidence |
| Component-AOT container demo after repair | Pass |
| Guest diagnostics, resource retirement and teardown | No crash or warning; BPF program/link/map identities return to baseline; overlays unmount and cgroups are removed |

TEST received the strengthened “per-scope versions on the AOT image”
function check and exact immutable inputs in
`/workspaces/.agent-state/ebpfos-lanes/TEST/resume-msg.md`. The test is listed
in `docs/testing.md`; its code is pushed in `e4de73f54b`.

**Limits.** This is a finite read/fsync workload with unchanged layouts and
shared lower data. It establishes the observed outputs, mapping behavior
and resource retirement, not general equivalence or absence of every possible
kernel leak. Original AOT source runs in the trusted tier. Full-source
conversion is a separate IMAGE check. An extra whole-source extraction was
interrupted; its retained partial inputs are not a completed source class.
The attempted debug-variable memory optimization showed no useful gain and
was removed. No coverage measurement is claimed.

**Conclusion.** Concurrent versions, independent selection and rollback now
pass in KVM with the original exercised component already running as AOT
eBPF, over shared pages and a shared lower object, using the existing entry,
rule, retained-handle and per-view mechanisms.

## Current-main rerun, 2026-11-06

The question is whether the existing shared-page container/version control still works with the current loader and kernel, without the obsolete scoped-link ABI. Queue job 352 ran the unchanged function check on root commit ee9a14b5d0 and kernel 8752fd5b818c.

The existing configuration was rebuilt through the shared Native store (receipt in results/function-per-scope/native-raw/shared-native.json). Its matching captured IR supplied original Linux ovl_fsync through the shared Source compiler. Job 349 exported it through the actual guest verifier/JIT; its pointer-provenance rejection remains recorded and the emitted body is trusted. Job 350 linked that body with the matching Native through the production link-only path. Startup bodies remain native in this focused image.

| Generated function-table result | Evidence |
|---|---|
| prepared-image per-scope control passed; full-configuration coverage unestablished | results/function-per-scope/per-scope-current-kernel; function receipt 2026-11-06T184758.409268+0000/25d38dcd8bc17ca9.json |

The check confirms actual AOT placement before exercising both live container versions, independent selection and rollback, shared lower-page identity, and resource retirement. Its complete existing assertions passed. This repairs the historical prepared-image control failure caused by its obsolete kernel ABI; no compatibility probing or refusal was added.

The result is bounded to this prepared configuration and workload. It is not accepted full-configuration AOT coverage or a replacement for the campaign A/B run. The trusted original body is not reported as verified.
