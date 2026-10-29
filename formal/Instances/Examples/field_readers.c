/* The same original function bodies compile for native execution and eBPF.
 * The BPF fixture supplies only its static nonnull argument annotation. */
#include "field_readers.h"
#ifndef FIELD_ARGUMENT_CONTRACT
#define FIELD_ARGUMENT_CONTRACT
#endif
__attribute__((noinline)) field_u32 field_key32(const struct field_record *p FIELD_ARGUMENT_CONTRACT) {return p->key;}
__attribute__((noinline)) field_u32 field_private32(const struct field_record *p FIELD_ARGUMENT_CONTRACT) {return p->private_word;}
__attribute__((noinline)) field_u64 field_key64(const struct field_record *p FIELD_ARGUMENT_CONTRACT) {return p->key;}
__attribute__((noinline)) void field_set_key32(struct field_record *p FIELD_ARGUMENT_CONTRACT,field_u32 value) {p->key=value;}
__attribute__((noinline)) void field_set_private32(struct field_record *p FIELD_ARGUMENT_CONTRACT,field_u32 value) {p->private_word=value;}
