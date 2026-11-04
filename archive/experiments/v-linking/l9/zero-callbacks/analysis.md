# Retain callback views declared with zero-length arrays

Question: does automatic binding retain a GNU zero-length callback-array view
when its holder supplies the actual initialized storage?

Setup: the existing callback fixture places a bounded callback array and a
zero-length alias in the same union. The actual allocation, initializer and
ordinary method calls stay the same. The shared Source field walker previously
treated a zero count as a fixed empty array, dropping its callback paths even
though the Native BTF field resolver already supports allocation-backed tails.
The earlier reader reproduces that omission in the focused unit test.

The existing Source walker now records the tail position of zero-length arrays
and uses the concrete allocation for their indices, as it already does for an
unspecified array bound. A non-tail empty member cannot claim the next field's
storage. Fixed array dimensions retain their declared bounds. This changes
discovery metadata, without creating a separate field walker or changing any
function body, owner interface, instruction, patch entry or padding.

The real KVM run uses retained LINK Linux 7.1.8 #52, compiled with Ubuntu
Clang/LLD 18.1.3. The existing fixture module is built through Kbuild with the
same Native encoder and normalizer. Source preparation consumes that module's
actual linked ELF and configured frontend command. The shared component reader,
lowering, storage binder, packager and modified upstream LLVM BPF backend emit
the selected method. The retained compiler-entry convention and loader match
this guest; the run does not test unfinished protocol changes in the shared
checkout. Config and exact commands are in `config.json`.

| Focused control | Result | Raw evidence |
|---|---|---|
| Earlier Source reader | Zero-length callback aliases omitted | `results/autobind-l9/zero-callbacks/before-unit.log` |
| Backed zero-length aliases and physical offsets | Pass | `results/autobind-l9/zero-callbacks/focused-unit.log` |
| Embedded non-tail empty members | Adjacent callbacks remain separate | Same unit log |
| Existing flexible, fixed, BTF and Source controls | Pass | Same unit log |
| Shared Source preparation | Emitted | `results/autobind-l9/zero-callbacks/preparation.log` |
| Native zero-length field paths through the default mapping | Verified eBPF; pass | `results/autobind-l9/zero-callbacks/image-kvm/image/run/` |
| Other method and original table address | Native behavior retained | Same guest |
| Detach and module release | Native behavior restored; pass | Same guest |
| Invalid field and conflicting zero-length alias | No publication or workload; Native behavior retained | Same guest |

The guest consumes every automatically discovered alias, including the
zero-length paths. Its conflicting-object control targets a zero-length path
directly. Selecting the changed method yields the expected Source result;
the other method retains its Native result. No object owner registers a field
or adopts a replacement API.

Limits: this establishes contained, initialized holder storage. It supplies
neither dynamic allocation capacity nor write authority. It does not solve
arbitrary mutable bindings, preinitialized or reused deferred-work inheritance,
complete graph reclamation, or the full ext4/socket/scheduler/workqueue L9
acceptance result. No full suite, coverage measurement or instruction-parity
claim is made. L5 remains after L9.

Conclusion: zero-length callback views now use the shared concrete-allocation
rule for automatic discovery and publish through the existing per-view mapping.
