// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
struct object {long value;};
#ifdef SCOPE_NARROW_RETURN
struct operations {_Bool (*method)(struct object *,long);};
#else
struct operations {long (*method)(struct object *,long);};
#endif
struct holder {struct operations *owner;};
extern struct holder *scope_fixture_holder(void) __ksym;
extern struct operations *scope_fixture_owner(unsigned int selector) __ksym;
extern struct object *scope_fixture_object(void) __ksym;
extern void scope_fixture_reset(void) __ksym;
extern long scope_fixture_reference(long value) __ksym;
extern long scope_fixture_state(unsigned int reference) __ksym;
extern long plain(struct operations *,struct object *,long);
struct observation {unsigned long calls,mismatches;long actual,expected;};
struct observation observed;
SEC("syscall") int scope_case(void *context) {
 scope_fixture_reset();
 for(unsigned int i=0;i<2048;++i) {
  struct operations *owner=scope_fixture_owner(i&1);
#ifdef SCOPE_UNTRUSTED_OWNER
  owner=scope_fixture_holder()->owner;
  if(!owner)return -1;
#endif
  struct object *object=scope_fixture_object();
  long actual=plain(owner,object,i),expected=scope_fixture_reference(i);
  observed.mismatches+=actual!=expected;
  observed.mismatches+=scope_fixture_state(0)!=scope_fixture_state(1);
  observed.calls++;
 }
 observed.actual=scope_fixture_state(0);observed.expected=scope_fixture_state(1);
 return 0;
}
char _license[] SEC("license")="GPL";
