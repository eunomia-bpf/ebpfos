// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "btf_c_enums.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/Constants.h"
#include <map>
#include <set>
#include <tuple>
namespace e2 {
// BTF's zero array count cannot distinguish a GNU zero-element array from a
// C flexible array. Retain that distinction from the source debug type; offsets
// alone must not relax an import contract. C++ observers use zero-sized arrays
// because they do not construct or access any flexible payload.
inline void retainSourceCLayouts(const btf *image,btf_dump *printer,
 CDeclarationPrinter &output,const std::string &path,llvm::Module &module) {
 using namespace llvm;
 DebugInfoFinder finder;finder.processModule(module);
 using Key=std::tuple<std::string,std::string,uint64_t,uint64_t>;
 std::map<Key,std::set<bool>> bounds;
 std::map<Key,std::set<bool>> bitfieldBarriers;
 for(auto *raw:finder.types())if(auto *record=dyn_cast<DICompositeType>(raw)){
  if(record->getTag()!=dwarf::DW_TAG_structure_type || record->getName().empty() || record->isForwardDecl())continue;
  DIDerivedType *previous=nullptr;
  for(auto *element:record->getElements())if(auto *member=dyn_cast<DIDerivedType>(element)){
   if(member->getTag()!=dwarf::DW_TAG_member || member->getName().empty())continue;
   Key key{record->getName().str(),member->getName().str(),record->getSizeInBits(),member->getOffsetInBits()};
   // BTF retains field bits but omits zero-width separators. libbpf's
   // unnamed padding can consequently join two separately accessed words.
   // Recover a new allocation unit only where the source records its start.
   if(member->isBitField())bitfieldBarriers[key].insert(previous && previous->isBitField() &&
    previous->getStorageOffsetInBits()!=member->getStorageOffsetInBits() &&
    isa_and_nonnull<ConstantInt>(member->getStorageOffsetInBits()) &&
    member->getOffsetInBits()==cast<ConstantInt>(member->getStorageOffsetInBits())->getZExtValue());
   previous=member;
   auto *type=member->getBaseType();std::set<DIType *> seen;
   while(auto *derived=dyn_cast_or_null<DIDerivedType>(type)){
    if(!seen.insert(type).second)break;type=derived->getBaseType();}
   auto *array=dyn_cast_or_null<DICompositeType>(type);
   if(!array || array->getTag()!=dwarf::DW_TAG_array_type || array->getSizeInBits() || array->getElements().size()!=1)continue;
   auto *range=dyn_cast<DISubrange>(array->getElements()[0]);if(!range)continue;
   auto *count=mdconst::dyn_extract_or_null<ConstantInt>(range->getRawCountNode());
   if(!count || (!count->isZero() && !count->isMinusOne()))continue;
   bounds[{record->getName().str(),member->getName().str(),record->getSizeInBits(),member->getOffsetInBits()}].insert(count->isMinusOne());
  }
 }
 fflush(output.file);std::ifstream input(path);std::string text((std::istreambuf_iterator<char>(input)),{});bool changed=false;
 auto declaration=[&](unsigned id){std::string result;output.capture=&result;
  btf_dump_emit_type_decl_opts options{};options.sz=sizeof(options);options.field_name="";
  int error=btf_dump__emit_type_decl(printer,id,&options);output.capture=nullptr;
  if(error)report_fatal_error("cannot describe source C layout");return result;};
 for(unsigned id=1;id<btf__type_cnt(image);++id){auto *record=btf__type_by_id(image,id);
  if(!btf_is_struct(record)||!record->name_off)continue;
  auto name=declaration(id);auto start=text.find(name+" {");if(start==std::string::npos)continue;
  if(!btf_vlen(record)&&!record->size){
   auto at=text.find(name+" {}",start);if(at==std::string::npos)continue;
   text.insert(at+name.size()+2,"\n#ifdef __cplusplus\n unsigned char __ebpfos_empty[0];\n#endif\n");changed=true;continue;
  }
  // Named record definitions are top-level; nested anonymous record closes
  // are indented. Stay within this exact emitted definition.
  auto finish=text.find("\n};",start);if(finish==std::string::npos)continue;
  for(unsigned i=0;i<btf_vlen(record);++i){auto &member=btf_members(record)[i];unsigned type=member.type;
   std::string field=btf__name_by_offset(image,member.name_off);
   Key key{btf__name_by_offset(image,record->name_off),field,uint64_t(record->size)*8,btf_member_bit_offset(record,i)};
   if(auto barrier=bitfieldBarriers.find(key);barrier!=bitfieldBarriers.end()){
    if(barrier->second.size()!=1)report_fatal_error("conflicting source bitfield allocation units");
    if(*barrier->second.begin()){
     auto at=text.find(field+":",start);if(at==std::string::npos||at>=finish)report_fatal_error("missing source bitfield declaration");
     auto line=text.rfind('\n',at);if(line==std::string::npos)report_fatal_error("incomplete source bitfield declaration");
     std::string separator="\t"+declaration(member.type)+" :0;\n";
     text.insert(line+1,separator);finish+=separator.size();changed=true;
    }
   }
   while(type){auto *t=btf__type_by_id(image,type);if(!btf_is_mod(t)&&!btf_is_typedef(t))break;type=t->type;}
   auto *array=btf__type_by_id(image,type);if(!array||!btf_is_array(array)||btf_array(array)->nelems)continue;
   if(field.empty())continue;
   auto found=bounds.find({btf__name_by_offset(image,record->name_off),field,uint64_t(record->size)*8,btf_member_bit_offset(record,i)});
   if(found==bounds.end())continue;
   if(found->second.size()!=1)report_fatal_error("conflicting source zero/flexible array bounds");
   if(!*found->second.begin())continue;
   auto at=text.find(field+"[0]",start);if(at==std::string::npos||at>=finish)report_fatal_error("missing source flexible array declaration");
   auto line=text.rfind('\n',at);auto end=text.find('\n',at);if(line==std::string::npos||end==std::string::npos)report_fatal_error("incomplete source flexible declaration");
   std::string old=text.substr(line+1,end-line-1),flexible=old;flexible.erase(at-line-1+field.size()+1,1);
   std::string replacement="#ifdef __cplusplus\n"+old+"\n#else\n"+flexible+"\n#endif";
   text.replace(line+1,end-line-1,replacement);finish+=replacement.size()-old.size();changed=true;
  }
 }
 if(changed){if(fseek(output.file,0,SEEK_SET))report_fatal_error("cannot rewind C layout header");
  if(fwrite(text.data(),1,text.size(),output.file)!=text.size())report_fatal_error("cannot retain source C layout");}
}
}
