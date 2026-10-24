#include <algorithm>
#include <cstdint>
#include <cstring>
#include <cstdio>
extern "C" void suffix_bounded(uint64_t,uint8_t,void *);
extern "C" void suffix_nonzero(uint64_t,uint8_t,void *);
extern "C" void suffix_empty(uint64_t,uint8_t,void *);
extern "C" void suffix_full(uint64_t,uint8_t,void *);
int main(){unsigned cases=0;const uint64_t starts[]={0,1,2,7,8,15,16,23,24,25,255,0x7fffffff,0x80000000,0xffffffff,0xffffffffffffffffull};const uint8_t fills[]={0,1,85,170,255};for(unsigned kind=0;kind<4;++kind)for(uint64_t start:starts)for(uint8_t value:fills){uint8_t out[24],expect[24];memset(out,90,24);memset(expect,165,24);uint64_t at=kind==2?24:kind==3?0:std::min<uint64_t>(start,24);memset(expect+at,kind==1?value:0,24-at);void(*functions[])(uint64_t,uint8_t,void*)={suffix_bounded,suffix_nonzero,suffix_empty,suffix_full};functions[kind](start,value,out);if(memcmp(expect,out,24)){fprintf(stderr,"wrong case %u kind %u start %llu\n",cases,kind,(unsigned long long)start);return 1;}++cases;}printf("LOCAL_SUFFIX_NATIVE cases=%u all_24_bytes_equal=1\n",cases);}
