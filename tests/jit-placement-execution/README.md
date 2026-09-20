# Placed JIT code that actually runs

The frozen-artifact work could place upstream JIT output and say whether it was
enterable. This runs it. The kernel copies a live, verified, JITed program's
image to a second address, rebinds the displacements the move changes, rebuilds
its fault fixups there, runs it from the copy, and puts it back
(`EBPFOS_IOC_JIT_PLACE`, `kernel/ebpfos/jit_place.c`).

```sh
tests/jit-placement-execution/run-kvm.sh <kernel-out> <new-result-dir>
```

The kernel needs `CONFIG_EBPFOS_JIT_PLACE` (and so `CONFIG_EBPFOS`) plus
`CONFIG_NET` for the baseline `BPF_PROG_TEST_RUN`. No native bytes are supplied
from userspace: the source is a program the kernel itself verified and JITed.

## What the probe asks

The worker program reads a word out of a `BPF_MAP_TYPE_ARENA`, calls
`bpf_ktime_get_ns`, writes a witness back into the arena, and returns a value
derived from what it read. That exercises every operand class the move has to
handle at once: the arena base in the prologue, the map immediate, the helper
displacement, the epilogue's return thunk, and the fault fixup for the load.

Then the same program is run from a second address, and a second program does
the same thing through an arena offset that is inside the 4 GiB window but was
never mapped.

## Measured

`results/jit-placement-execution-kvm-20260919`, real four-vCPU KVM:

```
baseline retval=16385 witness=4001
placed   source=ffffffffc01fb024 placed=ffffffffc01fb0d8 bytes=100
         relocations=4 exentries=2 retval=16385 witness=4001
wild     placed=ffffffffc01fb1a4 retval=1 witness=1 exentries=2
JIT_PLACE_PROBE_PASS
```

The placed run returns what the original returned and leaves the same effect in
the arena. The wild run faults at the placed address and lands in the **rebuilt**
fixup: the load yields 0, so the program returns 1 and writes 1, instead of
taking the machine down. That is the guarded-arena behaviour the successor needs,
demonstrated on the placed code rather than on the original.

## What it cost to get here

Running it found an omission no amount of table-reading had: with
`CONFIG_MITIGATION_RETHUNK` the epilogue returns through a jump to kernel text,
and moving that without rebinding lands in the middle of
`call_depth_return_thunk` — an `int3`, with the program's return value already
correct in RAX. The displacement is now recorded like any call's.

## The integration seam

`run-publish-kvm.sh <kernel-out> <compiler> <request-dir> <new-result-dir>` runs
the whole path the integration takes: the compiler service verifies and JITs the
canonical program in that boot, hands the runtime its own EBPFJIT4 export, and
the runtime authenticates that export against the image it already holds, places
it, rebuilds its fault fixups at the new address, enters it and returns.

```
EBPFOS_UPSTREAM_JIT_PUBLISH_PASS authenticated=1 functions=1
    source=ffffffffc0242008 placed=ffffffffc024208c jited=81 relocations=4
    exentries=1 retval=1
```

`retval=1` is the program returning what the arena held plus one, so a placed
run that said nothing about its input could not produce it. Evidence:
`results/jit-publish-seam-kvm-20260920`.

With `make_request.py --subprogram` the request carries a real bpf-to-bpf call,
so the verifier splits it and the JIT compiles two functions. The placement has
to move both and rebind the call between them, which is what the canonical
monolith needs:

```
EBPFOS_UPSTREAM_JIT_PUBLISH_PASS authenticated=1 functions=2
    source=ffffffffc026d01c placed=ffffffffc026d11c jited=129 relocations=7
    exentries=1 retval=1
```

`retval=1` again: the arena word reaches the second function through a call that
moved, and comes back incremented. Evidence:
`results/jit-publish-split-kvm-20260920`.

### At the canonical program's scale, and with its content

`make_request.py --subprograms N` builds a forest of any width: main threads its
arena word through every subprogram, so each one is really called and really
returns, and the returned value says so.

```
functions=1461 jited=80374 relocations=4384 retval=1460 place_ns=60471450
functions=1025 jited=56394 relocations=3076 retval=1024 place_ns=37461080
functions=256  jited=14099 relocations=769  retval=255  place_ns=21548061
```

1461 is the canonical program's component count. Every function moved, every
call between them was rebound, and the value still came back having passed
through all of them. The placement costs two RCU grace periods whatever the
forest size, which is what the tens of milliseconds are.

`--arena-loads N` gives every subprogram N loads through an arena pointer it is
handed, so the program carries thousands of fault fixups rather than one. The
compiler service never maps its arena, so **every one of those loads really
faults** and really lands in its fixup:

```
functions=1345 jited=591441 relocations=4036 exentries=5377 retval=1344
place_ns=122284700
```

