# Object-format fixture; never executed by the host test.
.text
# The generic input is bound to BPF r1, hence native RDI.
movq %rdi, %rax
.Lkey_site:
.byte 0x0f, 0x1f, 0x44, 0x00, 0x00
.pushsection __jump_table,"aw"
.balign 8
.long .Lkey_site - .
.long __bpf_native_goto_0 - .
.quad native_sequence_test_key
.popsection
.Lold:
nop
nop
nop
.Lold_end:
.pushsection .altinstr_replacement,"ax"
.Lreplacement:
lfence
.Lreplacement_end:
.popsection
.pushsection .altinstructions,"a"
.long .Lold - .
.long .Lreplacement - .
.long 0
.byte .Lold_end - .Lold
.byte .Lreplacement_end - .Lreplacement
.popsection
mfence
.Lfault:
movq (%rdi), %rax
.Lfixup:
.pushsection __ex_table,"a"
.balign 4
.long .Lfault - .
.long .Lfixup - .
.long 1
.popsection
