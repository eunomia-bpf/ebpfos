// SPDX-License-Identifier: GPL-2.0
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/vmalloc.h>
#include <linux/mm.h>
#include <linux/uaccess.h>
#include <asm/asm.h>
#include <asm/extable.h>
#include "abi.h"
#define CREATE_TRACE_POINTS
#include "px3_trace.h"
struct answer { u64 value; u32 status; };
static noinline struct answer native_load(const void *address)
{
 u64 value = PX3_SOURCE_INITIAL;
 u32 status = 1;
 asm volatile("1: movq %2,%0\nmovl $0,%1\n2:\n"
              _ASM_EXTABLE_TYPE(1b, 2b, EX_TYPE_UACCESS)
              : "+r"(value), "+r"(status)
              : "m"(*(const u64 *)address) : "memory");
 return (struct answer){value, status};
}
static long invoke(struct file *file, unsigned cmd, unsigned long arg)
{
 struct px3_request result = {};
 unsigned char *page;
 const void *addresses[PX3_CASES];
 unsigned i, j;
 u64 source_initial = PX3_SOURCE_INITIAL;
 u64 output_initial = PX3_OUTPUT_INITIAL;
 if (cmd != PX3_RUN) return -EINVAL;
 page = vmalloc(PAGE_SIZE);
 if (!page) return -ENOMEM;
 memset(page, 0xa5, PAGE_SIZE);
 memset(page + 16, 0, 8);
 memcpy(page + 32, &source_initial, sizeof(source_initial));
 memcpy(page + 48, &output_initial, sizeof(output_initial));
 result.mapped = vmalloc_to_page(page) != NULL;
 result.guard_unmapped = vmalloc_to_page(page + PAGE_SIZE) == NULL;
 if (!result.mapped || !result.guard_unmapped) { vfree(page); return -EINVAL; }
 addresses[0] = page; addresses[1] = page + 16; addresses[2] = page + 32;
 addresses[3] = page + 48;
 addresses[4] = page + PAGE_SIZE; addresses[5] = page + PAGE_SIZE - 4;
 /* Complete the native observations before running compiled entries. */
 for (i = 0; i < PX3_CASES; i++) {
  struct px3_cell *cell = &result.native.cell[i];
  bool fault = i >= 4;
  u64 expected_value = fault || i == 2 ? PX3_SOURCE_INITIAL :
                       i == 0 ? 0xa5a5a5a5a5a5a5a5ULL : i == 3 ? PX3_OUTPUT_INITIAL : 0;
  for (j = 0; j < PX3_CALLS; j++) {
   struct answer answer;
   cell->destination = PX3_OUTPUT_INITIAL;
   answer = native_load(addresses[i]);
   if (!answer.status) { cell->destination = answer.value; cell->writes++; }
   cell->value = answer.value; cell->status = answer.status; cell->calls++;
   cell->disagree += cell->destination != (fault ? PX3_OUTPUT_INITIAL : expected_value);
   result.failures += answer.value != expected_value || answer.status != fault;
  }
 }
 for (i = 0; i < PX3_CASES; i++)
  for (j = 0; j < PX3_CALLS; j++)
   trace_px3_fault_store_tp((unsigned long)addresses[i], i, result.native.cell[i].destination);
 vfree(page);
 return copy_to_user((void __user *)arg, &result, sizeof(result)) ? -EFAULT : 0;
}
static const struct file_operations operations = {
 .owner = THIS_MODULE, .unlocked_ioctl = invoke,
};
static struct miscdevice device = {
 .minor = MISC_DYNAMIC_MINOR, .name = "px3-fault-store", .fops = &operations,
};
static int __init start(void) { return misc_register(&device); }
static void __exit stop(void) { misc_deregister(&device); }
module_init(start); module_exit(stop); MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: source fault status controls a later store");
