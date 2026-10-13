// SPDX-License-Identifier: GPL-2.0-only
typedef unsigned long long u64;
struct resume_input { u64 n, mode, kind, words[2], record[128]; } resume_input;
extern u64 guarded_group(void *,u64,void *) __asm__("guarded.group");
extern u64 guarded_step(void *,u64,void *) __asm__("guarded.step");
extern u64 parent_group(void *,u64,void *) __asm__("parent.group");
extern u64 joined_group(void *,void *,u64,void *) __asm__("joined.group");
extern u64 unchecked_group(void *,u64,void *) __asm__("unchecked.group");
__attribute__((section("syscall"))) int resume_entry(void *ctx) {
  (void)ctx;
  void *p=resume_input.mode==1 || resume_input.mode==3 ? (void *)0 : resume_input.words;
  void *q=resume_input.mode==2 || resume_input.mode==3 ? (void *)0 : resume_input.words+(resume_input.mode!=4);
#ifdef UNCHECKED_RESUME
  return unchecked_group(p,resume_input.n,resume_input.record);
#else
  if(resume_input.kind==0)return guarded_group(p,resume_input.n,resume_input.record);
  if(resume_input.kind==1)return parent_group(p,resume_input.n,resume_input.record);
  if(resume_input.kind==3)return guarded_step(p,resume_input.n,resume_input.record);
  return joined_group(p,q,resume_input.n,resume_input.record);
#endif
}
char resume_license[] __attribute__((section("license")))="GPL";