5,377 fixups rebuilt at the placed addresses, and the value still threads through
all 1,344 subprograms. Evidence:
`results/jit-publish-canonical-fixups-kvm-20260920`.

`--memset-btf-id <id>` adds a bounded-memset KOperation call, which is the kind
of content the canonical program carries:

```
functions=1 jited=123 relocations=5 exentries=1 retval=1
```

A KOperation sequence used to be refused outright, because only the emitter that
wrote those bytes can know whether they mean the same thing elsewhere. The three
emitters now declare that they do -- register and immediate code with rel8 jumps
inside the sequence -- and the placement carries them unchanged, while still
refusing a sequence that has not said so. Evidence:
`results/jit-publish-koperation-kvm-20260920`.

The export is read only to decide whether it describes this program: its magic
and extents, its function table, its jited digest and bytes against the live
image, every relocation record against the program's own table, and every fixup
against its exception table. Nothing from it is copied into the placement, so no
native bytes cross into the kernel. Placing without an export has to be asked for
explicitly, which is what the probe above does.

## For the full request

The relocation application, the fixup rebuild and the entry/return path are the
same ones a frozen artifact needs; what this ioctl still assumes is that the
source program is live in *this* kernel, so absolute operands need no rebinding
and the symbols are already resolved. Feeding it from a frozen artifact instead
means resolving each recorded symbol by name in the placing kernel and binding
the arena from the placing arena, which is exactly what
`tools/component-gen/upstream_jit_segment.py` already computes.

### A KOperation is named twice, and both names must be refreshed

A request names its KOperation provider by a header field *and* by the imm of
the call instruction, and both are resolved against one kernel's BTF. When a
request is regenerated against a different kernel and only one of the two is
refreshed, the service refuses it — correctly, because the runtime and the
verifier would be told different providers. The refusal now names the
disagreement instead of reporting only its phase:

```
EBPFOS_UPSTREAM_JIT_KOP_CALL_ID_MISMATCH kind=bounded-memory index=137553
    call_imm=23565 header_btf_id=31969
EBPFOS_UPSTREAM_JIT_COMPILER_FAIL phase=bounded-memory-kop-sequence errno=0
```

`run-kop-call-id-mismatch.sh <compiler>` is the regression. It needs no KVM:
the check runs before any `bpf(2)` call, so the static service binary refuses on
the host. It generates a coherent request, checks the service says nothing about
ids, desynchronises the header field alone, and checks both the phase and the
named disagreement come back.

This was found the expensive way, on the real 65ff canonical request: one boot
to learn the sequence check had failed, then the request had to be decoded by
hand to learn which of the two names was stale. Evidence and the full
identity audit: `results/jit-publish-idfix2-65ff-kvm-20260920/diagnosis.txt`.

### The request is checked against the kernel before QEMU starts

A request names kernel symbols by BTF id, and a BTF id belongs to one vmlinux.
`run-publish-kvm.sh` now resolves every name a request carries against
`<kernel-out>/vmlinux` first, so a request built against a different kernel is
refused in under a second:

```
EBPFOS_REQUEST_IDENTITY_WRONG bounded_memory_kop_btf_id=23565 is kind 13 '';
    FUNC bpf_ebpfos_kprog_bounded_memset is 31969
```

`audit_request_identity.py <request.bin> <vmlinux>` is the check on its own.
It covers the three kfunc FUNC ids, the struct id `bpf_rdonly_cast` requires,
the placeholder imms the service binds itself, and — the one that cost a boot
and a hand decode — the agreement between a KOperation's header field and the
imm of its call instruction, which are read by the runtime and the verifier
respectively and must name the same provider.

Set `EBPFOS_IDENTITY_AUDIT=off` for a run whose point *is* the refusal.

Run over every retained request, it finds one case worth stating: a request
built against the c90c-era kernel carries `terminal_kop_btf_id=31972`, which in
this vmlinux is a FUNC — `bpf_ebpfos_map_external_put_rcu`. The verifier's
"btf_id is not a function" check would pass it. It would have loaded, and
called the wrong kernel function. Resolving ids by name is what catches that;
checking that an id is *some* function is not enough.

The audit says nothing about whether a program is correct. A request can pass
it and still be rejected on its merits, which is the interesting case.

### The donor path is checked against main before the run that matters

`verify-donor-path.sh [kernel-out] [donor-dir]` resolves the boot kernel's
vmlinux, bzImage and config against the published identity, rebuilds the
compiler service from the tree and compares it byte-for-byte with the staged
binary, and audits the staged requests. It takes seconds.

Two things can invalidate a placement result without any test failing: the
service binary drifting from the tree it claims to come from, and the boot
kernel not being the one whose identity was published. Either produces a
healthy-looking `PUBLISH_PASS` that is evidence about something other than what
it says.
