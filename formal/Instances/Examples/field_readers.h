#ifndef FORMAL_FIELD_READERS_H
#define FORMAL_FIELD_READERS_H
typedef unsigned int field_u32;
typedef unsigned long long field_u64;
struct field_record {field_u32 key,private_word;};
field_u32 field_key32(const struct field_record *p);
field_u32 field_private32(const struct field_record *p);
field_u64 field_key64(const struct field_record *p);
void field_set_key32(struct field_record *p,field_u32 value);
void field_set_private32(struct field_record *p,field_u32 value);
#endif
