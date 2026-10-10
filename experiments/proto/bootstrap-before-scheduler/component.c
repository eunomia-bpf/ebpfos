// SPDX-License-Identifier: GPL-2.0
/* Isolate core admission and JIT text publication, without runtime services. */
__attribute__((section("socket"), used))
unsigned component(void *context)
{
#ifdef BAD_POINTER
 return *(volatile unsigned *)4096;
#else
 return 0x12345;
#endif
}
