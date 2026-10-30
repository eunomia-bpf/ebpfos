# Loading and exporting native sequences

The [version 1 object format](native-sequence.md) is produced by LLVM. The
normal verifier rejects its marker with `native sequence requires the
privileged trusted kernel tier; x86 bytes are not verified`. A successful
`BPF_F_TRUSTED_KERNEL` load keeps the existing trusted program tier. Its
administrator privilege and component requirements are unchanged.
The JIT core requires an architecture to emit a marker directly; a record
offset can never be used as a helper address or interpreter operation.

`BPF_PROG_LOAD.native_seqs` and `native_seqs_size` carry the object's
`.bpf.native` bytes. The corresponding libbpf load options have the same
names. Object loading and cloning pass the section automatically. Each
marker receives a separate record before verifier rewriting, so moving one
instance adjusts its own goto deltas. Subprograms borrow the root program's
records until their JIT images have been released.

The x86 JIT reads the embedded ELF, resolves native symbols through kallsyms,
and retains module references for their lifetime. Its inline `.text` bytes
remain at the marker. Other allocated sections are merged by ELF name, type,
flags and alignment. The JIT
preserves the declared r10/r11/r12 scratch clobbers in reserved frame slots,
without changing flags or the stack pointer within the sequence. Goto exits use an out-of-line
restore followed by a direct jump to the final BPF label. An `align-stack`
sequence uses the existing native frame contract and its normal prologue's
alignment. The JIT rejects the sequence when that contract is absent. It
reserves no hidden stack area or per-statement stack adjustment for the asm.
An operand bound directly to the BPF frame pointer also needs the fixed RBP
layout; the JIT rejects that binding when C4 uses R12 for a realigned frame.
The current compiler uses the existing incoming-frame alias for native RBP/EBP
and materializes aligned local addresses into allocated registers. It protects
those address registers through result captures before register allocation.
Older records embedding the local-frame register still encounter that actual
JIT limitation. No record layout or JIT byte rewrite is added.

Native-sequence programs use Linux's shared module section allocator and
architecture finalizer, with the normal BPF JIT memory charge. The generated
ELF has no module name in the module namespace. Its section addresses join
Linux's existing address lookup while its owner is alive, so exception
lookup and unwind data use the ordinary readers. Standard section notifiers
register patch sites before the text becomes executable. Linux then applies
its normal text, read-only data and writable data permissions. Section
retirement waits for references and RCU readers before releasing storage and
native symbol owners. The JIT has no list of patch-section kinds and adds no
call-path check, interpreter or separate code cache.
Runtime section loading currently requires `CONFIG_MODULES`; without that
shared allocator the JIT reports an emission failure. The generated image
also follows the ordinary ftrace initialization and retirement steps.

A1 export retains the original sequence records in a non-allocated
`.bpf.aot.native` section. Its little-endian header is four u32 values:
magic `0x314a534e` (`NSJ1`), version 1, sequence count and reserved zero.
Each sequence then has four u32 values (rewritten BPF instruction index,
record byte size, ELF section count and goto count), one u32 JIT offset per
ELF section (`U32_MAX` for an unemitted section), one u32 final JIT target
offset per goto, and the complete version 1 record. The offsets refer to
the export's `.text` section.

`tools/aot/native_sequence.py`, called by A1's existing object finisher,
copies the allocated sections and their RELA records into the final object.
It binds inline text and goto symbols to the JIT's recorded locations and
keeps ordinary native symbols unresolved for the final kernel link. Side
section locations in the original text become INT3 padding, preserving
every JIT branch displacement. These gaps remain padding, with no added
executed instruction. Linux's normal linker and boot/module patchers receive
the original section records, including unknown allocated sections and
non-allocated annotation payloads with their relocations. The AOT
producer fills every gap with INT3 so objtool cannot mistake zero padding for
instructions. Symbolic fields stay unresolved until the final ELF link.

The final AOT link retains every selector already supplied by Linux's linker
script. Allocated inputs without a selector join its text, read-only data,
writable data or BSS output according to their ELF flags and type. This keeps
unknown assembly storage inside the kernel reservation and its zeroing range;
otherwise a NOBITS orphan can sit beyond the reserved image and fault at boot.
Input bytes, section records and relocations are unchanged. The shared linker
wrapper applies this placement to native and compiled inputs alike.

The current x86 relocation forms are absolute 64/32/32S and PC-relative
64/32/PLT32. Other forms fail in the JIT with their actual relocation type.
The focused fixture and its native comparisons are driven by
`python3 -m tools.aot.native_sequence_probe`; host ELF-link diagnostics are
in `tools/aot/test_native_sequence.py`. The fixture also covers separate
records sharing a symbol, an unknown writable section, an auxiliary text
section, an external PC-relative reference and automatic libbpf object
loading. Host checks alone are not execution evidence.
An assembly statement may have empty inline text and still define allocated
sections used by another statement. The same merge path preserves those
records; it never requires an instruction in the statement's `.text`.
