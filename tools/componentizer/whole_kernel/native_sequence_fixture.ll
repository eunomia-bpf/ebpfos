target triple = "bpf"
target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"
@native_sequence_test_key = external global i64

define i64 @barrier(i64 %a) {
 call void asm sideeffect "mfence", "~{memory},~{dirflag},~{fpsr},~{flags}"()
 ret i64 %a
}
define i64 @static_key() {
entry:
 callbr void asm sideeffect "1: .byte 0x0f,0x1f,0x44,0,0\0A.pushsection __jump_table,\22aw\22\0A.balign 8\0A.long 1b - .\0A.long ${1:l} - .\0A.quad ${0:c}\0A.popsection", "i,!i,~{memory}"(ptr @native_sequence_test_key) to label %no [label %yes]
no:
 ret i64 0
yes:
 ret i64 1
}
define i64 @irq_save() {
 %flags=call i64 asm sideeffect "pushfq;popq $0;cli", "=r,~{memory},~{dirflag},~{fpsr},~{flags}"()
 ret i64 %flags
}
define void @irq_restore(i64 %flags) {
 call void asm sideeffect "pushq $0;popfq", "r,~{memory},~{dirflag},~{fpsr},~{flags}"(i64 %flags)
 ret void
}
define i64 @cpuid(i32 %leaf,i32 %subleaf) {
 %v=call {i32,i32,i32,i32} asm sideeffect "cpuid", "={ax},={bx},={cx},={dx},0,2,~{dirflag},~{fpsr},~{flags}"(i32 %leaf,i32 %subleaf)
 %a=extractvalue {i32,i32,i32,i32} %v,0
 %b=extractvalue {i32,i32,i32,i32} %v,1
 %c=extractvalue {i32,i32,i32,i32} %v,2
 %d=extractvalue {i32,i32,i32,i32} %v,3
 %ab=xor i32 %a,%b
 %cd=xor i32 %c,%d
 %abcd=xor i32 %ab,%cd
 %res=zext i32 %abcd to i64
 ret i64 %res
}
define i32 @atomic_add(ptr %p, i32 %inc) {
 %v=call i32 asm sideeffect "lock xaddl $0,$1", "=r,=*m,0,*m,~{memory},~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i32) %p,i32 %inc,ptr elementtype(i32) %p)
 ret i32 %v
}
define i1 @flag_output(i64 %word) {
 %v=call i8 asm sideeffect "btq $$1,$1", "={@ccc},r,~{dirflag},~{fpsr},~{flags}"(i64 %word)
 %r=trunc i8 %v to i1
 ret i1 %r
}
define void @scratch() {
 call void asm sideeffect "movq $$7,%r11", "~{r11},~{dirflag},~{fpsr},~{flags}"()
 ret void
}
define i32 @percpu(ptr %address) {
 %v=call i32 asm sideeffect "movl %gs:$1,$0", "=r,*m,~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i32) %address)
 ret i32 %v
}
define void @alternative() {
 call void asm sideeffect "1:nop;nop;nop;2:\0A.pushsection .altinstr_replacement,\22ax\22\0A3:lfence;4:\0A.popsection\0A.pushsection .altinstructions,\22a\22\0A.long 1b - .\0A.long 3b - .\0A.long 0\0A.byte 2b - 1b\0A.byte 4b - 3b\0A.popsection", "~{memory},~{dirflag},~{fpsr},~{flags}"()
 ret void
}
define i64 @msr(i32 %index) {
 %v=call {i32,i32} asm sideeffect "1:rdmsr;2:\0A.pushsection __ex_table,\22a\22\0A.balign 4\0A.long 1b - .\0A.long 2b - .\0A.long (8 $| (0 << 16))\0A.popsection", "={ax},={dx},{cx},~{dirflag},~{fpsr},~{flags}"(i32 %index)
 %lo=extractvalue {i32,i32} %v,0
 %hi=extractvalue {i32,i32} %v,1
 %l=zext i32 %lo to i64
 %h=zext i32 %hi to i64
 %shift=shl i64 %h,32
 %r=or i64 %l,%shift
 ret i64 %r
}
define i64 @stack_pointer() {
 %v=call i64 asm sideeffect "", "={rsp},~{dirflag},~{fpsr},~{flags}"()
 ret i64 %v
}
define i64 @fixed_scratch(i64 %value) {
 %v=call i64 asm sideeffect "incq $0", "={r11},{r11},~{flags}"(i64 %value)
 ret i64 %v
}
define i8 @port_variable(i16 %port) {
 %v=call i8 asm sideeffect "inb $1,$0", "={ax},N{dx},~{memory}"(i16 %port)
 ret i8 %v
}
define i8 @port_immediate() {
 %v=call i8 asm sideeffect "inb $1,$0", "={ax},N{dx},~{memory}"(i16 128)
 ret i8 %v
}
define i8 @bit_register(i64 %word) {
 %v=call i8 asm sideeffect "btq $2,$1", "={@ccc},r,Ir,~{flags}"(i64 %word,i64 64)
 ret i8 %v
}
define void @atomic_or_byte(ptr %p) {
 call void asm sideeffect "lock orb ${1:b},$0", "=*m,iq,*m,~{memory},~{flags}"(ptr elementtype(i8) %p,i8 1,ptr elementtype(i8) %p)
 ret void
}
define i8 @percpu_flags(ptr %p) {
 %v=call i8 asm sideeffect "decl %gs:$0", "=*m,={@cce},*m,~{memory},~{flags}"(ptr elementtype(i32) %p,ptr elementtype(i32) %p)
 ret i8 %v
}
define i64 @unoptimized(i64 %value) noinline optnone {
 call void asm sideeffect "mfence", "~{memory}"()
 ret i64 %value
}
declare i8 @native_narrow() section ".ksyms"
define i64 @narrow_callee() {
 %v=call i8 @native_narrow()
 %r=zext i8 %v to i64
 ret i64 %r
}
define i64 @prepared_narrow_callee() {
 %v=call i8 @native_narrow()
 %masked=call i8 asm "$0 &= 255", "=r,0"(i8 %v)
 %r=zext i8 %masked to i64
 ret i64 %r
}
define i64 @existing_bpf_inline() {
 %v=call i64 asm sideeffect ".byte 183,0,0,0,7,0,0,0", "={r0}"(), !ebpfos.koperation.func !0
 ret i64 %v
}
!0=!{i32 1}

