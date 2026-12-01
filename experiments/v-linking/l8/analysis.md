# L8: the page table as the binding table

The scoped prototype passes KVM. A task's kernel half maps private copies of
changed operations-table and function-entry pages at their original virtual
addresses. Unchanged kernel objects and file data stay shared. Existing L6
verified rules choose the prepared view at an explicit owner binding boundary.
Ordinary ext4 dispatch and the direct caller have no added view test.

The result is a Native prototype of the mapping mechanism. Only its L6 choice
rule is verified eBPF. Automatic task/object adoption and static admission of
the mapping code are outside this result. The design documents are unchanged.
[Configuration](config.json), [compact results](results.csv),
[API and reproduction notes](../../../runtime/link/ptview.md).

## What ran

Final runs `results/ptview-l8/kvm-8/`, `kvm-9/` and `kvm-10/` each boot Native
and view arms separately in real four-vCPU, 2-GiB KVM guests. The guest sees an
AMD EPYC 7R12, family 17h. PCID is hidden; the image has four-level paging and
PTI disabled. Each Native boot passes 59 checks; each view boot passes 854.
These include repeated setup and read assertions, rather than distinct proof
obligations. Both modules unload after their existing deferred leases retire.

The two containers use separate mount/UTS namespaces, hostnames, cgroups,
overlay mounts and upper/work directories. They share one ext4 lower directory
and its file. These are lightweight namespace containers, without an OCI
runtime or a tenant-isolation claim. The 8192-byte input has byte i equal to
`'a' + i % 23`.

| Control | Result in every final view boot |
|---|---|
| Existing open files, selected ext4 `read_iter` | Both containers return the expected bytes through 128 reads each; the selected wrapper's counter advances. |
| Same lower file and page cache | Both overlay mappings report the same two nonzero physical page numbers through pagemap. |
| Stable addresses | Both containers report the same table and patched-entry virtual addresses. Only the selected mm has different physical target pages. |
| Large/global mappings | Both target mappings start as 2-MiB mappings. Preparation splits their containing mappings; changed leaves lose the global bit. The tested neighbouring table page keeps its physical mapping and global bit. |
| One direct call | A separate source unit keeps the real direct call. The original entry returns marker 24; its selected mapping reaches marker 124. |
| Same view | Requesting the current prepared view returns without entering the architecture's mm switch. |
| Already-borrowed mm | A kernel thread spins with preemption disabled on CPU 2 while CPU 1 publishes the view. It keeps the original marker before and after publication. |
| Work after rule removal | The queued operation retains its decision and mm, and reaches marker 124 after removal. The worker restores marker 24 before accepting another item. |
| Interrupt and softirq | A hard hrtimer runs in hard-IRQ context with marker 24. A timer first sees global marker 24, explicitly enters its inherited view for marker 124, then restores marker 24. |
| Rollback | A queued mm lease first refuses rebinding with `EBUSY`. After the worker completes, the next explicit owner boundary restores original physical pages and marker 24. Existing open files still read correctly and cease entering the selected wrapper. |

The changed table field is the real `ext4_file_operations.read_iter`. Its
Native diagnostic wrapper counts entry and calls the original ext4 reader.
The separate direct-call change is a Native diagnostic function, with its
reserved entry patched only in the copied page. It is not a replaced Linux
direct-call chain or a verified ext4 implementation. The ext4 counter is
outside the timed microbenchmarks.

## CR3 and TLB cost

Each boot alternates 24 trials per arm. A trial runs 10,000 pairs, each with two
calls and two loads of the real ext4 table field. All timed loops use the same
IRQ exclusion. Native and selected timing tasks use CPU 1; the Native peer in
the view boot uses CPU 0. The owner mutex is held outside the timed interval.
Rule execution, preparation, allocation and publication are untimed.

The L6 arm performs the actual `ebpfos_rule_cache_quiescent_inherit` handoff to
selected and original decisions, then calls the cached methods. It runs under
the global mapping, chosen before timing. The view arm enters the global mm
and returns to the selected mm: two real CR3 writes per pair through x86's
existing temporary-mm path. The same-view arm requests its already-current
view. Its explicit boundary request is included in that timing; ordinary calls
do not execute it.

Values below are medians of the three final boot medians. TSC ticks are the
guest's constant-rate timestamp clock, not actual core-cycle measurements.

| Arm | ns/pair | TSC ticks/pair | dTLB misses/pair | iTLB misses/pair |
|---|---:|---:|---:|---:|
| Native, separate boot, original large/global mappings | 8.38 | 18.42 | 0.0323 | 0.0401 |
| L6 owner handoff | 57.08 | 125.52 | 0.0494 | 0.0578 |
| View change and return | 395.95 | 871.03 | 2.1919 | 2.1614 |
| Request current view | 14.01 | 30.80 | 0.0337 | 0.0459 |

