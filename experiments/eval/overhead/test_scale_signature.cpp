// SPDX-License-Identifier: GPL-2.0-only
#include "scale_signature.h"
#include <cassert>
#include <cstdio>
int main() {
 for (unsigned mode=0;mode<5;++mode) {
  btf *n=btf__new_empty(),*c=btf__new_empty();assert(n&&c);
  int nw=btf__add_int(n,"unsigned long",8,0),cw=btf__add_int(c,"unsigned long",8,0);
  unsigned words=mode==1?2:mode==2?1:mode==3?2:0;
  int record=0;
  if(words) {
   record=btf__add_struct(n,"record",words*8);
   for(unsigned i=0;i<words;++i)assert(!btf__add_field(n,i?"mask":"value",nw,i*64,0));
  }
  int small=btf__add_int(n,"int",4,BTF_INT_SIGNED),ptr=btf__add_ptr(n,nw);
  int np=btf__add_func_proto(n,nw);
  if(words) {
   assert(!btf__add_func_param(n,"record",record));
   if(mode==3)assert(!btf__add_func_param(n,"other_record",record));
   assert(!btf__add_func_param(n,"limit",nw));
  }else {
   assert(!btf__add_func_param(n,"a",mode==4?small:nw));
   assert(!btf__add_func_param(n,"b",mode==4?ptr:nw));
   assert(!btf__add_func_param(n,"c",nw));
  }
  assert(btf__add_func(n,"entry",BTF_FUNC_GLOBAL,np)>0);
  unsigned count=mode==1?3:mode==2?2:mode==3?5:3;
  int cp=btf__add_func_proto(c,cw);
  for(unsigned i=0;i<count;++i)assert(!btf__add_func_param(c,"word",cw));
  assert(btf__add_func(c,"entry",BTF_FUNC_GLOBAL,cp)>0);
  auto cfg=signature(n,"entry",c);
  assert(cfg.argc==count && cfg.period==8 && cfg.result_mask==~0ULL);
  for(unsigned i=0;i<count;++i)assert(cfg.masks[i]==(mode==4&&i==0?0xffffffffULL:~0ULL));
  assert(cfg.pointers==(mode==4?2u:0u));
  // Distinct third words must survive the masks for the two-word record case.
  if(mode==1)assert((42&cfg.masks[2])!=(43&cfg.masks[2]));
  btf__free(n);btf__free(c);
 }
 puts("5 native register signatures: flat, one/two-word records, five words, narrow scalar/pointer; trailing words retained");
}
