# A2: identity image milestone

The native identity replacement image boots in KVM and matches the separate
native Linux image on BusyBox, syscalls, anonymous page faults, context
switches, direct `lcm` calls and parallel SHA-256. **A2 remains in progress:**
this completed milestone prepares the linker; no eBPF body executed in these
identity runs.

The booted identity image records **0 verified, 0 trusted and 53,060 native**
named ELF function definitions, including aliases and boot functions.
Objtool's generated `__pfx_*` padding labels are excluded. These are image
symbol counts, not WK's source-function cohort or additional independent
proofs. The linker replaced 50,109 executable input sections with their own
native bytes, remapped the section references, and ran the normal final
objtool and vmlinux link. Init functions remain in `.init.text` and are freed
normally. A read-only image table and four CSV parts below 1 MB record the
tiers; identity bodies never inherit an offline eBPF verdict.

Three alternating native/image boot pairs run each workload group on four
vCPUs with 12 GiB. All stable outputs match. The [CSV](runs.csv) retains the
medians in their original units:

| Measurement | Native | Identity image |
|---|---:|---:|
| getpid loop, ns/call | 157.65 | 213.27 |
| lcm loop, ns/call | 32.01 | 56.15 |
| Parallel 512 MiB hash job, ms | 416.02 | 523.84 |

Identity costs rose in these runs; the cause is not isolated. The host is
shared with builds and other guests, and the image layout changes. These
measurements establish neither a JIT cost nor a statistically supported
performance conclusion. Getpid includes the userspace loop; lcm includes
the common kernel loop, XOR and original imports. The first two lcm samples
per boot are excluded. Hashing uses eight workers and four 16 MiB hashes
per worker. There is no added call-path check or dispatcher.

The image is built with Ubuntu Clang 18.1.3, `LLVM=-18`,
`-ffunction-sections` and the shared init-section compiler pass. Its kernel
source is `b0fb7a37c` plus the init-tool changes in `bee26eb6c`.
The native and identity images, source and tier parts are retained under
`/workspaces/aotlink-inputs/`. Raw builds and KVM exports are under
`results/aotlink-a2/identity-boot/` and `identity-extra-boot/`; the raw config,
serial, output and timing files retain each arm and cycle.

`make test` passes (`make-test-step1-final.log`): 1,633 host tests pass,
11 skip and 92 guest tests are deselected; compiler checks pass 348 with
199 unsupported. The focused linker checks also cover init placement,
extended section indices, actual symbol/call replacement, scalar BTF IDs,
native function pointers, objtool regeneration and export-tier selection.
Host fixtures are diagnostics, not upstream JIT execution evidence.
The earlier string-table, init allowlist, padding-count, module preparation,
duplicate objtool-table and relocation-table failures remain in the raw logs
and the linked lessons.

A1 has now supplied a first original-function pilot. Its objects are being
linked against a sectioned build of that same kernel/JIT source. The first
link exposed the changed native BUG-record layout and live references into
compacted patch tables. Those link-time fixes and the first JIT-image boot
remain open, followed by growth to every compiled function. No all-eBPF or
all-verified image is claimed.
