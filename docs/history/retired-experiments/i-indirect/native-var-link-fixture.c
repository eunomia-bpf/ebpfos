// SPDX-License-Identifier: GPL-2.0-only
// Fixed host metadata diagnostic, not replacement kernel code.
extern unsigned long assembly_scalar;
extern unsigned long assembly_short;
extern unsigned long assembly_alias;
extern unsigned long short_alias;
extern unsigned long percpu_alias;
extern void *assembly_pointer;
extern unsigned long missing_weak __attribute__((weak));
extern long defined_nonlto;
volatile long defined_lto = 11;
volatile unsigned long percpu_backing __attribute__((section(".data..percpu"))) = 0;

__asm__(".pushsection .data.no_dwarf,\"aw\"\n"
        ".p2align 3\n.globl assembly_scalar\n.type assembly_scalar,@object\n"
        ".size assembly_scalar,8\nassembly_scalar: .quad 9\n"
        ".globl assembly_pointer\n.type assembly_pointer,@object\n"
        ".size assembly_pointer,8\nassembly_pointer: .quad 0\n"
        ".globl assembly_short\n.type assembly_short,@object\n"
        ".size assembly_short,1\nassembly_short: .byte 0\n.popsection\n");
__asm__(".globl assembly_alias\n.set assembly_alias,defined_lto\n"
        ".type assembly_alias,@object\n.size assembly_alias,0\n"
        ".globl short_alias\n.set short_alias,assembly_short\n"
        ".type short_alias,@object\n.size short_alias,0\n"
        ".globl percpu_alias\n.set percpu_alias,percpu_backing\n"
        ".type percpu_alias,@object\n.size percpu_alias,0\n");

int main(void)
{
    unsigned long sum = assembly_scalar + defined_lto + defined_nonlto + assembly_alias;
    if (&missing_weak) sum += missing_weak;
    __asm__ volatile("" : : "r"(&assembly_short), "r"(&short_alias), "r"(&percpu_alias));
    return sum != 44 || assembly_pointer != 0;
}
