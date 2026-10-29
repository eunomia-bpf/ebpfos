#include "field_readers.h"
#include <stdio.h>
#include <string.h>
#include <pthread.h>
#include <stdatomic.h>

/* Fixed-width little-endian native illustration of the byte-word model.
 * These comparisons are test code, never guards added to reader bodies. */
struct concurrent {struct field_record record;atomic_int stop;atomic_ulong stores;};
static void *private_stores(void *argument)
{
 struct concurrent *state=argument;field_u32 next=0;
 while(!atomic_load_explicit(&state->stop,memory_order_relaxed)){
  field_set_private32(&state->record,++next);
  atomic_fetch_add_explicit(&state->stores,1,memory_order_relaxed);
 }
 return NULL;
}
int main(void)
{
 _Static_assert(sizeof(field_u32)==4 && sizeof(field_u64)==8,"field widths");
 const field_u32 keys[]={0,1,255,256,0x12345678U,0x80000000U,0xffffffffU};
 for(unsigned n=0;n<sizeof(keys)/sizeof(keys[0]);++n){
  struct field_record record={keys[n],keys[n]^0xa5a5a5a5U};unsigned char bytes[8];
  memcpy(bytes,&record,sizeof(bytes));
  for(unsigned b=0;b<4;++b)if(bytes[b]!=(unsigned char)(record.key>>(8*b)))return 1;
  if(field_key32(&record)!=record.key||field_key64(&record)!=record.key||field_private32(&record)!=record.private_word)return 1;
  field_set_private32(&record,record.private_word^0xffffffffU);
  if(field_key32(&record)!=record.key||field_key64(&record)!=record.key)return 1;
 }
 struct concurrent state={.record={11,0}};atomic_init(&state.stop,0);atomic_init(&state.stores,0);
 pthread_t thread;if(pthread_create(&thread,NULL,private_stores,&state))return 1;
 unsigned long before=atomic_load_explicit(&state.stores,memory_order_relaxed);
 for(unsigned n=0;n<100000;++n)if(field_key32(&state.record)!=11||field_key64(&state.record)!=11)return 1;
 unsigned long after=atomic_load_explicit(&state.stores,memory_order_relaxed);
 atomic_store_explicit(&state.stop,1,memory_order_relaxed);if(pthread_join(thread,NULL))return 1;
 if(after<=before||state.record.private_word!=(field_u32)atomic_load_explicit(&state.stores,memory_order_relaxed))return 1;
 puts("byte-fields: native little-endian records and original loads and stores agree; concurrent private stores frame both retained readers");return 0;
}