define i64 @duplicate_fixed_scratch(i64 %value) {
 %v=call i64 asm sideeffect "incq $0", "={r11},{r11},{r11},~{flags}"(i64 %value,i64 %value)
 ret i64 %v
}
define i64 @tied_fixed_scratch(i64 %value) {
 %v=call i64 asm sideeffect "incq $0", "={r11},0,~{flags}"(i64 %value)
 ret i64 %v
}
define i64 @att_variant(i64 %value) {
 %v=call i64 asm "mov$(q $1,$0$| $0,$1$)", "=r,r"(i64 %value)
 ret i64 %v
}
define i64 @intel_variant(i64 %value) {
 %v=call i64 asm inteldialect "mov$(q $1,$0$| $0,$1$)", "=r,r"(i64 %value)
 ret i64 %v
}

; Earlier target passes explicitly identify their assembly dialect.
define i64 @existing_bpf_escape() {
 call void asm sideeffect ".8byte 229 | (1 << 16)", "~{memory}"() #0
 ret i64 7
}
define i64 @existing_bpf_r8() {
 %v=call i64 asm "", "={r8}"() #0
 ret i64 %v
}
attributes #0 = { "bpf.asm" }

; Select a single constraint column for the statement, using actual inputs.
define i64 @constraint_column_register(i64 %value) {
 %v=call i64 asm "movq $1,$0", "={ax}|{dx},I|r"(i64 %value)
 ret i64 %v
}
define i64 @constraint_column_literal() {
 %v=call i64 asm "movq $1,$0", "={ax}|{dx},I|r"(i64 17)
 ret i64 %v
}
define i64 @constraint_column_range() {
 %v=call i64 asm "movq $1,$0", "={ax}|{dx},I|r"(i64 64)
 ret i64 %v
}
define i64 @constraint_column_tied(i64 %value) {
 %v=call i64 asm "incq $0", "={ax}|{dx},0|0,~{flags}"(i64 %value)
 ret i64 %v
}
define i64 @constraint_column_empty(i64 %value) {
 %v=call i64 asm "", "={ax}|{dx},0|0"(i64 %value)
 ret i64 %v
}
define i64 @high_byte(i64 %value) {
 %v=call i64 asm "movzbl ${1:h},${0:k}", "=Q,Q"(i64 %value)
 ret i64 %v
}
define i64 @fixed_high_registers() {
 %v=call {i8,i8,i8,i8} asm sideeffect "addb $4,$0;addb $5,$1;addb $6,$2;addb $7,$3", "={ah},={bh},={ch},={dh},{al},{bl},{cl},{dl},{ah},{bh},{ch},{dh},~{flags}"(i8 3,i8 5,i8 7,i8 11,i8 17,i8 33,i8 65,i8 129)
 %a=extractvalue {i8,i8,i8,i8} %v,0
 %b=extractvalue {i8,i8,i8,i8} %v,1
 %c=extractvalue {i8,i8,i8,i8} %v,2
 %d=extractvalue {i8,i8,i8,i8} %v,3
 %ab=xor i8 %a,%b
 %cd=xor i8 %c,%d
 %all=xor i8 %ab,%cd
 %result=zext i8 %all to i64
 ret i64 %result
}
define i64 @fixed_high_flag_goto(i8 %input) {
entry:
 %values=callbr {i8,i8} asm sideeffect "addb $2,$0;testb $$1,$0;jnz ${4:l}", "={ah},={@ccnz},{al},{ah},!i,~{flags}"(i8 3,i8 %input) to label %no [label %yes]
no:
 %a=extractvalue {i8,i8} %values,0
 %b=extractvalue {i8,i8} %values,1
 %low=zext i8 %a to i64
 %flag=zext i8 %b to i64
 %result=add i64 %low,%flag
 ret i64 %result
yes:
 %c=extractvalue {i8,i8} %values,0
 %d=extractvalue {i8,i8} %values,1
 %high=zext i8 %c to i64
 %taken=zext i8 %d to i64
 %answer=xor i64 %high,%taken
 ret i64 %answer
}
define i64 @fixed_high_registers_intel() {
 %v=call {i8,i8,i8,i8} asm sideeffect inteldialect "add $0,$4;add $1,$5;add $2,$6;add $3,$7", "={ah},={bh},={ch},={dh},{al},{bl},{cl},{dl},{ah},{bh},{ch},{dh},~{flags}"(i8 3,i8 5,i8 7,i8 11,i8 17,i8 33,i8 65,i8 129)
 %a=extractvalue {i8,i8,i8,i8} %v,0
 %b=extractvalue {i8,i8,i8,i8} %v,1
 %c=extractvalue {i8,i8,i8,i8} %v,2
 %d=extractvalue {i8,i8,i8,i8} %v,3
 %ab=xor i8 %a,%b
 %cd=xor i8 %c,%d
 %all=xor i8 %ab,%cd
 %result=zext i8 %all to i64
 ret i64 %result
}
define i64 @legacy_registers(i64 %value) {
 %v=call i64 asm "movq $1,$0", "=R,R"(i64 %value)
 ret i64 %v
}

