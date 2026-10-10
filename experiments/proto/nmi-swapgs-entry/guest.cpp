// SPDX-License-Identifier: GPL-2.0
using u64 = unsigned long long;
using u32 = unsigned;
constexpr u64 KERNEL_BASE = 0x30000, OTHER_BASE = 0x60000;
struct Cell {
 u64 calls, active_kernel, active_other, swaps, wrong_owner, restore_errors;
 u64 saved_cpl_errors, irq_enabled, sequence_errors, before, selected, after;
};
static Cell cells[2][4];
static volatile unsigned mode, stage, delivered;
static void out(char c) { asm volatile("outb %0,$0xe9" : : "a"(c)); }
static void text(const char *s) { while (*s) out(*s++); }
static void number(u64 n) {
 char b[24]; unsigned k = 0;
 do { b[k++] = char('0' + n % 10); n /= 10; } while (n);
 while (k) out(b[--k]);
}
static void field(const char *name, u64 value) { text(" "); text(name); text("="); number(value); }
static u64 gs_base() {
 u32 a, d; asm volatile("rdmsr" : "=a"(a), "=d"(d) : "c"(0xc0000101u));
 return (u64(d) << 32) | a;
}
static u64 gs_value() { u64 n; asm volatile("mov %%gs:0,%0" : "=r"(n) : : "memory"); return n; }
static void swap() { asm volatile("swapgs" : : : "memory"); }
extern "C" void nmi_body(u64 saved_cs) {
 Cell &c = cells[mode][stage];
 u64 flags; asm volatile("pushfq; popq %0" : "=r"(flags));
 c.before = gs_base();
 c.active_kernel += c.before == KERNEL_BASE; c.active_other += c.before == OTHER_BASE;
 bool switched = mode == 0 ? (saved_cs & 3) != 0 : c.before != KERNEL_BASE;
 if (switched) { swap(); c.swaps++; }
 c.selected = gs_value(); c.wrong_owner += c.selected != KERNEL_BASE;
 if (switched) swap();
 c.after = gs_base();
 c.restore_errors += c.after != c.before || gs_value() != c.before;
 c.saved_cpl_errors += (saved_cs & 3) != 0;
 c.irq_enabled += (flags & 512) != 0;
 c.sequence_errors += c.before != ((stage == 1 || stage == 2) ? OTHER_BASE : KERNEL_BASE);
 c.calls++; delivered++;
}
extern "C" void nmi_entry();
/* Preserve every GPR, align the native C++ call, then return through the real
 * interrupt frame. Saved CS is 8 bytes after RIP in the hardware frame. */
asm(".text\n.global nmi_entry\n.type nmi_entry,@function\nnmi_entry:\n"
 "push %rax\npush %rbx\npush %rcx\npush %rdx\npush %rsi\npush %rdi\npush %rbp\n"
 "push %r8\npush %r9\npush %r10\npush %r11\npush %r12\npush %r13\npush %r14\npush %r15\n"
 "mov 128(%rsp),%rdi\nmov %rsp,%rbx\nand $-16,%rsp\ncld\ncall nmi_body\nmov %rbx,%rsp\n"
 "pop %r15\npop %r14\npop %r13\npop %r12\npop %r11\npop %r10\npop %r9\npop %r8\n"
 "pop %rbp\npop %rdi\npop %rsi\npop %rdx\npop %rcx\npop %rbx\npop %rax\niretq\n"
 ".size nmi_entry,.-nmi_entry\n");
struct __attribute__((packed)) Gate {
 unsigned short low, selector; unsigned char ist, type; unsigned short middle;
 u32 high, zero;
};
struct __attribute__((packed)) Descriptor { unsigned short limit; u64 base; };
static void request(unsigned point, unsigned &errors) {
 stage = point;
 unsigned before = delivered;
 u64 original = gs_value();
 unsigned char code = static_cast<unsigned char>(mode * 4 + point);
 asm volatile("outb %0,$0xea" : : "a"(code) : "memory");
 errors += delivered != before + 1 || gs_value() != original;
}
extern "C" __attribute__((section(".entry"))) void _start() {
 *reinterpret_cast<volatile u64 *>(KERNEL_BASE) = KERNEL_BASE;
 *reinterpret_cast<volatile u64 *>(OTHER_BASE) = OTHER_BASE;
 asm volatile("wrmsr" : : "c"(0xc0000102u), "a"(u32(OTHER_BASE)), "d"(0u) : "memory");
 auto *idt = reinterpret_cast<Gate *>(0x9000);
 u64 handler = reinterpret_cast<u64>(nmi_entry);
 Gate gate = { static_cast<unsigned short>(handler), 8, 0, 0x8e,
               static_cast<unsigned short>(handler >> 16), u32(handler >> 32), 0 };
 idt[2] = gate;
 Descriptor descriptor = { 4095, 0x9000 };
 asm volatile("lidt %0; cli" : : "m"(descriptor) : "memory");
 unsigned errors = 0;
 for (unsigned m = 0; m < 2; m++) {
  mode = m;
  for (unsigned round = 0; round < 32; round++) {
   request(0, errors); swap(); request(1, errors);
   request(2, errors); swap(); request(3, errors);
  }
 }
 unsigned wrong = 0;
 for (unsigned m = 0; m < 2; m++) for (unsigned s = 0; s < 4; s++) {
  const auto &c = cells[m][s];
  unsigned expected_wrong = m == 0 && (s == 1 || s == 2) ? 32 : 0;
  unsigned expected_swaps = m == 1 && (s == 1 || s == 2) ? 32 : 0;
  errors += c.calls != 32 || c.wrong_owner != expected_wrong || c.swaps != expected_swaps ||
            c.restore_errors || c.saved_cpl_errors || c.irq_enabled || c.sequence_errors;
  wrong += c.wrong_owner;
  text("PX3_NMI_CASE"); field("mode",m); field("stage",s); field("calls",c.calls);
  field("active_kernel",c.active_kernel); field("active_other",c.active_other);
  field("swaps",c.swaps); field("wrong_owner",c.wrong_owner); field("restore_errors",c.restore_errors);
  field("saved_cpl_errors",c.saved_cpl_errors); field("irq_enabled",c.irq_enabled);
  field("sequence_errors",c.sequence_errors); field("before",c.before);
  field("selected",c.selected); field("after",c.after); text("\n");
 }
 errors += gs_value() != KERNEL_BASE || delivered != 256;
 text("PX3_NMI_DONE"); field("delivered",delivered); field("expected_wrong_owner",wrong);
 field("failures",errors); field("final_gs",gs_value()); text("\nPX3_DONE\n");
 asm volatile("hlt"); for (;;) {}
}
