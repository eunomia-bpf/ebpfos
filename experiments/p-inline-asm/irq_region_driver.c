/* SPDX-License-Identifier: GPL-2.0-only */
/* One IRQ instruction family: complete local and nested save/restore regions. */
#ifdef NATIVE_KERNEL_BUILTIN
#include <linux/init.h>
#include <linux/printk.h>
#define SEC(name)
#else
#define SEC(name) __attribute__((section(name),used))
#endif
struct request { unsigned function,seed; };
struct answer { int result; unsigned untouched; unsigned long values[4]; };
volatile struct answer closure_answer SEC(".bss.answer");
volatile unsigned long irq_region_word SEC(".bss.irq_word");
#ifdef IRQ_NATIVE_HEADERS
#include <asm/irqflags.h>
#define READ_FLAGS(word) do { (word) = native_save_fl(); } while (0)
#define SAVE_FLAGS(word) READ_FLAGS(word)
#define DISABLE() native_irq_disable()
#define ENABLE() native_irq_enable()
#else
#define READ_FLAGS(word) asm volatile("pushfq; popq %0" : "=r"(word) : : "memory")
#define SAVE_FLAGS(word) asm volatile("# irq-token-save\n pushfq; popq %0" : "=r"(word) : : "memory")
#define DISABLE() asm volatile("cli" : : : "memory")
#define ENABLE() asm volatile("sti" : : : "memory")
#endif
#ifdef IRQ_IDLE_CONTROL
#ifndef IRQ_NATIVE_HEADERS
#error "Idle control requires the original Linux declarations"
#endif
#include <asm/processor.h>
#define IDLE() default_idle()
#else
#define IDLE() do { } while (0)
#endif
#ifdef IRQ_IO_DELAY_CONTROL
#ifndef IRQ_NATIVE_HEADERS
#error "I/O delay control requires the original Linux declarations"
#endif
#include <asm/io.h>
#define IO_DELAY() native_io_delay()
#else
#define IO_DELAY() do { } while (0)
#endif
#ifdef IRQ_EXPORT_DRIVER
#if defined(IRQ_EXPORT_MISSING_RESTORE) && defined(NATIVE_KERNEL_BUILTIN)
#error "Missing-restore control is compile/load only; never execute it natively"
#endif
/* Actual noinline pointer exports retain source store/load and private flags,
 * matching the ordinary accesses in Linux's IRQ save/restore exports.
 */
static __attribute__((__noinline__)) void saveflags(unsigned long *flags)
{
 unsigned long saved;
 SAVE_FLAGS(saved);DISABLE();
 *flags=saved;
}
static __attribute__((__noinline__)) void restoreflags(unsigned long *flags)
{
 unsigned long saved=*flags;
 if(saved&512UL) ENABLE();
}
#ifdef IRQ_EXPORT_MISSING_RESTORE
#define RESTORE_EXPORT(flags) do { } while(0)
#else
#define RESTORE_EXPORT(flags) restoreflags(flags)
#endif
#define REGION() do { \
 unsigned long saved; \
 READ_FLAGS(before);saveflags(&saved);IDLE();IO_DELAY();READ_FLAGS(during); \
 irq_region_word=irq_region_word^delta; \
 RESTORE_EXPORT(&saved); \
 READ_FLAGS(after); \
} while(0)
#else
#define REGION() do { \
 unsigned long saved; \
 READ_FLAGS(before); SAVE_FLAGS(saved); DISABLE(); IDLE(); IO_DELAY(); READ_FLAGS(during); \
 irq_region_word=irq_region_word^delta; \
 if(saved&512UL) ENABLE(); \
 READ_FLAGS(after); \
} while(0)
#endif
SEC("syscall") int write_closure_driver(const struct request *request)
{
 unsigned seed=request->seed&511;
 unsigned long initial=seed*0x9e3779b97f4a7c15UL;
 unsigned long delta=~initial,before,during,after,entry,finished;
 irq_region_word=initial;
 READ_FLAGS(entry);
 if(request->function) {
#ifdef IRQ_EXPORT_DRIVER
  unsigned long outer;
  saveflags(&outer);
  REGION();
  RESTORE_EXPORT(&outer);
#else
  unsigned long outer;
  SAVE_FLAGS(outer);DISABLE();
  REGION();
  if(outer&512UL) ENABLE();
#endif
 } else { REGION(); }
 READ_FLAGS(finished);
 closure_answer.result=0;
 closure_answer.untouched=irq_region_word!=(initial^delta) || ((entry^finished)&512UL);
 /* Keep snapshots until the external comparison; no arithmetic before POPF reads. */
 closure_answer.values[0]=before;
 closure_answer.values[1]=during;
 closure_answer.values[2]=after;
 closure_answer.values[3]=irq_region_word;
 return 0;
}
#ifndef NATIVE_KERNEL_BUILTIN
char closure_license[] SEC("license")="GPL";
#else
static bool enabled;
static int __init enable_oracle(char *unused) { enabled=true;return 1; }
__setup("p_irq_region_native",enable_oracle);
static int __init irq_region_oracle(void)
{
 if(!enabled)return 0;
#ifdef IRQ_IO_DELAY_CONTROL
 pr_err("IO_DELAY_CONTEXT type=%d\n",io_delay_type);
#endif
 for(unsigned function=0;function<2;++function)for(unsigned seed=0;seed<512;++seed) {
  struct request request={function,seed};write_closure_driver(&request);
  pr_err("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,
   closure_answer.result,closure_answer.untouched,closure_answer.values[0],
   closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
 }
 pr_err("IRQ_REGION_NATIVE_DONE\n");return 0;
}
late_initcall(irq_region_oracle);
#endif