; The H memory modifier selects the next eight-byte word.
define i64 @memory_high(ptr %pointer) {
 %v=call i64 asm "movq ${1:H},$0", "=r,*m"(ptr elementtype([2 x i64]) %pointer)
 ret i64 %v
}

; callbr results are live on both edges, including fixed scratch and flags.
define i64 @scratch_output_goto(i64 %value) {
 %v=callbr i64 asm sideeffect "incq $0; jmp ${2:l}", "={r11},0,!i,~{flags}"(i64 %value) to label %fall [label %taken]
fall:
 %a=add i64 %v,1
 ret i64 %a
taken:
 %b=add i64 %v,2
 ret i64 %b
}
define i64 @flag_output_goto(i32 %value) {
 %v=callbr i8 asm sideeffect "btl $$0,$1; jmp ${2:l}", "={@ccc},r,!i,~{flags}"(i32 %value) to label %fall [label %taken]
fall:
 %a=zext i8 %v to i64
 ret i64 %a
taken:
 %b=zext i8 %v to i64
 %c=add i64 %b,2
 ret i64 %c
}

define i64 @accumulator_choice64(i64 %value) {
 %result=call i64 asm sideeffect "addq $$5,$0", "=A,0,~{ax},~{flags}"(i64 %value)
 ret i64 %result
}
define i32 @accumulator_choice32(i32 %value) {
 %result=call i32 asm sideeffect "addl $$7,${0:k}", "=A,0,~{dx},~{flags}"(i32 %value)
 ret i32 %result
}

