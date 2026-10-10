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

static noinline struct px3_answer native_load(const void *address)
{
 u64 value = PX3_INITIAL;
 u32 status = 1;
 asm volatile("1: movq %2,%0\nmovl $0,%1\n2:\n"
              _ASM_EXTABLE_TYPE(1b, 2b, EX_TYPE_UACCESS)
              : "+r"(value), "+r"(status)
              : "m"(*(const u64 *)address) : "memory");
 return (struct px3_answer){value, status, 0};
}

static long invoke(struct file *file, unsigned cmd, unsigned long arg)
{
 struct px3_request result = {};
 unsigned char *page;
 unsigned i, j;
 if (cmd != PX3_RUN) return -EINVAL;
 page = vmalloc(PAGE_SIZE);
 if (!page) return -ENOMEM;
 memset(page, 0xa5, PAGE_SIZE);
 memset(page + 16, 0, 8);
 result.mapped = vmalloc_to_page(page) != NULL;
 result.guard_unmapped = vmalloc_to_page(page + PAGE_SIZE) == NULL;
 if (!result.mapped || !result.guard_unmapped) { vfree(page); return -EINVAL; }
 for (i = 0; i < PX3_CASES; i++) {
  const void *address = i == 0 ? page : i == 1 ? page + 16 :
                        i == 2 ? page + PAGE_SIZE :
                        page + PAGE_SIZE - (i - 2);
  bool fault = i >= 2;
  u64 expected = fault ? PX3_INITIAL : i == 0 ? 0xa5a5a5a5a5a5a5a5ULL : 0;
  result.answer[i] = native_load(address);
  result.failures += result.answer[i].status != fault || result.answer[i].value != expected;
  for (j = 0; j < PX3_CALLS; j++)
   trace_px3_btf_fault_tp((unsigned long)address, i,
                         result.answer[i].value, result.answer[i].status);
 }
 vfree(page);
 return copy_to_user((void __user *)arg, &result, sizeof(result)) ? -EFAULT : 0;
}
static const struct file_operations operations = {
 .owner = THIS_MODULE, .unlocked_ioctl = invoke,
};
static struct miscdevice device = {
 .minor = MISC_DYNAMIC_MINOR, .name = "px3-btf-fault", .fops = &operations,
};
static int __init start(void) { return misc_register(&device); }
static void __exit stop(void) { misc_deregister(&device); }
module_init(start); module_exit(stop);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: untrusted BTF reads at real unmapped addresses");
