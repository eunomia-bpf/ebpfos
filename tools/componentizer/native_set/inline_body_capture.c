// SPDX-License-Identifier: GPL-2.0-only
/* Configured source-emission diagnostic. Taking an original inline function's
 * address retains its original out-of-line body and declaration. No wrapper,
 * prototype or assembly sequence is rewritten. This object is not registered
 * or linked into a kernel; call/context contracts remain separate.
 */
#include <linux/atomic.h>
#include <linux/bitops.h>
#include <linux/string.h>
#include <linux/uaccess.h>
#include <asm/apic.h>
#include <asm/archrandom.h>
#include <asm/checksum.h>
#include <asm/cpuid/api.h>
#include <asm/current.h>
#include <asm/desc.h>
#include <asm/debugreg.h>
#include <asm/preempt.h>
#include <asm/fsgsbase.h>
#include <asm/fpu/xcr.h>
#include <asm/gsseg.h>
#include <asm/io.h>
#include <asm/irqflags.h>
#include <asm/msr.h>
#include <asm/mwait.h>
#include <asm/nospec-branch.h>
#include <asm/special_insns.h>
#include <asm/sync_core.h>
#include <asm/tsc.h>

#define RETAIN(name) \
	static __typeof__(&name) const __used ebpfos_body_##name = &name
RETAIN(get_current);
RETAIN(rdfsbase);
RETAIN(wrfsbase);
RETAIN(native_get_debugreg);
RETAIN(native_set_debugreg);
RETAIN(xgetbv);
RETAIN(xsetbv);
RETAIN(__preempt_count_add);
RETAIN(__preempt_count_sub);
RETAIN(__preempt_count_dec_and_test);
RETAIN(native_irq_disable);
RETAIN(native_irq_enable);
RETAIN(native_local_irq_save);
RETAIN(native_local_irq_restore);
RETAIN(iret_to_self);
RETAIN(native_apic_mem_write);
RETAIN(native_safe_halt);
RETAIN(native_halt);
RETAIN(native_read_cr0);
RETAIN(native_read_cr2);
RETAIN(native_write_cr2);
RETAIN(__native_read_cr3);
RETAIN(native_write_cr3);
RETAIN(native_read_cr4);
RETAIN(rdpkru);
RETAIN(wrpkru);
RETAIN(native_load_gdt);
RETAIN(native_load_idt);
RETAIN(native_store_gdt);
RETAIN(store_idt);
RETAIN(native_load_tr_desc);
RETAIN(native_set_ldt);
RETAIN(__rdmsr);
RETAIN(__wrmsrq);
RETAIN(native_read_msr_safe);
RETAIN(native_write_msr_safe);
RETAIN(native_read_pmc);
RETAIN(__inb);
RETAIN(__outb);
RETAIN(insb);
RETAIN(outsb);
RETAIN(__inw);
RETAIN(__outw);
RETAIN(insw);
RETAIN(outsw);
RETAIN(__inl);
RETAIN(__outl);
RETAIN(insl);
RETAIN(outsl);
RETAIN(raw_copy_from_user);
RETAIN(raw_copy_to_user);
RETAIN(__clear_user);
RETAIN(clflush);
RETAIN(clflushopt);
RETAIN(clwb);
RETAIN(wbinvd);
RETAIN(wbnoinvd);
RETAIN(serialize);
RETAIN(__loadsegment_fs);
RETAIN(native_load_gs_index);
RETAIN(x86_fsbase_read_cpu);
RETAIN(x86_fsbase_write_cpu);
RETAIN(native_cpuid);
RETAIN(rdtsc);
RETAIN(rdtsc_ordered);
RETAIN(arch_get_random_longs);
RETAIN(arch_get_random_seed_longs);
RETAIN(memset16);
RETAIN(memset32);
RETAIN(memset64);
RETAIN(variable__ffs);
RETAIN(__fls);
RETAIN(variable_ffs);
RETAIN(fls);
RETAIN(fls64);
RETAIN(__arch_hweight32);
RETAIN(__arch_hweight64);
RETAIN(arch_atomic_add);
RETAIN(arch_atomic_sub);
RETAIN(arch_atomic_inc);
RETAIN(arch_atomic_dec);
RETAIN(arch_atomic_fetch_add);
RETAIN(arch_atomic_cmpxchg);
RETAIN(arch_atomic_xchg);
RETAIN(arch_set_bit);
RETAIN(arch_clear_bit);
RETAIN(arch___set_bit);
RETAIN(arch___clear_bit);
RETAIN(arch___change_bit);
RETAIN(arch_test_and_set_bit);
RETAIN(arch_test_and_clear_bit);
RETAIN(csum_fold);
RETAIN(__monitor);
RETAIN(__monitorx);
RETAIN(__mwait);
RETAIN(__mwaitx);
RETAIN(__sti_mwait);
RETAIN(x86_idle_clear_cpu_buffers);
#undef RETAIN
