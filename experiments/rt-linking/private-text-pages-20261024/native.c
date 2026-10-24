/* Native test function, compiled directly for x86. No eBPF or verifier. */
#ifndef VERSION_ADD
#define VERSION_ADD 7
#endif
unsigned long native_text_body(unsigned long input, unsigned long *counter)
{
 __atomic_fetch_add(counter, 1, __ATOMIC_RELAXED);
 return input + VERSION_ADD;
}
