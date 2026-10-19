
#include <stdint.h>
#include <stdio.h>
#include <string.h>
typedef unsigned long word;
struct state { word bits,salt,effect,calls; };
static struct state b,a;
static word observe(struct state *s,word bits,word salt){s->bits=bits;s->salt=salt;s->effect=(bits^(salt<<7)^(salt>>57));s->calls++;return s->effect+17;}
word before_observe_native(word bits,word salt){return observe(&b,bits,salt);}
word after_observe_native(word bits,word salt){return observe(&a,bits,salt);}
extern word before_family(word,word),after_family(word,word);
int main(void){word random=0x123456789abcdefUL;unsigned differences=0;for(unsigned i=0;i<4096;i++){
 random^=random<<13;random^=random>>7;random^=random<<17;word bits=random,salt=random*0x9e3779b97f4a7c15UL;
 if(i<8){word edge[]={0,1,7,255,0xffffffffUL,0x100000000UL,1UL<<63,~0UL};bits=edge[i];}
 memset(&a,0,sizeof(a));memset(&b,0,sizeof(b));word left=before_family(bits,salt),right=after_family(bits,salt);
 differences+=left!=right||memcmp(&a,&b,sizeof(a))||a.calls!=1||a.bits!=bits||a.salt!=salt;
 }
 printf("native_scalar_alias_pairs,4096\ndifferences,%u\n",differences);return differences?1:0;}
