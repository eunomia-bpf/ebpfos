// SPDX-License-Identifier: GPL-2.0-only OR MIT
#define SEC(name) __attribute__((section(name), used))
#define KSYM __attribute__((section(".ksyms")))
typedef unsigned long long word;

struct copy_context { word source[2], destination[2]; };
extern void *memcpy_orig___source_control(void *, const void *, unsigned long) KSYM;
extern unsigned long init_stack[] KSYM;

SEC("source_extern")
unsigned copy_case(struct copy_context *context)
{
  void *result = memcpy_orig___source_control(context->destination, context->source,
                                             sizeof(context->source));
  return result == context->destination;
}

SEC("source_extern")
unsigned address_case(void *context)
{
  return (unsigned long)init_stack;
}

SEC("source_extern")
unsigned function_address_case(void *context)
{
  return (unsigned long)memcpy_orig___source_control;
}

char _license[] SEC("license") = "GPL";
