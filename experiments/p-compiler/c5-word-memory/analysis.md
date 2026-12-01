# Native MMIO access widths

Question: can one backend rule preserve Linux's native word access widths at
alignment one and retire the reported MMIO native exceptions?

The LLVM BPF 18.1.3 backend now permits unaligned scalar 16-, 32- and 64-bit
memory operations in the native x86 ABI. It retains the IR alignment and all
normal verifier checks. It adds no function cases, helper calls or runtime
checks. Splitting a volatile word operation into bytes changes what a device
sees; strengthening pointer alignment would invent a source fact.

The setup uses the retained W2 prepared Linux IR, the AOT image-v9 native
input, and its Linux 7.1.8 #27 KVM export kernel. Before and after use the same
packaged IR, constant pools, native input, export kernel and workloads. The
only backend difference is `native-word-memory.patch`. One LLVM build and
one reused AOT build directory remain under `/workspaces/compile2-inputs`.
The final focused images are #64 (after) and #65 (before), built through the
normal Kbuild, objtool, BTF and kernel link. See `config.json` for exact paths.

| Focused check | Before | After |
| --- | --- | --- |
| Source-function load and AOT export | Trusted | Trusted |
| APIC exported store | Four byte stores | One 32-bit store |
| Affected set installed in a boot image | Times out before workloads | Boots and matches native |
| BusyBox, syscall, page-fault, context-switch output | No workload output | All stable fields match |
| Host scalar width controls | Original split reproduced | Twelve pass |

The focused image replaces `hpet_restart_counter`,
`hpet_clkevt_set_state_periodic`, `hpet_counting` and `native_apic_mem_write`.
These four reported native exceptions can now use trusted compiled bodies
in that passing image; none moves to verified. Both compilers already emit
and load the bodies as trusted: this is a semantic compiler repair, not a
new verifier admission. `functions.csv` retains every normal rejection and
trusted load. Broader coverage and the six-number report remain MEASURE's
job; this workstream ran no whole-image census.

The native oracle and fixed image agree on the stable outputs: BusyBox prints
EBPFOS and sorted 1/2/3; syscall checks yield 32771/32769, page-fault checks
521/65280, and context-switch checks 6156/2048. Timing columns are excluded.
The old image times out after firmware output; this run identifies no
faulting kernel instruction. The original handoff separately reports a real
HPET timer panic and an APIC timeout. The earlier HPET restart/counting
singletons stopped at a timing-only TSC requirement, so they were not
workload hangs. These output-only comparisons disable that timing policy.

Raw records are under `results/compile2-word-memory/`. Initial focused setup
attempts omitted constant-pool preparation, producing export ENOENT, then
omitted build data sidecars, producing undefined `__aot_pool_*` symbols.
The final paired test uses complete pools and sidecars, recollected from the
same successful guest exports. Those failed attempts remain raw. The first
full repository test run also retains six failures in concurrently changing
storage/object-field and measurement tests. Their focused rerun passes all
20 tests. A live-checkout retry then retained an incomplete source-intake
failure and a Clang lexer error/segfault while a shared source file was
being rewritten. That already failed run was stopped. The final full
`make test` passes on a fixed source archive of main plus this patch and
an optional `EBPFOS_TEST_TOOLS` cache-path setting. The separate cache keeps
tools from different input roots from replacing one another; lit explicitly
forwards that setting to its child processes. Initial source-archive attempts
also retain missing header-export helper and configured include-context
failures. The final archive includes both prepared inputs. Two historical-commit
tests also use the explicit read-only EBPFOS_TEST_HISTORY fixture; their
assertions are unchanged and both pass. The default
cache path is unchanged. `frozen-test-input.json` in the raw directory
records the base revision and pinned kernel. All source, tests and fixtures
are retained; bulky retired history data payloads are omitted, with Markdown
kept. This is an input archive for host testing, not a new Git worktree.

The result is bounded functional evidence for this reported class, not a
proof of all device behavior or all unaligned memory operations. The normal
verifier still rejects these entries; trusted is the recorded tier. The
compiler rule is ready for the shared pipeline and MEASURE's next approved
whole-image run.