; Wide A is the fixed low/high pair, even when only one word stays live.
define i64 @accumulator_pair_low(i64 %left,i64 %right) {
 %wide=call i128 asm sideeffect "mulq $2", "=A,{ax},r,~{flags}"(i64 %left,i64 %right)
 %low=trunc i128 %wide to i64
 ret i64 %low
}
define i64 @accumulator_pair_high(i64 %left,i64 %right) {
 %wide=call i128 asm sideeffect "mulq $2", "=A,{ax},r,~{flags}"(i64 %left,i64 %right)
 %shift=lshr i128 %wide,64
 %high=trunc i128 %shift to i64
 ret i64 %high
}
define i64 @accumulator_pair_input(i64 %low,i64 %high) {
 %a=zext i64 %low to i128
 %b=zext i64 %high to i128
 %shift=shl i128 %b,64
 %value=or i128 %a,%shift
 %wide=call i128 asm sideeffect "addq $$7,%rax", "=A,0,~{flags}"(i128 %value)
 %lo=trunc i128 %wide to i64
 %upper=lshr i128 %wide,64
 %hi=trunc i128 %upper to i64
 %scaled=mul i64 %hi,3
 %result=xor i64 %lo,%scaled
 ret i64 %result
}
define i64 @wide_general_registers(i64 %low,i64 %high) {
 %a=zext i64 %low to i128
 %b=zext i64 %high to i128
 %shift=shl i128 %b,64
 %value=or i128 %a,%shift
 %wide=call i128 asm sideeffect "addq $$7,$0", "=r,0,~{flags}"(i128 %value)
 %lo=trunc i128 %wide to i64
 %upper=lshr i128 %wide,64
 %hi=trunc i128 %upper to i64
 %result=xor i64 %lo,%hi
 ret i64 %result
}

define void @native_non_gpr_clobbers() {
 call void asm sideeffect "pxor %xmm0,%xmm0", "~{xmm0},~{ymm1},~{zmm2},~{k1},~{mm0},~{st},~{st(1)}"()
 ret void
}
define void @native_non_gpr_clobbers_intel() {
 call void asm sideeffect inteldialect "pxor xmm0,xmm0", "~{xmm0},~{st},~{st(1)}"()
 ret void
}
define void @empty_native_clobbers() {
 call void asm sideeffect "", "~{xmm0},~{AX}"()
 ret void
}
define i64 @empty_compiler_barrier() {
 call void asm sideeffect "", "~{memory},~{dirflag},~{fpsr},~{flags}"()
 ret i64 42
}

