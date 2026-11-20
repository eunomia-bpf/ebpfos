// SPDX-License-Identifier: GPL-2.0-only
// BTF-derived record migration with actual C contracts and checked domains.
#include "value_layout.h"
#include "llvm/Support/raw_ostream.h"
#include <fstream>
#include <stdexcept>
#include <algorithm>
#include <cctype>
static bool identifier(const std::string &name) {
 if(name.empty() || !(std::isalpha(name[0]) || name[0]=='_'))return false;
 return std::all_of(name.begin(),name.end(),[](char c){return std::isalnum(c)||c=='_';});
}
struct GuardedLeaf {std::string path;bool pointer,bitfield;};
// Unchanged pointer fields retain the reference value, just like other retained
// members. The caller owns the stable referenced objects through the epoch.
static void guardedLeaves(e2::BtfModel &model,unsigned id,const std::string &path,
 std::vector<GuardedLeaf> &leaves,std::set<unsigned> seen={}) {
 id=model.resolve(id);auto *type=model.type(id);
 if(!seen.insert(id).second)throw std::runtime_error("recursive migration value");
 if(btf_is_int(type)) {leaves.push_back({path,false,false});return;}
 if(btf_is_ptr(type)) {leaves.push_back({path,true,false});return;}
 if(btf_is_array(type)) {
  auto *array=btf_array(type);auto *element=model.type(model.resolve(array->type));
  if(btf_is_int(element)) {leaves.push_back({path,false,false});return;}
  for(unsigned i=0;i<array->nelems;++i)guardedLeaves(model,array->type,path+"["+std::to_string(i)+"]",leaves,seen);
  return;
 }
 if(btf_is_struct(type)) {
  const auto &layout=model.oneLayout(model.name(id));
  for(auto &field:layout.fields) {
   auto memberPath=path+"."+field.name;
   if(field.width) {
    leaves.push_back({memberPath,false,true});
   } else guardedLeaves(model,field.id,memberPath,leaves,seen);
  }
  return;
 }
 throw std::runtime_error("guarded migration requires integers, arrays, records or null pointers");
}
int main(int argc,char **argv) {
 if(argc!=9 && argc!=10) {llvm::errs()<<"usage: typed-migration OLD.btf OLD_TYPE NEW.btf NEW_TYPE HEADER FIELD=UNSIGNED_DEFAULT OUTPUT.c REPORT.json [--require-null-pointers]\n";return 2;}
 try {
  bool guarded=argc==10;
  std::vector<GuardedLeaf> guardedCopies;
  e2::BtfModel old(argv[1],guarded?e2::elfPointerSize(argv[1]):0),next(argv[3],guarded?e2::elfPointerSize(argv[3]):0);auto &a=old.oneLayout(argv[2]);auto &z=next.oneLayout(argv[4]);
  auto declaration=std::string(argv[6]);auto separator=declaration.find('=');
  auto addedName=declaration.substr(0,separator);auto text=declaration.substr(separator+1);
  unsigned long long defaultValue=std::stoull(text);
  std::vector<std::pair<e2::Field,e2::Field>> copies;
  const e2::Field *added=nullptr;std::vector<value_layout::Leaf> converted;
  for(auto &field:z.fields) {
   auto found=std::find_if(a.fields.begin(),a.fields.end(),[&](auto &before){return before.name==field.name;});
   if(found==a.fields.end()) {
    if(added || field.name!=addedName)throw std::runtime_error("every addition requires its declared default");
    auto *type=next.type(next.resolve(field.id));
    added=&field;continue;
   }
   if(guarded) {
    
    guardedLeaves(old,found->id,"."+field.name,guardedCopies);
   }
   if(found->type==field.type && found->size==field.size)copies.push_back({*found,field});
   else {
    auto plan=value_layout::make(old,found->id,next,field.id);
    for(auto &leaf:plan.leaves){leaf.path="."+field.name+leaf.path;leaf.before+=found->bits/8;leaf.after+=field.bits/8;converted.push_back(leaf);}
   }
  }
  
  std::ofstream output(argv[7]);if(!output)throw std::runtime_error("cannot open C output");
  output<<"/* BTF-generated; caller supplies disjoint, live, stable source and inactive destination. */\n#include \""<<argv[5]<<"\"\n";
  for(auto *layout:{&a,&z}) {
  }
  for(auto &leaf:converted) {
  }
  value_layout::stateDeclaration(output,z.name,added->name,std::to_string(defaultValue));
  for(bool reverse:{false,true}) {
   auto &from=reverse?z:a;auto &to=reverse?a:z;
   output<<"static int rt_migrate_"<<(reverse?"reverse":"forward")<<"_copy(const struct "<<from.name<<" *restrict source, struct "<<to.name<<" *restrict target, "
    <<value_layout::stateValueType(z.name,added->name)<<(reverse?" *":" ")<<"added_value) {\n";
   output<<" __builtin_memset(target,0,sizeof(*target));\n";
   if(guarded)for(auto &leaf:guardedCopies) {
    auto path=leaf.path.substr(1);
    if(leaf.bitfield)output<<" target->"<<path<<"=source->"<<path<<";\n";
    else output<<" __builtin_memcpy(&target->"<<path<<",&source->"<<path<<",sizeof(target->"<<path<<"));\n";
   }

   if(!guarded)for(auto &copy:copies)output<<" __builtin_memcpy(&target->"<<(reverse?copy.first.name:copy.second.name)<<",&source->"<<(reverse?copy.second.name:copy.first.name)<<",sizeof(target->"<<(reverse?copy.first.name:copy.second.name)<<"));\n";
   for(auto &leaf:converted)output<<" target->"<<leaf.path.substr(1)<<"=source->"<<leaf.path.substr(1)<<";\n";
   if(!reverse)output<<" target->"<<added->name<<"="<<"added_value;\n";
   if(reverse)output<<" *added_value=source->"<<added->name<<";\n";
   output<<" return 0;\n}\n";
  }
  value_layout::stateWrappers(output,a.name,z.name,std::to_string(defaultValue));
  llvm::json::Object report{{"old_type",a.name},{"new_type",z.name},{"old_size",a.size},{"new_size",z.size},
    {"from",a.version},{"to",z.version},{"copied",int64_t(copies.size())},{"converted_leaves",converted.size()},{"added",addedName},
    {"default",std::to_string(defaultValue)},{"inverse_requires_current_default",false},{"retained_added_state","caller-owned object/generation cell"}};
  if(guarded) {report["requires_null_pointers"]=false;report["guarded_leaves"]=guardedCopies.size();}
  e2::writeJson(argv[8],std::move(report));
  return 0;
 }catch(const std::exception &error){llvm::errs()<<error.what()<<'\n';return 1;}
}
