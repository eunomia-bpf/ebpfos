// SPDX-License-Identifier: GPL-2.0-only
// Binding compatibility,not a verifier or execution test.
#include "native_entry_abi.h"
#include <cassert>
#include <cstdio>
#include <vector>
#include <string>
using u32=unsigned;
#define btf_type_by_id btf__type_by_id
#define btf_name_by_offset btf__name_by_offset
#define btf_type_is_func btf_is_func
#define btf_type_is_func_proto btf_is_func_proto
#define btf_type_vlen btf_vlen
#include "../../../../kernel/kernel/ebpfos/function_untrusted_address.h"
#include "../../../../kernel/kernel/ebpfos/function_arguments.h"
#undef btf_type_by_id
#undef btf_name_by_offset
#undef btf_type_is_func
#undef btf_type_is_func_proto
#undef btf_type_vlen
int main() {
 unsigned checks=0;
 for(unsigned mode=0;mode<23;++mode) {
  auto *n=btf__new_empty(),*c=btf__new_empty();
  int ni=btf__add_int(n,"word",8,0),ci=btf__add_int(c,"word",8,0);
  int record=btf__add_struct(n,mode==20?"":"object",8);
  assert(!btf__add_field(n,"value",ni,0,0));
  int target=record;
  if(mode==8)target=0;
  if(mode==9)target=btf__add_const(n,record);
  if(mode>=10&&mode<=12)target=btf__add_type_tag(n,mode==10?"user":mode==11?"percpu":"rcu",record);
  if(mode==18)target=btf__add_typedef(n,"alias",record);
  int np=btf__add_ptr(n,target);
  if(mode==6)np=ni;
  if(mode==19)np=btf__add_type_tag(n,"qualified",np);
  int ct=mode==7?ci:mode==13?btf__add_const(c,0):0;
  int cp=mode==14?ci:btf__add_ptr(c,ct);
  if(mode==21)cp=btf__add_type_tag(c,"qualified",cp);
  int nfproto=btf__add_func_proto(n,ni);assert(!btf__add_func_param(n,"input",np));
  int cfproto=btf__add_func_proto(c,ci);assert(!btf__add_func_param(c,"input",cp));
  int nf=btf__add_func(n,"entry",BTF_FUNC_GLOBAL,nfproto);
  int cf=btf__add_func(c,"entry",BTF_FUNC_GLOBAL,cfproto);
  if(mode!=1)assert(btf__add_decl_tag(c,"arg:untrusted",cf,0)>0);
  const char *extra=mode==2?"arg:trusted":mode==3?"arg:ctx":mode==4?"arg:sz:1":
      mode==5||mode==22?"arg:nonnull":mode==15?"arg:readonly":mode==16?"arg:nullable":
      mode==17?"arg:max:8":nullptr;
  if(extra)assert(btf__add_decl_tag(c,extra,cf,0)>0);
  if(mode==22)assert(btf__add_decl_tag(n,"arg:nullable",nf,0)>0);
  bool shape=mode==0||mode==5||mode==8||mode==9||mode==18||mode==20||mode==22;
  assert(ebpfos::component_link::entryUntrustedAddressInput(n,np,c,cp,cf,0)==shape);
  assert(cell_untrusted_address_input(n,np,c,cp,cf,0)==shape);
  bool accepted=shape&&mode!=22;
  assert((shape&&cell_argument_requirements(n,btf__type_by_id(n,nf),btf__type_by_id(n,nfproto),c,cf))==accepted);
  assert(ebpfos::component_link::entryTypeRefusal(n,nf,c,cf).empty()==(accepted||mode==14));
  // The rule is input-only: a return value retains its actual pointer type.
  assert(!ebpfos::component_link::entryRegisterType(n,btf__add_ptr(n,record),c,btf__add_ptr(c,0),false));
  btf__free(n);btf__free(c);++checks;
 }
 std::printf("untrusted zero-extent address: %u host/kernel shape and requirement controls; qualified, trusted, writable and return negatives retained\n",checks);
}