define void @vector_value(ptr %input,ptr %output) {
 %v=load <2 x i64>,ptr %input
 %r=call <2 x i64> asm sideeffect "paddq $1,$0", "=x,0"(<2 x i64> %v)
 store <2 x i64> %r,ptr %output
 ret void
}
define void @vector_value_intel(ptr %input,ptr %output) {
 %v=load <2 x i64>,ptr %input
 %r=call <2 x i64> asm sideeffect inteldialect "paddq $0,$1", "=x,0"(<2 x i64> %v)
 store <2 x i64> %r,ptr %output
 ret void
}
define void @vector_words(ptr %input,ptr %output) {
 %v=load <4 x i32>,ptr %input
 %r=call <4 x i32> asm sideeffect "pxor $1,$0", "=x,0"(<4 x i32> %v)
 store <4 x i32> %r,ptr %output
 ret void
}
define void @float_value(ptr %input,ptr %output) {
 %v=load float,ptr %input
 %r=call float asm sideeffect "xorps $1,$0", "=x,0"(float %v)
 store float %r,ptr %output
 ret void
}
define void @double_value(ptr %input,ptr %output) {
 %v=load double,ptr %input
 %r=call double asm sideeffect "xorpd $1,$0", "=x,0"(double %v)
 store double %r,ptr %output
 ret void
}
define void @fixed_vector_value(ptr %input,ptr %output) {
 %v=load <2 x i64>,ptr %input
 %r=call <2 x i64> asm sideeffect "paddq $1,$0", "={xmm3},0"(<2 x i64> %v)
 store <2 x i64> %r,ptr %output
 ret void
}
define void @mmx_value(ptr %input,ptr %output) {
 %v=load <2 x i32>,ptr %input
 %r=call <2 x i32> asm sideeffect "pxor $1,$0", "=y,0"(<2 x i32> %v)
 store <2 x i32> %r,ptr %output
 ret void
}
define void @wide_vector_value(ptr %input,ptr %output) {
 %v=load <4 x i64>,ptr %input
 %r=call <4 x i64> asm sideeffect "vpaddq $1,$0,$0", "=x,0"(<4 x i64> %v)
 store <4 x i64> %r,ptr %output
 ret void
}
define void @early_vector_value(ptr %left,ptr %right,ptr %output) {
 %a=load <2 x i64>,ptr %left
 %b=load <2 x i64>,ptr %right
 %r=call <2 x i64> asm sideeffect "movdqu $1,$0; paddq $2,$0", "=&x,x,x,~{xmm0}"(<2 x i64> %a,<2 x i64> %b)
 store <2 x i64> %r,ptr %output
 ret void
}
define void @byte_vector_value(ptr %input,ptr %output) {
 %v=load <16 x i8>,ptr %input
 %r=call <16 x i8> asm sideeffect "paddb $1,$0", "=x,0"(<16 x i8> %v)
 store <16 x i8> %r,ptr %output
 ret void
}
define void @zmm_value(ptr %input,ptr %output) {
 %v=load <8 x i64>,ptr %input
 %r=call <8 x i64> asm sideeffect "vpaddq $1,$0,$0", "=v,0"(<8 x i64> %v)
 store <8 x i64> %r,ptr %output
 ret void
}
define void @evex_value(ptr %input,ptr %output) {
 %v=load <2 x i64>,ptr %input
 %r=call <2 x i64> asm sideeffect "vpxorq $1,$0,$0", "={xmm31},0"(<2 x i64> %v)
 store <2 x i64> %r,ptr %output
 ret void
}

define void @repeated_vector_inputs(ptr %input) {
 %v=load float,ptr %input
 call void asm sideeffect "nop", "x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x"(float %v,float %v,float %v,float %v,float %v,float %v,float %v,float %v,float %v,float %v,float %v,float %v,float %v,float %v,float %v,float %v,float %v,float %v,float %v,float %v)
 ret void
}