Forced view changes cost about 6.94 times L6's paired handoff in this loop.
The view arm's boot medians range from 358.41 to 403.46 ns/pair; L6 ranges from
56.27 to 59.70; Native ranges from 8.27 to 10.12. The Native peer inside the
view boot measures 9.98 ns/pair at the median. Its different CPU and concurrent
peer prevent attributing that difference solely to preparation.

The PMU events are available with no reported scheduling error. Linux's
family-17h mappings use `0xf045` for dTLB read misses (L2 misses/page walks) and
`0xff85` for iTLB read misses (misses in both levels), in
`arch/x86/events/amd/core.c`. Counts include the surrounding counter-control
interval and the entire pair, so they are not exact per-access miss counts.
They show the extra translation work when these nonglobal pages change views.

Separate probes execute 1000 serialized samples per trial. Their elapsed TSC
ticks include timestamp fences, control flow and the measured call/load:

| Arm | One boundary request | Following instruction entry | Following table load |
|---|---:|---:|---:|
| Native | 51.92 | 53.49 | 52.28 |
| L6 owner handoff | 97.25 | 50.09 | 48.68 |
| View change | 302.80 | 97.53 | 93.28 |
| Request current view | 50.61 | 50.00 | 48.22 |

The changed entry occupies a separate code page from the timing caller. These
probes expose access latency after a change, including refill work. They do
not isolate a bare `mov CR3` instruction or prove that every excess tick is a
TLB miss. No full-I/O throughput or whole-image performance result is claimed.

## Implementation and limits

Preparation copies original physical pages through their global mappings,
independently of the preparing task's view. Binding copies just the required
page-table paths, publishes changed kernel-half root entries, flushes the mm
and releases the former private tables. User mappings and data stay in place.
A module lease keeps the changed code alive until the mm releases its mapping.

A single mm user can still have lazy kernel-thread borrowers. Publication
marks the mm private before synchronously draining those CPUs, preventing new
unresolved borrowers. IRQ and softirq use x86's temporary-mm bookkeeping.
Resolved sleeping work uses `kthread_use_mm`; its inverse restores the global
mm immediately. NMI separately saves hardware CR3 and loaded-mm state, using
the existing switching sentinel while the global root lacks a user half.
The NMI hook was compiled but not separately triggered; FRED was not exercised.

The admitted prototype is four-level, non-PCID, non-PTI, non-encrypted x86.
It requires fixed original text and mappings on the copied paths. Concurrent
module, vmalloc or text publication there, shared-mm conflicting choices,
automatic task-boundary rearming, general callback adoption and other paging
modes remain unfinished. The explicit owner ioctl is the demonstrated binding
boundary; removing a rule takes effect when that owner next binds after its
retained work drains. This is not complete Linux lifetime or shared-state
compatibility admission.

Rollback restores original physical mappings and dispatch. CPA's splits and
cleared global bits remain for the boot. The separate Native boot therefore
uses `native_only=1` to skip preparation entirely. Actual mapping changes have
positive boundary and translation costs; cached calls keep their existing
instruction path. No run-time safety check is inserted into ext4 or the direct
callee, and no verifier, JIT or code cache is added.

## Inputs, failures and validation

Clang/LLVM/LLD 18.1.3 build the Native source image with LTO disabled. Kernel BTF
uses pahole 1.25; the Native module uses the retained pahole 1.31 and L6's full
variable-enabled BTF recipe. The controller is Clang 18.1.3, static, at `-O2`
with warnings treated as errors. The source is the retained L6 snapshot plus
only the L8 overlays listed in config. Kernel change `765d0570f91d` is pushed
to the kernel repository before the parent gitlink. This does not claim execution of other
workstreams' concurrent kernel changes. Reusable image, vmlinux, config, module and
controller inputs remain in `/workspaces/ptview-inputs`; regenerable source
and build scratch remain in `/var/tmp/ptview-l8`.

The CSV retains unsuccessful attempts as well as successful earlier boots.
`kvm-1` failed host preparation because the fixture did not exist; it earns no
KVM execution credit. `kvm-2` reached an already-created devtmpfs node and the
controller incorrectly rejected `EEXIST`. `kvm-3` lacked the table's BTF VAR
under default module encoder flags. `kvm-4` passed behavior but attempted module
removal before the existing deferred Native leases retired; the final launcher
waits for their normal release. Host build failures and their repairs remain
in the raw build logs. Earlier successful `kvm-5` through `kvm-7` are retained
but excluded from the final-image timing table. Raw evidence is not deleted.

`make test` exits zero: 1709 host tests pass, 16 skip; 357 compiler cases pass,
198 are unsupported. The complete log is
`results/ptview-l8/make-test-1.log`. The final three paired KVM runs each pass
both guest tests. These are scoped execution and regression results, with no
new whole-image admission count or formal proof claim.
