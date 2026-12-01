# L7: handle-level binding

Handle creation caches the creator's choice independently of shared state.
File and socket rules now receive the actual handle identity. Accept starts
from the listener's original protocol table, then selects the accepting
operation's table after the protocol creates the new socket and before the
handle is published. The listener keeps its own choice. Both userspace and
kernel accept use this protocol; KVM exercises userspace accept.

Normal file open propagates resolver failures before its open callback and
after a callback changes the table. File and socket handles retain their
existing map leases through release. Passing a descriptor shares that handle
and its choice. No checks were added to cached method calls. Shared inode,
address-space and superblock bindings keep L6's rules.

The final real KVM run is `results/handle-l7/kvm-4/`. Its controller passes
226 checks, including setup assertions; these are not distinct proof
obligations. The [CSV](results.csv) also retains the earlier failures.

Two containers have separate mount, PID, network and UTS namespaces and
different cgroups. Each mounts its own overlayfs upper layer over one common
lower directory. Control observations establish that their separate open
handles reach the identical lower inode. Both read `shared-lower\n`, rewind,
read it again and successfully fsync. One handle's `fsync` is the selected
version; the peer retains Linux's original method.

The exact shared-sock case uses a controlled Native protocol owner. It
allocates one real Linux `struct sock`, then retains it for separate socket
handles in both containers. The handles coexist with different method tables,
return the same shared value, 37, and preserve the unsupported-mmap result,
`ENODEV`. Pointer observations establish the same underlying sock; no copied
protocol state substitutes for sharing it.

Ordinary Unix sockets separately exercise creation, accept and data I/O. Both
containers inherit the identical selected listener and sock. The accepting
container's new socket gets its own choice. Both accepted connections return
the correct echo. This catches the former inherited-listener-table behavior:
a Native accepting peer must receive Native methods even when the listener's
table is selected. Unix accept creates new connected socks; it is distinct
from the controlled shared-sock case above.

| Handle creation | Selected container | Native container |
|---|---|---|
| Rule present: overlay file, new Unix socket, accept, shared-sock handle | Selected | Native |
| Rule removed: all four new handles | Native | Native |
| Previously retained handles after removal | Keep selected methods | Keep Native methods |

Old file fsync still succeeds after removal. Inherited listeners keep their
own choice. After all handles, maps and programs are released, module unload
succeeds. No rule lookup or epoch comparison is inserted into ordinary I/O.
No latency or instruction-count measurement is claimed.

The preceding KVM runs preserve real setup and cleanup failures: devtmpfs had
already created the device node; the minimal image lacked Unix sockets and
therefore its actual table BTF; and the fixture's permanent sock anchor held
its own module reference, preventing exit. The repairs accept the existing
device, enable Unix sockets, and keep the private anchor under module lifetime
while external socket handles retain their normal code leases.

`make test` passes: 1,709 host tests passed, 16 skipped and 125 guest tests
deselected; 357 compiler cases passed and 198 were unsupported. The complete
log is `results/handle-l7/make-test.log`.

Inputs are under `/workspaces/handle-inputs`; the [config](config.json) and
`experiments/v-linking/l7/prepare_handle_binding.sh` record preparation. The kernel uses
L6's protected source snapshot, based on `b0fb7a37caa5`, plus these handle
changes and the required configuration. Kernel build 15 and the module use
Clang/LLVM/LLD 18.1.3 and the retained pahole 1.31 encoder; the module disables
LTO. This image does not claim execution of other workstreams' concurrent changes.

The rule is verified eBPF. The kernel, control owner and two selected method
bodies are source-built Native staged exceptions. The file alternative is
scoped to read-only lower-file fsync; the socket alternative preserves the
original unsupported-mmap result. The shared-sock owner is a test protocol,
not a claim that ordinary Unix sockets offer independent opens of one
connected endpoint. These controls establish handle binding and lifetime,
not Linux-body verifier admission, general state compatibility, or a
whole-image gain.
