#include "field_readers.h"
#include <stdio.h>
#include <string.h>

/* Fixed-width little-endian native illustration of the byte-word model.
 * These comparisons are test code, never guards added to reader bodies. */
int main(void)
{
 _Static_assert(sizeof(field_u32)==4 && sizeof(field_u64)==8,"field widths");
 const field_u32 keys[]={0,1,255,256,0x12345678U,0x80000000U,0xffffffffU};
 for(unsigned n=0;n<sizeof(keys)/sizeof(keys[0]);++n){
  struct field_record record={keys[n],keys[n]^0xa5a5a5a5U};unsigned char bytes[8];
  memcpy(bytes,&record,sizeof(bytes));
  for(unsigned b=0;b<4;++b)if(bytes[b]!=(unsigned char)(record.key>>(8*b)))return 1;
  if(field_key32(&record)!=record.key||field_key64(&record)!=record.key||field_private32(&record)!=record.private_word)return 1;
  record.private_word^=0xffffffffU;
  if(field_key32(&record)!=record.key||field_key64(&record)!=record.key)return 1;
 }
 puts("byte-fields: native little-endian records and both original readers agree; private field stays distinct");return 0;
}