define void @equivalent_vector_inputs(ptr %input) {
 %bits=load i32,ptr %input
 %a0=add i32 %bits,0
 %v0=bitcast i32 %a0 to float
 %a1=add i32 %bits,0
 %v1=bitcast i32 %a1 to float
 %a2=add i32 %bits,0
 %v2=bitcast i32 %a2 to float
 %a3=add i32 %bits,0
 %v3=bitcast i32 %a3 to float
 %a4=add i32 %bits,0
 %v4=bitcast i32 %a4 to float
 %a5=add i32 %bits,0
 %v5=bitcast i32 %a5 to float
 %a6=add i32 %bits,0
 %v6=bitcast i32 %a6 to float
 %a7=add i32 %bits,0
 %v7=bitcast i32 %a7 to float
 %a8=add i32 %bits,0
 %v8=bitcast i32 %a8 to float
 %a9=add i32 %bits,0
 %v9=bitcast i32 %a9 to float
 %a10=add i32 %bits,0
 %v10=bitcast i32 %a10 to float
 %a11=add i32 %bits,0
 %v11=bitcast i32 %a11 to float
 %a12=add i32 %bits,0
 %v12=bitcast i32 %a12 to float
 %a13=add i32 %bits,0
 %v13=bitcast i32 %a13 to float
 %a14=add i32 %bits,0
 %v14=bitcast i32 %a14 to float
 %a15=add i32 %bits,0
 %v15=bitcast i32 %a15 to float
 %a16=add i32 %bits,0
 %v16=bitcast i32 %a16 to float
 %a17=add i32 %bits,0
 %v17=bitcast i32 %a17 to float
 %a18=add i32 %bits,0
 %v18=bitcast i32 %a18 to float
 %a19=add i32 %bits,0
 %v19=bitcast i32 %a19 to float
 call void asm sideeffect "nop", "v,v,v,v,v,v,v,v,v,v,v,v,v,v,v,v,v,v,v,v"(float %v0,float %v1,float %v2,float %v3,float %v4,float %v5,float %v6,float %v7,float %v8,float %v9,float %v10,float %v11,float %v12,float %v13,float %v14,float %v15,float %v16,float %v17,float %v18,float %v19)
 ret void
}

define void @x87_abs(ptr %input,ptr %output) {
 %v=load double,ptr %input
 %r=call double asm sideeffect "fabs", "={st},0"(double %v)
 store double %r,ptr %output
 ret void
}
define void @x87_add(ptr %left,ptr %right,ptr %output) {
 %a=load double,ptr %left
 %b=load double,ptr %right
 %r=call double asm sideeffect "faddp", "={st},0,{st(1)},~{st(1)}"(double %a,double %b)
 store double %r,ptr %output
 ret void
}
define void @x87_generic(ptr %left,ptr %right,ptr %output) {
 %a=load double,ptr %left
 %b=load double,ptr %right
 %r=call double asm sideeffect "fadd $2,$0", "=&{st},0,f"(double %a,double %b)
 store double %r,ptr %output
 ret void
}
define void @x87_push(ptr %input,ptr %output) {
 %a=load double,ptr %input
 %r=call double asm sideeffect "fld $1", "=&{st},f"(double %a)
 store double %r,ptr %output
 ret void
}
define void @x87_alias_outputs(ptr %output) {
 %r=call {float,double} asm sideeffect "fldpi", "={st},={st}"()
 %a=extractvalue {float,double} %r,0
 %b=extractvalue {float,double} %r,1
 store float %a,ptr %output
 %p=getelementptr i8,ptr %output,i64 8
 store double %b,ptr %p
 ret void
}
define void @x87_extended(ptr %input,ptr %output) {
 %a=load x86_fp80,ptr %input
 %r=call x86_fp80 asm sideeffect "fabs", "={st},0"(x86_fp80 %a)
 store x86_fp80 %r,ptr %output
 ret void
}
define void @x87_extended_goto(ptr %input,ptr %output,i64 %flag) {
entry:
 %a=load x86_fp80,ptr %input
 %r=callbr x86_fp80 asm sideeffect "fabs; testq $$1,$2; jnz ${3:l}", "={st},0,r,!i,~{flags}"(x86_fp80 %a,i64 %flag)
 to label %fallthrough [label %join]
fallthrough:
 br label %join
join:
 %v=phi x86_fp80 [%r,%entry],[%r,%fallthrough]
 store x86_fp80 %v,ptr %output
 ret void
}

