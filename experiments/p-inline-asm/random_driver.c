/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");

/* Hardware random words differ between guests. Compare defined flag values
 * and relationships within each invocation; retain observations separately.
 * CF and explicit SETc must agree. A failed instruction must return zero.
 * SF/ZF/OF/PF clear regardless of success and of the incoming TEST flags. */
#define SAMPLE(instruction) do { \
 unsigned long value;unsigned char explicit_cf,cf,nc,z,s,o,p; \
 asm volatile("testl %k8,%k8; " instruction " %0; setc %1" \
  : "=r"(value),"=m"(explicit_cf),"=@ccc"(cf),"=@ccnc"(nc), \
    "=@ccz"(z),"=@ccs"(s),"=@cco"(o),"=@ccp"(p) \
  : "r"(seed) : "memory"); \
 errors|=explicit_cf!=cf || nc!=(cf^1) || z || s || o || p || (!cf && value); \
 failures+=!cf;zeros+=!value; \
 /* Also test a second constraint/result order without explicit SETcc. */ \
 asm volatile(instruction " %1; setc %2" : "=@ccc"(cf),"=r"(value),"=q"(explicit_cf) : : "memory"); \
 errors|=explicit_cf!=cf || (!cf && value);failures+=!cf;zeros+=!value; \
} while(0)
SEC("syscall") int write_closure_driver(const struct request *request) {
#ifdef RANDOM_BOUNDS_DRIVER
 unsigned long value;
 unsigned char *outside=(unsigned char *)&closure_answer+sizeof(closure_answer);
 asm volatile("rdrand %0; setc %1" : "=r"(value),"=m"(*outside) : : "memory");
 return 0;
#else
 unsigned seed=request->seed&511,errors=0,failures=0,zeros=0;
 unsigned repeats=(seed&3)+1;
 for(unsigned i=0;i<repeats;++i) {
  if(request->function)SAMPLE("rdrand");else SAMPLE("rdseed");
 }
 closure_answer.result=errors;closure_answer.untouched=0;
 closure_answer.values[0]=repeats*2;
 closure_answer.values[1]=errors;
 /* These counts are observations, not identical random inputs. */
 closure_answer.values[2]=failures;closure_answer.values[3]=zeros;
 return 0;
#endif
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int main(void) {
 for(unsigned function=0;function<2;++function)for(unsigned seed=0;seed<512;++seed) {
  struct request request={function,seed};write_closure_driver(&request);
  printf("RNG_OBS %u %u %lu %lu\n",function,seed,
      closure_answer.values[2],closure_answer.values[3]);
  printf("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,
      closure_answer.result,closure_answer.untouched,closure_answer.values[0],closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
 }
 return 0;
}
#endif
