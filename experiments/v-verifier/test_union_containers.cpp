// SPDX-License-Identifier: GPL-2.0-only
#include "../../tools/componentizer/btf_container_pass.cpp"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext context,other;SMDiagnostic error;
 auto before=parseIRFile(argv[1],error,context),after=parseIRFile(argv[2],error,other);
 if(!before || !after)return 2;
 ImageTypes left(argv[3],before->getDataLayout());
 auto child=left.image.find(BTF_KIND_STRUCT,"child");if(child.size()!=1)return 1;
 for(auto pair:{std::pair<const char *,int64_t>{"parent_union",8},{"parent_nested",8},{"parent_zero",0}}) {
  auto ids=left.image.find(BTF_KIND_STRUCT,pair.first);
  if(ids.size()!=1 || !embedded(left,ids[0],child[0],pair.second) ||
      embedded(left,ids[0],child[0],pair.second+1))return 1;
 }
 for(auto name:{"parent_array","parent_pointer"}) {
  auto ids=left.image.find(BTF_KIND_STRUCT,name);
  if(ids.size()!=1 || embedded(left,ids[0],child[0],8))return 1;
 }
 auto unions=left.image.find(BTF_KIND_UNION,"child_union");if(unions.size()!=1)return 1;
 // Synthetic BTF mutation tests the bitfield edge directly, without changing
 // the BTF given to either compiler arm or to any kernel verifier.
 auto *record=const_cast<btf_type *>(left.image.type(unions[0]));unsigned info=record->info;
 auto *member=const_cast<btf_member *>(btf_members(record));unsigned offset=member[0].offset;
 record->info|=1u<<31;member[0].offset|=1u<<24;
 if(embedded(left,unions[0],child[0],0))return 1;
 record->info=info;member[0].offset=offset;
 return verifyModule(*before,&errs()) || verifyModule(*after,&errs())?1:0;
}
