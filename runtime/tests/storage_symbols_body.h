/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
/* The same source is compiled natively and as eBPF. */
volatile unsigned long storage_global = 17;
#ifdef __KERNEL__
/* Another native definition must not steal an exact public-symbol binding. */
static volatile unsigned long shadow __asm__("storage_global.llvm.743") __attribute__((used)) = 101;
#endif
static volatile unsigned long storage_file __asm__("storage_file.llvm.741") = 23;
static volatile unsigned long storage_section
 __attribute__((section(".data..storage_test"))) = 31;
static const volatile unsigned char storage_pool[4] = {43, 47, 53, 59};
#ifdef __KERNEL__
DEFINE_PER_CPU(unsigned long, storage_cpu) = 37;
#else
volatile unsigned long storage_cpu __attribute__((section(".data..percpu"))) = 37;
#endif
unsigned long storage_read(unsigned long input, unsigned long offset);
__attribute__((__noinline__)) unsigned long storage_read(unsigned long input, unsigned long offset)
{
 static volatile unsigned long cache __asm__("storage_read.cache.llvm.742") = 41;
 return storage_global ^ (storage_file * 3) ^ storage_section ^ (cache * 5) ^
  *(volatile unsigned long *)((unsigned long)&storage_cpu + offset) ^ storage_pool[input & 3] ^
  ((const volatile unsigned char *)"original storage")[input & 7] ^ input;
}
#ifdef __KERNEL__
/* These names must not withhold ordinary references to the original data. */
asm(".local storage_file_alias\n.type storage_file_alias,@object\n"
    ".set storage_file_alias,storage_file.llvm.741\n.size storage_file_alias,8\n"
    ".local storage_cache_inside\n.type storage_cache_inside,@object\n"
    ".set storage_cache_inside,storage_read.cache.llvm.742+4\n.size storage_cache_inside,4\n");
#endif
