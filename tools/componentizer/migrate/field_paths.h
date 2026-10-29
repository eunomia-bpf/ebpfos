// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <limits>
#include <functional>

// One wildcard denotes one fixed-array subscript, never an arbitrary suffix.
static bool fieldPathMatches(llvm::StringRef pattern,llvm::StringRef path) {
 while(!pattern.empty()) {
  if(pattern.consume_front("[*]")) {
   if(!path.consume_front("["))return false;
   unsigned digits=0;while(!path.empty()&&path.front()>='0'&&path.front()<='9'){path=path.drop_front();++digits;}
   if(!digits||!path.consume_front("]"))return false;
  } else {
   if(path.empty()||pattern.front()!=path.front())return false;
   pattern=pattern.drop_front();path=path.drop_front();
  }
 }
 return path.empty();
}
static e2::Layout fieldPaths(e2::BtfModel &model,const e2::Layout &original,
                            const llvm::cl::list<std::string> &preserved) {
 auto result=original;result.fields.clear();
 std::function<void(unsigned,std::string,uint64_t,unsigned,std::set<unsigned>)> visit;
 visit=[&](unsigned raw,std::string path,uint64_t offset,unsigned bitfield,std::set<unsigned> parents) {
  auto bytes=model.size(raw);
  if(bytes<=0||offset>std::numeric_limits<uint32_t>::max()||
     uint64_t(bytes)>original.size||offset+uint64_t(bytes)*8>uint64_t(original.size)*8)
   fail("field path has no complete in-object extent: "+path);
  unsigned id=raw;
  while(btf_is_typedef(model.type(id)))id=model.type(id)->type;
  auto *type=model.type(id);
  bool keep=false;for(auto &pattern:preserved)keep|=fieldPathMatches(pattern,path);
  if(keep||(!btf_is_struct(type)&&!btf_is_array(type))) {
   if(path.empty()||(btf_is_union(type)&&!keep))fail("union field path requires an unchanged preserved field: "+path);
   result.fields.push_back({path,model.shape(raw),raw,uint32_t(offset),bitfield,
                            bitfield?int64_t(bitfield):bytes*8});return;
  }
  if(bitfield||!parents.insert(id).second)fail("recursive or bitfield aggregate path: "+path);
  if(btf_is_array(type)) {
   auto *array=btf_array(type);auto stride=model.size(array->type);
   if(!array->nelems||stride<=0)fail("field paths need a fixed nonempty array: "+path);
   for(unsigned i=0;i<array->nelems;++i)
    visit(array->type,path+"["+std::to_string(i)+"]",offset+uint64_t(i)*stride*8,0,parents);
  } else for(unsigned i=0;i<btf_vlen(type);++i) {
   auto name=model.memberName(id,i);auto *member=&btf_members(type)[i];
   visit(member->type,path.empty()?name:name.empty()?path:path+"."+name,
         offset+btf_member_bit_offset(type,i),btf_member_bitfield_size(type,i),parents);
  }
 };
 visit(original.root,"",0,0,{});return result;
}
template<class Declarations>
static std::vector<std::string> expandFieldPaths(const std::vector<e2::Field> &fields,
    const Declarations &declarations,bool assignments=false) {
 std::vector<std::string> result;
 for(const auto &declaration:declarations) {
  auto split=llvm::StringRef(declaration).split('=');auto pattern=assignments?split.first:llvm::StringRef(declaration);
  if(!pattern.contains("[*]")){result.push_back(declaration);continue;}
  unsigned count=0;
  for(const auto &field:fields)if(fieldPathMatches(pattern,field.name)) {
   result.push_back(field.name+(assignments?"="+split.second.str():""));++count;
  }
  if(!count)fail("field path wildcard matches no fields: "+declaration);
 }
 return result;
}
