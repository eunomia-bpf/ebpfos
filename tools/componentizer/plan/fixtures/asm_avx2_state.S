/* SPDX-License-Identifier: GPL-2.0-only */
.text
.globl avx2_state
.type avx2_state,@function
avx2_state:
 pushq %rbp
 movq %rsp,%rbp
 subq $32,%rsp
 andq $-16,%rsp
 movq $0,%r10
.Lfirst_fill:
 movq %rcx,(%rsp,%r10)
 addq $8,%r10
 cmpq $16,%r10
 jb .Lfirst_fill
.Lsecond_fill:
 movq %rcx,(%rsp,%r10)
 addq $8,%r10
 cmpq $32,%r10
 jb .Lsecond_fill
 vmovdqu (%rdi),%ymm0
 vmovdqu (%rsi),%ymm1
 testq %r8,%r8
 jnz .Lsaturated
 vpalignr $17,%ymm1,%ymm0,%ymm2
 vmovdqu %ymm2,32(%rdx)
 vperm2i128 $0x31,%ymm1,%ymm0,%ymm2
 vmovdqu %ymm2,64(%rdx)
 vpslld $31,%ymm0,%ymm2
 vmovdqu %ymm2,128(%rdx)
 vpsrld $31,%ymm0,%ymm2
 vmovdqu %ymm2,160(%rdx)
 vpsllq $63,%ymm0,%ymm2
 vmovdqu %ymm2,192(%rdx)
 vpsrlq $63,%ymm0,%ymm2
 vmovdqu %ymm2,224(%rdx)
 jmp .Lcommon
.Lsaturated:
 vpalignr $32,%ymm1,%ymm0,%ymm2
 vmovdqu %ymm2,32(%rdx)
 vperm2i128 $0x88,%ymm1,%ymm0,%ymm2
 vmovdqu %ymm2,64(%rdx)
 vpslld $32,%ymm0,%ymm2
 vmovdqu %ymm2,128(%rdx)
 vpsrld $32,%ymm0,%ymm2
 vmovdqu %ymm2,160(%rdx)
 vpsllq $64,%ymm0,%ymm2
 vmovdqu %ymm2,192(%rdx)
 vpsrlq $64,%ymm0,%ymm2
 vmovdqu %ymm2,224(%rdx)
.Lcommon:
 vmovdqu (%rdi),%ymm0
 vmovdqu (%rsi),%ymm1
 vpshufd $0x1b,%ymm0,%ymm2
 vmovdqu %ymm2,96(%rdx)
 vpaddd %ymm1,%ymm0,%ymm2
 vmovdqu %ymm2,256(%rdx)
 vmovdqu (%rdi),%ymm0
 vpaddd (%rsi),%ymm0,%ymm2
 vmovdqu %ymm2,288(%rdx)
 vmovdqu (%rdi),%ymm0
 vmovdqu (%rsi),%ymm1
 vpor %ymm1,%ymm0,%ymm2
 vmovdqu %ymm2,320(%rdx)
 vmovdqu (%rdi),%ymm0
 vmovdqu (%rsi),%ymm1
 vpxor %ymm1,%ymm0,%ymm2
 vmovdqu %ymm2,352(%rdx)
 vmovdqu (%rdi),%ymm0
 vpshufd $0xb1,%xmm0,%xmm0
 vmovdqu %ymm0,384(%rdx)
 movq %rcx,%r10
 andq $3,%r10
 shlq $3,%r10
 movq (%rsp,%r10),%rax
 movq %rax,440(%rdx)
 testq %rcx,%rcx
 stc
 rorxq $17,%rcx,%rax
 movq %rax,416(%rdx)
 rorxl $31,%ecx,%eax
 movq %rax,424(%rdx)
 movq $1,%r10
 jo .Lbad_flags
 jnc .Lbad_flags
 jnz .Lnonzero
 movq $5,%r10
.Lnonzero:
 jns .Lflags_done
 orq $8,%r10
 jmp .Lflags_done
.Lbad_flags:
 movq $0,%r10
.Lflags_done:
 movq %r10,432(%rdx)
 /* A four-byte displacement on the caller's aligned output must remain
  * pointer arithmetic after LLVM optimization. The later byte shuffle
  * overwrites bytes 0..31, leaving the last word of this store observable. */
 vmovdqu (%rdi),%ymm0
 vmovdqu %ymm0,4(%rdx)
 vzeroupper
 movq %rbp,%rsp
 popq %rbp
 retq
.size avx2_state,.-avx2_state

/* Keep the dynamic shuffle in a separate computational subprogram. The
 * family test checks both bodies; their BPF frames are ordinary call frames. */
.globl avx2_shuffle
.type avx2_shuffle,@function
avx2_shuffle:
 vmovdqu (%rdi),%ymm0
 vmovdqu (%rsi),%ymm1
 vpshufb %ymm1,%ymm0,%ymm2
 vmovdqu %ymm2,(%rdx)
 /* Consecutive shuffles share private scratch while retaining their
  * earlier results. Exercise destination/mask and destination/data aliases. */
 vpshufb %ymm2,%ymm0,%ymm2
 vmovdqu %ymm2,448(%rdx)
 vpshufb %ymm1,%ymm2,%ymm2
 vpshufb %ymm1,%ymm2,%ymm2
 vpshufb %ymm1,%ymm2,%ymm2
 vpshufb %ymm1,%ymm2,%ymm2
 vpshufb %ymm1,%ymm2,%ymm2
 vpshufb %ymm1,%ymm2,%ymm2
 vpshufb %ymm1,%ymm2,%ymm2
 vpshufb %ymm1,%ymm2,%ymm2
 vpshufb %ymm1,%ymm2,%ymm2
 vpshufb %ymm1,%ymm2,%ymm2
 vmovdqu %ymm2,480(%rdx)
 vzeroupper
 retq
.size avx2_shuffle,.-avx2_shuffle
.section .note.GNU-stack,"",@progbits