define void @x87_repeated_extended(ptr %input) {
 %v=load x86_fp80,ptr %input
 call void asm sideeffect "nop", "f,f,f,f,f,f,f,f,f,f"(x86_fp80 %v,x86_fp80 %v,x86_fp80 %v,x86_fp80 %v,x86_fp80 %v,x86_fp80 %v,x86_fp80 %v,x86_fp80 %v,x86_fp80 %v,x86_fp80 %v)
 ret void
}

define i64 @x87_input_goto(ptr %input,i64 %flag) {
entry:
 %v=load double,ptr %input
 callbr void asm sideeffect "ftst; testq $$1,$1; jnz ${2:l}", "{st},r,!i,~{flags}"(double %v,i64 %flag)
 to label %even [label %odd]
even:
 ret i64 0
odd:
 ret i64 1
}

define void @aligned_transfer_goto(ptr %input,ptr %output,i64 %flag) {
entry:
 %local=alloca i64,align 32
 store i64 %flag,ptr %local
 call void asm sideeffect "incq $0", "=*m,*m,~{flags}"(ptr elementtype(i64) %local,ptr elementtype(i64) %local)
 %v=load <2 x i64>,ptr %input
 %r=callbr <2 x i64> asm sideeffect "paddq $1,$0; xorq %r12,%r12; testq $$1,$2; jnz ${4:l}", "=x,x,r,0,!i,~{r12},~{flags}"(<2 x i64> <i64 17,i64 31>,i64 %flag,<2 x i64> %v)
 to label %even [label %odd]
even:
 store <2 x i64> %r,ptr %output
 ret void
odd:
 store <2 x i64> %r,ptr %output
 ret void
}

define i64 @indirect_call(ptr %target,i64 %value) {
 %pair=call {i64,i64} asm sideeffect "call ${2:A}", "={ax},={di},r,1,~{cx},~{dx},~{si},~{r8},~{r9},~{r10},~{r11},~{flags},~{memory}"(ptr %target,i64 %value)
 %r=extractvalue {i64,i64} %pair,0
 ret i64 %r
}
define void @register_prefix(i64 %value) {
 call void asm sideeffect ".pushsection .rodata.prefix,\22a\22; .asciz \22${0:A} ${0:c} ${0:P}\22; .popsection", "{ax}"(i64 %value)
 ret void
}
define void @vector_register_prefix(ptr %input) {
 %v=load double,ptr %input
 call void asm sideeffect ".pushsection .rodata.prefix,\22a\22; .asciz \22${0:A} ${0:c} ${0:P}\22; .popsection", "{xmm3}"(double %v)
 ret void
}
define void @x87_register_prefix(ptr %input) {
 %v=load double,ptr %input
 call void asm sideeffect ".pushsection .rodata.prefix,\22a\22; .asciz \22${0:A} ${0:c} ${0:P}\22; .popsection", "{st}"(double %v)
 ret void
}
define i64 @modifier_fallback(i64 %a,i64 %b,i64 %c) {
 %r=call i64 asm sideeffect "addq ${1:c},$0; xorq ${2:P},$0", "=&r,r,r,0,~{flags}"(i64 %b,i64 %c,i64 %a)
 ret i64 %r
}
define void @immediate_modifiers() {
 call void asm sideeffect ".pushsection .rodata.modifiers,\22a\22; .asciz \22${0:b} ${0:h} ${0:w} ${0:k} ${0:q} ${0:V} ${0:x} ${0:t} ${0:g}\22; .popsection", "i"(i64 37)
 ret void
}
define void @immediate_modifiers_intel() {
 call void asm sideeffect inteldialect ".pushsection .rodata.modifiers,\22a\22; .asciz \22${0:b} ${0:h} ${0:w} ${0:k} ${0:q} ${0:V} ${0:x} ${0:t} ${0:g}\22; .popsection", "i"(i64 37)
 ret void
}
