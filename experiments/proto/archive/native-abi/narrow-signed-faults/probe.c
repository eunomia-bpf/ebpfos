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
#define LOAD(name, type, opcode, part) \
static noinline struct px3_answer name(const void *address) { \
 u64 value = PX3_INITIAL; u32 status = 1; \
 asm volatile("1: " opcode " %2,%" part "0\nmovl $0,%1\n2:\n" \
              _ASM_EXTABLE_TYPE(1b, 2b, EX_TYPE_UACCESS) \
              : "+r"(value), "+r"(status) \
              : "m"(*(const type *)address) : "memory"); \
 return (struct px3_answer){value, status, 0}; }
LOAD(u8_load, u8, "movzbq", "q") LOAD(s8_load, s8, "movsbq", "q")
LOAD(u16_load, u16, "movzwq", "q") LOAD(s16_load, s16, "movswq", "q")
LOAD(u32_load, u32, "movl", "k") LOAD(s32_load, s32, "movslq", "q")
LOAD(u64_load, u64, "movq", "q") LOAD(s64_load, s64, "movq", "q")
static struct px3_answer (*const loads[])(const void *) = {
 u8_load, s8_load, u16_load, s16_load, u32_load, s32_load, u64_load, s64_load,
};
static long invoke(struct file *file, unsigned cmd, unsigned long arg)
{
 struct px3_request result;
 unsigned char *page;
 unsigned i, j, bytes;
 bool sign;
 if (cmd != PX3_RUN) return -EINVAL;
 if (copy_from_user(&result, (void __user *)arg, sizeof(result))) return -EFAULT;
 if (result.variant >= ARRAY_SIZE(loads)) return -EINVAL;
 bytes = 1U << (result.variant / 2); sign = result.variant & 1;
 page = vmalloc(PAGE_SIZE);
 if (!page) return -ENOMEM;
 memset(page, 0xa5, PAGE_SIZE); memset(page + 16, 0, 8); memset(page + 32, 0x25, 8);
 result.failures = 0;
 result.mapped = vmalloc_to_page(page) != NULL;
 result.guard_unmapped = vmalloc_to_page(page + PAGE_SIZE) == NULL;
 if (!result.mapped || !result.guard_unmapped) { vfree(page); return -EINVAL; }
 for (i = 0; i < PX3_CASES; i++) {
  unsigned offset = i == 0 ? 0 : i == 1 ? 16 : i == 2 ? 32 : PAGE_SIZE - 8 + i - 3;
  const void *address = page + offset;
  bool fault = offset + bytes > PAGE_SIZE;
  u64 expected = fault ? PX3_INITIAL : 0;
  if (!fault) {
   for (j = 0; j < bytes; j++) expected |= (u64)page[offset + j] << (8 * j);
   if (sign && bytes < 8 && (expected & (1ULL << (8 * bytes - 1))))
    expected |= ~((1ULL << (8 * bytes)) - 1);
  }
  result.answer[i] = loads[result.variant](address);
  result.failures += result.answer[i].status != fault || result.answer[i].value != expected;
  for (j = 0; j < PX3_CALLS; j++)
   trace_px3_narrow_fault_tp((unsigned long)address, i,
                           result.answer[i].value, result.answer[i].status);
 }
 vfree(page);
 return copy_to_user((void __user *)arg, &result, sizeof(result)) ? -EFAULT : 0;
}
static const struct file_operations operations = {
 .owner = THIS_MODULE, .unlocked_ioctl = invoke,
};
static struct miscdevice device = {
 .minor = MISC_DYNAMIC_MINOR, .name = "px3-narrow-fault", .fops = &operations,
};
static int __init start(void) { return misc_register(&device); }
static void __exit stop(void) { misc_deregister(&device); }
module_init(start); module_exit(stop); MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: narrow and signed reads at a kernel guard page");
