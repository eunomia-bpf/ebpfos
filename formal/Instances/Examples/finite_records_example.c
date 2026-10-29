#include "finite_records.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

_Static_assert(sizeof(struct epoch_old)==8,"old layout");
_Static_assert(sizeof(struct epoch_new)==12,"new layout");
#define REQUIRE(condition) do {if(!(condition)){fprintf(stderr,"finite population failure: %s at %d\n",#condition,__LINE__);return 1;}} while(0)

int main(void)
{
 static const epoch_u32 values[]={0,1,255,256,0x12345678,0x80000000,0xffffffff};
 size_t records=0;
 for(size_t count=0;count<=257;++count){
  size_t old_bytes=(count+2)*sizeof(struct epoch_old),new_bytes=(count+2)*sizeof(struct epoch_new);
  struct epoch_old *old=calloc(count+2,sizeof(*old)),*saved=malloc(old_bytes),*other=malloc(old_bytes);
  struct epoch_new *next=calloc(count+2,sizeof(*next)),*next_saved=malloc(new_bytes);
  REQUIRE(old&&saved&&other&&next&&next_saved);
  for(size_t i=0;i<count+2;++i){
   old[i]=(struct epoch_old){values[i%7],values[(i+3)%7]};
   next[i]=(struct epoch_new){0xaabbccdd,0x11223344,0x55667788};
  }
  memcpy(saved,old,old_bytes);memcpy(next_saved,next,new_bytes);
  epoch_forward_population(next+1,old+1,count);
  REQUIRE(!memcmp(old,saved,old_bytes));
  REQUIRE(!memcmp(next,next_saved,sizeof(*next)));
  REQUIRE(!memcmp(next+count+1,next_saved+count+1,sizeof(*next)));
  for(size_t i=1;i<=count;++i){
   REQUIRE(next[i].added==7);
   REQUIRE(epoch_new_key(next+i)==epoch_old_key(old+i));
   REQUIRE(next[i].private_word==old[i].private_word);
  }
  epoch_return_population(old+1,next+1,count);
  REQUIRE(!memcmp(old,saved,old_bytes));
  for(size_t i=1;i<=count;++i){
   epoch_new_write(next+i,epoch_new_key(next+i)+1);
   next[i].private_word^=0x5a5a5a5a;
   next[i].added=(epoch_u32)i;
  }
  memcpy(other,old,old_bytes);
  epoch_return_population(old+1,next+1,count);
  REQUIRE(!memcmp(old,saved,sizeof(*old)));
  REQUIRE(!memcmp(old+count+1,saved+count+1,sizeof(*old)));
  for(size_t i=1;i<=count;++i){
   REQUIRE(old[i].key==(epoch_u32)(saved[i].key+1));
   REQUIRE(old[i].key==epoch_new_key(next+i));
   REQUIRE(old[i].private_word==(saved[i].private_word^0x5a5a5a5a));
   next[i].added^=0xffffffff;
  }
  epoch_return_population(other+1,next+1,count);
  REQUIRE(!memcmp(old,other,old_bytes));
  records+=count;
  free(next_saved);free(next);free(other);free(saved);free(old);
 }
 printf("finite-population: unchanged round trips, current-data return, added-field independence and arena guards passed; records=%zu\n",records);
 return 0;
}
