#include "epoch_words.h"
#include <stdio.h>
int main(void)
{
 _Static_assert(sizeof(epoch_u32)==4&&sizeof(union epoch_payload)==12,"word layouts");
 const epoch_u32 values[]={0,1,255,256,0x12345678U,0x80000000U,0xffffffffU};
 for(unsigned i=0;i<sizeof(values)/sizeof(values[0]);++i){
  struct epoch_old old={values[i],values[i]^0xa5a5a5a5U},returned;
  struct epoch_new next;epoch_forward(&next,&old);
  if(next.added!=7||epoch_new_key(&next)!=epoch_old_key(&old)||next.private_word!=old.private_word)return 1;
  epoch_new_write(&next,next.key+1);next.private_word^=0x5a5a5a5aU;
  epoch_backward(&returned,&next);
  if(epoch_old_key(&returned)!=values[i]+1||returned.private_word!=next.private_word)return 1;
 }
 puts("epoch-words: old/new original fields, private default and current-data return agree");return 0;
}
