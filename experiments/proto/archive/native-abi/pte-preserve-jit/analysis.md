# Typed field admission reaches actual PTE execution

The final two KVM guests in `results/proto-pte-preserve-jit-20261011-09/`
check 1,024 private copy-on-write pages each. The compiled guest also executes
1,024 preserving writes to the real PTE field. All measured values agree with
the expected parent modifications and unchanged child contents. The small
[case table](cases.csv) records sixteen cases per guest; every compiled case
observes exactly 64 stores. No performance comparison is made.

The source BPF body is a small C++ diagnostic, not extracted whole-kernel MM
code. Clang 18.1.3 compiles its volatile load/store/load. At native Linux's
`ptep_clear_flush` entry, argument 2 is a pointer to the anonymous 8-byte PTE
struct, vmlinux BTF ID 1258; the function ID is 41496. The declared authority
is precisely function index 0, type 1258, byte offset 0, width 8. The approved
rule checks that store along with the existing stock analyses. The real entry
supplies the pointer; the PID/address filters merely select the fixture and
do not manufacture its type or prove a memory bound.

Parent and child begin with the same 64 populated anonymous pages. The child
waits on a pipe while the parent changes the first and last bytes of each
page. Each parent write invokes native Linux's copy-on-write path, including
the locked PTE clear/flush followed by installation of the replacement.
The BPF body runs before that native operation, while the old PTE is present
and write-protected. Both tasks are pinned to the selected CPU;
only the parent PID passes the filter. After the parent checks every byte,
the child checks every original byte and exits. Neither page is reclaimed
before the checks. Each new case replaces the controller's already-owned
256 KiB mapping at its same address; no unrelated mapping is overwritten.
The final native and compiled guests use exactly the same controller build
and reset sequence. Earlier successful native checks are not their oracle.

| Final observation | Native guest | Compiled guest |
| --- | ---: | ---: |
| CPUs / cases | 4 / 16 | 4 / 16 |
| Private pages checked in each process | 1,024 | 1,024 |
| Measured BPF PTE stores | 0 | 1,024 |
| Changed PTE bits / non-present / writable before store | — | 0 / 0 / 0 |
| Parent / child content errors | 0 / 0 | 0 / 0 |

The full 64-bit equality check surrounds each field store. The loaded program
has 40 slots and 255 JIT bytes. Its retained translated slot 14 is the
8-byte store through the entry-derived pointer; machine offset `0x7e` is
`mov %rdi,0(%rsi)` (`48 89 7e 00`). Stock JIT handling of tracing reads remains
visible around it. Neither a native store callee nor a private bytecode
executor performs the measured write. Verifier work is 63 processed
instructions, four total/peak states, unchanged 1,000,000 instruction limit.

Both guests read `.build/wk-typed-store-a79e8e343/image/arch/x86/boot/bzImage`
in place. [Guest identities](guests.csv) record the same image bytes and
Linux `7.1.8 #1 SMP PREEMPT`, built 2026-10-11 07:25:12 UTC with Clang/LLD
18.1.3. QEMU 8.2.2 uses real KVM, four vCPUs and 1 GiB. The controller links
the existing `.build/u-gs-field-updates/libbpf/libbpf.a`; source, build commands,
objects, exact loaded/JIT bytes, verifier/kernel logs and serial archives are
compressed raw evidence. No canonical IR, BTF or image was copied, and no
whole-image run was started.

All created attempts remain in the [attempt table](attempts.csv):

- 01: the ELF section and C symbol both named `license` collide; no guest.
- 02: a `u64` alias conflicts with tool headers and a partial libbpf options
  initializer fails strict C++; no guest.
- 03: the older canonical libbpf archive lacks the field-access setter; no guest.
- 04: native checks pass, but the compiled load reports `EBUSY`, zero processed
  instructions, from the internal map's userspace alias. This recurs in the
  [existing map-ownership lesson](../../../../../docs/lessons/arena-map-lease-sharing.md).
- 05: removing that optional alias reaches the field store but rejects with
  `field authority missing`, 14 processed instructions. The callback route
  through the cached library did not transport the requested authority.
  The supported setter/library route admits the unchanged body in 06.
- 06: admission succeeds; a wrong internal map name stops the controller before
  attachment. The observed name is `componen.bss`, not `.bss`.
- 07: admission succeeds; the initial userspace map update stops the controller
  before attachment. The source returns 7 at that update; errno was not logged.
  The existing component ownership gate explains this refusal by excluding
  external writes. Final inputs are initialized before loading, and userspace
  only reads the cumulative counters afterward; that gate is retained.
- 08: native controller stops before fork at its first `MADV_DONTNEED` reset.
  The image has `CONFIG_ADVISE_SYSCALLS` disabled. The final controller uses
  replacement of its own mapping, with the same sequence in both guests.
- 09: both guests exit zero with the final counts above. Only this attempt
  establishes compiled PTE-store execution.

The earlier [page-table prototype](../page-table-typed-update/analysis.md)
measured native remapping plus load-only typed writes. This closes its missing
execution observation only for preservation of existing PTE bits. It does
not test an admitted compiled replacement, clear, permission change, INVLPG,
remote shootdown or page reclamation. Linux's native MM code remains the test
carrier, not an implementation or fallback for an eBPFOS MM component.
Field authority and bounds still cannot turn scalar PFN bits into proof of a
live permitted mapping. The [existing PTE lesson](../../../../../archive/lessons/page-table-type-does-not-prove-mapping.md)
retains that distinction. Compiled stack transfer and typed per-CPU producers
also remain open; this result supplies neither contract.

Publication audit: `deb34ca88` also captured a concurrent V-workstream status-row
edit in `docs/implementation.md`, between the initial diff inspection and
explicit-path staging. Both that row and the intended PX2 row are preserved.
The V results are not measurements of this prototype. The post-commit shared
table diff is compressed as `publication-commit.diff.gz` in the final raw
directory; the existing shared-checkout lesson records this recurrence.
