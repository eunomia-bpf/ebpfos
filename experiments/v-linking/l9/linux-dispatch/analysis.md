# Original Linux methods through shared readonly holders

Question: can automatic Source intake and the existing per-view data mappings
run original ext4, Unix stream and fair scheduler methods in a selected
container while a Native peer shares the objects, retains its methods and
observes rollback?

Setup: Linux 7.1.8, the retained LINK configuration and real KVM with the
existing four-level, no-PCID, no-PTI setup. Configured Native archive references
and saved Kbuild commands supply the original Source units to the shared
component reader. The only inputs selecting code are changed member names.
The final preparation requests `ext4_llseek`, `unix_stream_sendmsg` and
`yield_task_fair`. It derives the file, directory, socket and scheduler holders,
including the needed directory and scheduler caller paths. Unchanged callees
remain declared Native imports. No Linux method body is edited.

The existing component extractor, x86 lowering, Native storage binder, compiler
driver and packager emit the image. Socket Source uses the modified upstream
LLVM 18.1.3 BPF target and upstream x86 MC, including its existing native ABI
and assembly support. The initial stock `llc` attempt cannot emit those
argument and assembly forms; its raw diagnostics remain separate. This is the
same shared compiler path with its existing backend option.

The first guest exposed a real storage issue: final linking grows earlier
allocations after provider BTF has recorded section offsets. The scheduler
table's Native ELF location therefore differs from its BTF location. The
shared BTF resolver now permits an unambiguous allocated global in the same
section to retain its external identity when that coordinate moved. Exact
coordinates still distinguish local or same-named allocations. Cold kernel
preparation uses a unique resident target as its own relocation anchor before
trying section-relative anchors. It keeps the existing extent, provider and
readonly-mapping checks. This rule applies to allocations generally; there is
no scheduler-name rule.

A later guest loaded the methods but refused socket map population. The
prepared kernel source still had an older native-context header. Refreshing
the shared kernel's already committed native-sequence context reader repairs
that input mismatch. That reader accepts JIT-checked native sequences under
the existing trusted Source assumption. No new context admission rule is
introduced here. The retained source tree, refreshed header and tested storage
change are recorded explicitly; this is not a claim that the prepared tree is
a clean checkout of the submodule commit. The earlier kernel images and raw
failures are retained. The loader now names the table when population fails.

The controller opens the real ext4 file, directory and Unix socket pair before
publication. Selected and Native processes use inherited handles with separate
cgroups and mount, UTS and network namespaces. They issue ordinary seeks,
`sendmsg`, receive and `sched_yield`. The diagnostic reads actual method pointers
and Native text mappings at cold observation points. The selected pointers
match Linux's JIT symbols; the peer and rollback match original Native symbols.
File, inode, socket, operations-table and scheduler-class identities stay stable.

| Focused control | Result | Raw evidence |
|---|---|---|
| Configured Source intake and production backend | Original methods and needed private members emitted | `results/autobind-l9/linux-dispatch-intake/final-intake.log`, `final-compile.log` |
| Initial Native table lookup | Fails on the scheduler's moved BTF coordinate | `results/autobind-l9/linux-dispatch-first-kvm` |
| Live BTF location probe | Confirms the pre-final coordinate mismatch | `results/autobind-l9/linux-dispatch-btf-kvm/btf` |
| Global identity, extern declarations, local ambiguity and split-BTF shadow controls | Pass | `results/autobind-l9/linux-dispatch-intake/publish-final-unit.log` |
| Resident allocation as its own anchor | Pass; an earlier anchor cannot substitute another valid allocation | Same unit log |
| Component membership and Source-image packaging | Pass | `results/autobind-l9/linux-dispatch-intake/final-unit.log` |
| Prepared native-context mismatch | Socket population refusal retained with the actual table name | `results/autobind-l9/linux-dispatch-phase-kvm/source_dispatch` |
| Combined Source methods on real ext4, Unix socket and scheduler paths | Pass in the trusted tier | `results/autobind-l9/linux-dispatch-publish-kvm/source_dispatch` |
| Native namespace/cgroup peer, shared objects and Native text | Pass | Same guest |
| Detach and re-entry into the selected group | Original methods and ordinary results restored | Same guest |
| Existing Native object, socket, scheduler and work/timer fixture | Pass | `results/autobind-l9/linux-dispatch-context-kvm/native` |
| Existing section-storage and duplicate storage-identity controls | Pass on the final kernel | `results/autobind-l9/linux-dispatch-context-storage-kvm` |

The normal verifier is attempted first. Its actual rejections include missing
Native memory contracts, typed argument authority and privileged native
sequences. The loader retains the failures and loads the emitted code in the
trusted tier. This is execution and dispatch evidence, not static verification.
The scheduler control exercises ordinary yield; it does not establish execution
of every branch or of every other published scheduler method.

Publication changes the existing readonly holder data. Native text stays
shared, and Linux continues through its original method calls. There is no
object adoption, entry reservation, padding, private Native text mapping,
selection wrapper, per-call observer or new ordinary call-path check. The
kernel change is cold storage preparation. No instruction-parity or performance
measurement was made.

Limits: this closes the moved-global-allocation class and extends focused real
Source execution. It is not complete whole-image binding. Mutable holders,
preinitialized or reused deferred pointers, complete originating-operation
inheritance, indirect-path completeness, graph reclamation and existing paging
limits remain open. Original Source work constructors have a separate earlier
PoC; this guest's existing work/timer fixture is a Native regression, not a new
Source workqueue acceptance claim. No coverage, census or full-suite run was
performed.

Conclusion: original Linux file, directory, Unix stream and fair scheduler
Source methods now run through their existing holders in one per-view image
transaction, with a Native peer and rollback. Shared storage resolution survives
final-link movement without adding instructions to ordinary dispatch. L9
remains in progress before L5.
