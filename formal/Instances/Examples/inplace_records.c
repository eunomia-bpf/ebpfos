#include "inplace_records.h"
/* Native illustrations of the checked word-array algorithms. Their complete
 * C/compiler extraction and original allocation contracts remain explicit. */
void inplace_grow(uint32_t *words,size_t count,uint32_t added)
{
 for(size_t i=count;i>0;){
  --i;
  words[3*i+2]=words[2*i+1];
  words[3*i+1]=words[2*i];
  words[3*i]=added;
 }
}
void inplace_compact(uint32_t *words,size_t count)
{
 for(size_t i=0;i<count;++i){
  words[2*i]=words[3*i+1];
  words[2*i+1]=words[3*i+2];
 }
}
void inplace_return_clear(uint32_t *words,size_t count)
{
 inplace_compact(words,count);
 for(size_t i=0;i<count;++i)words[2*count+i]=0;
}
