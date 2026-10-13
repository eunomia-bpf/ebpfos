// SPDX-License-Identifier: GPL-2.0-only
/* Configured-build diagnostic, not linked into the kernel or registered.
 * Keep source declarations through typed address variables. No prototypes
 * are written here; original bodies and call/context contracts stay separate.
 * The optional original C source supplies declarations private to that TU.
 */
#include <linux/string.h>
#include <asm/msr.h>
#include <asm/gsseg.h>
#include <asm/preempt.h>
#include <asm/alternative.h>
#include <asm/bug.h>
#include <asm/nospec-branch.h>
#include <asm/page.h>
#include <asm/uaccess.h>
#include <asm/checksum.h>
#ifdef EBPFOS_DECLARATION_SOURCE
#include EBPFOS_DECLARATION_SOURCE
#endif

#define CAPTURE(name) \
	static __typeof__(&name) const __used ebpfos_proto_##name = &name
CAPTURE(rdmsr_safe_regs);
CAPTURE(wrmsr_safe_regs);
CAPTURE(copy_to_nontemporal);
CAPTURE(csum_partial_copy_generic);
CAPTURE(copy_page);
CAPTURE(write_ibpb);
CAPTURE(clear_bhb_loop);
CAPTURE(nop_func);
CAPTURE(asm_load_gs_index);
CAPTURE(preempt_schedule_thunk);
CAPTURE(preempt_schedule_notrace_thunk);
CAPTURE(BUG_func);
CAPTURE(__WARN_trap);
CAPTURE(memcpy);
CAPTURE(__memcpy);
CAPTURE(memmove);
CAPTURE(__memmove);
CAPTURE(memset);
CAPTURE(__memset);
#ifdef EBPFOS_DECLARATION_SOURCE
CAPTURE(copy_mc_enhanced_fast_string);
#endif
#undef CAPTURE
