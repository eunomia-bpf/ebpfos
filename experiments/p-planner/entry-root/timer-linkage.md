# Timer root: BTF linkage and nested pointer provenance

I rebuilt the saved matching-source `hrtimer_active` closure with LLVM 18.1.3
and the current image's compiler-barrier KOperation FUNC ID 67337. A checked
array-map value has the 80-byte size of this image's `struct hrtimer`. The
entry calls the unchanged Linux source function with that map value.

Two BPF objects have identical `.text` and `syscall` bytes. Their
`hrtimer_active` BTF FUNC linkage differs: global (1) versus static (0). The
local object also has a local ELF symbol. LLVM 18's IR linkage change alone
left BTF global, so the local build corrects the function's LLVM debug
subprogram flag before BTF emission. This changes linkage metadata, not BPF
instructions or verifier settings.

Both objects were submitted by the same loader in a real four-vCPU KVM guest
running image SHA-256
`e2f872422404b6d95ef3100eb14158de5711013e5cd8c0ac3fd77316e10bd04a`:

| BTF linkage | First verifier stop | Processed instructions |
| --- | --- | ---: |
| Global | `R1 invalid mem access 'mem_or_null'` at `timer->base` | 12 |
| Static | `R2 invalid mem access 'scalar'` at the next `base->...` load | 11 |

For the global subprogram, the verifier validates its parameter independently
as generic nullable memory and rejects the first load. For the static
subprogram, it carries the caller's checked `map_value` provenance through the
call and accepts that load. The pointer *stored inside* the map value becomes
a scalar, so the next dereference is correctly rejected. An 80-byte map value
does not supply a typed live `hrtimer_clock_base` pointer, timer ownership, or
the synchronization needed for the source retry loop. No program was admitted
or executed, and no takeover occurred. Arena compat provides isolation, not
verification.

Build scripts are `build-timer-current.sh` and `run-timer-current.sh` in this
directory. Raw IR, BPF objects, BTF linkage reader/output, byte comparison,
initramfs images, build logs and full guest logs are under
`results/p-timer-root-20261002/` and
`results/p-timer-root-internal-20261002/`. The fixed 139-candidate loop was
not rerun: 35 BPF ELFs, zero verifier admissions, zero takeovers. A real route
must bind a live typed root and represent nested pointer relationships with
arena state or handles; private closure linkage is necessary for this map
provenance test but does not establish those semantics.
