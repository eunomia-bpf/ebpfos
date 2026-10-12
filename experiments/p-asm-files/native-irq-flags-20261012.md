# Original IRQ flags boundary

Raw: `results/p-native-irq-flags-20261012/` (compressed, retained).
[Key CSV](native-irq-flags-20261012.csv).

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Register existing `native_save_fl` through the shared native list | 0; WK pending | Original ELF/BTF, registration compilation and original-header import/BPF relocation pass; registered-image KVM differential pending |

The retained thirteen-entry image already contains the original seven-byte
`.noinstr.text` body from `arch/x86/kernel/irqflags.S`, with a matching
no-argument unsigned 64-bit prototype. It has no entry-instrumentation call.
The new source table registers fourteen entries; the declared 169-name set
is unchanged. No body, prototype, compiler rule or verifier is rewritten.
This supplies the flags-read boundary for the IRQ family; the 86 CLI/42 STI
failures still need their complete source execution-context boundaries.
SC/WK must build the registered image and measure callers; no guest or image
was built here. The existing queued thirteen-entry image remains unchanged.

Failed diagnostics are retained: an older cached importer rejects the current
list macro; the image's static libbpf archive is not PIC, and the default shared
link name is absent. The frozen SC importer with the existing shared libbpf
imports the source header call and emits its BPF kfunc relocation. Kernel
`6c3903a85` changes only the list and is pushed on its existing `ebpfos/v7.1.8`
branch before the parent gitlink; the initial `main` push target failed.
