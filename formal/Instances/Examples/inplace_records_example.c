#include "inplace_records.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

_Static_assert(sizeof(uint32_t)==4,"word width");
#define REQUIRE(condition) do {if(!(condition)){fprintf(stderr,"in-place population failure: %s at %d\n",#condition,__LINE__);return 1;}} while(0)

int main(void)
{
 static const uint32_t values[]={0,1,255,256,0x12345678,0x80000000,0xffffffff};
 const size_t guard=8;
 size_t records=0;
 for(size_t count=0;count<=257;++count){
  size_t words=3*count+2*guard,bytes=words*sizeof(uint32_t);
  uint32_t *data=malloc(bytes),*original=malloc(bytes),*variant=malloc(bytes),*small=malloc(bytes),*current=malloc(bytes);
  REQUIRE(data&&original&&variant&&small&&current);
  for(size_t i=0;i<words;++i)data[i]=0xa5a50000U+(uint32_t)i;
  for(size_t i=0;i<2*count;++i)data[guard+i]=values[i%7];
  for(size_t i=2*count;i<3*count;++i)data[guard+i]=0;
  memcpy(original,data,bytes);
  inplace_grow(data+guard,count,7);
  REQUIRE(!memcmp(data,original,guard*sizeof(*data)));
  REQUIRE(!memcmp(data+guard+3*count,original+guard+3*count,guard*sizeof(*data)));
  for(size_t i=0;i<count;++i){
   REQUIRE(data[guard+3*i]==7);
   REQUIRE(data[guard+3*i+1]==original[guard+2*i]);
   REQUIRE(data[guard+3*i+2]==original[guard+2*i+1]);
  }
  inplace_return_clear(data+guard,count);
  REQUIRE(!memcmp(data,original,bytes));
  inplace_grow(data+guard,count,7);
  for(size_t i=0;i<count;++i){
   data[guard+3*i]^=0xffffffffU;
   data[guard+3*i+1]+=1;
   data[guard+3*i+2]^=0x5a5a5a5aU;
  }
  memcpy(current,data,bytes);memcpy(variant,data,bytes);memcpy(small,data,bytes);
  for(size_t i=0;i<count;++i)variant[guard+3*i]^=0x12345678U;
  inplace_compact(small+guard,count);
  for(size_t i=0;i<count;++i){
   REQUIRE(small[guard+2*i]==current[guard+3*i+1]);
   REQUIRE(small[guard+2*i+1]==current[guard+3*i+2]);
  }
  REQUIRE(!memcmp(small+guard+2*count,current+guard+2*count,count*sizeof(*data)));
  inplace_return_clear(data+guard,count);inplace_return_clear(variant+guard,count);
  REQUIRE(!memcmp(data,variant,bytes));
  REQUIRE(!memcmp(data,original,guard*sizeof(*data)));
  REQUIRE(!memcmp(data+guard+3*count,original+guard+3*count,guard*sizeof(*data)));
  for(size_t i=0;i<count;++i){
   REQUIRE(data[guard+2*i]==(uint32_t)(original[guard+2*i]+1));
   REQUIRE(data[guard+2*i+1]==(original[guard+2*i+1]^0x5a5a5a5aU));
  }
  for(size_t i=2*count;i<3*count;++i)REQUIRE(data[guard+i]==0);
  records+=count;
  free(current);free(small);free(variant);free(original);free(data);
 }
 printf("in-place population: growth, current retained fields, compaction tail, explicit clear, exact zero-tail return, added-field independence and guards passed; records=%zu\n",records);
 return 0;
}
