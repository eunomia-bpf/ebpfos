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
// A null pointer carries no moved address or lifetime. This policy refuses
// every non-null field before stores; it never copies pointer bits as values.
static void guardedLeaves(e2::BtfModel &model,unsigned id,const std::string &path,
 std::vector<GuardedLeaf> &leaves,std::set<unsigned> seen={}) {
 id=model.resolve(id);auto *type=model.type(id);
 if(!seen.insert(id).second)throw std::runtime_error("recursive migration value");
 if(btf_is_int(type)) {leaves.push_back({path,false,false});return;}
 if(btf_is_ptr(type)) {leaves.push_back({path,true,false});return;}
 if(btf_is_array(type)) {
  auto *array=btf_array(type);auto *element=model.type(model.resolve(array->type));
  if(!array->nelems)throw std::runtime_error("unsized migration array");
  if(btf_is_int(element)) {leaves.push_back({path,false,false});return;}
  for(unsigned i=0;i<array->nelems;++i)guardedLeaves(model,array->type,path+"["+std::to_string(i)+"]",leaves,seen);
  return;
 }
 if(btf_is_struct(type)) {
  const auto &layout=model.oneLayout(model.name(id));
  for(unsigned i=0;i<layout.fields.size();++i)for(unsigned j=0;j<i;++j) {
   const auto &a=layout.fields[i],&z=layout.fields[j];
   if(a.bits<z.bits+z.size && z.bits<a.bits+a.size)throw std::runtime_error("overlapping guarded fields");
  }
  for(auto &field:layout.fields) {
   if(field.size<=0 || field.bits+field.size>layout.size*8)throw std::runtime_error("invalid guarded field extent: "+layout.name+"."+field.name+" bits="+std::to_string(field.bits)+" size="+std::to_string(field.size)+" object="+std::to_string(layout.size));
   if(!identifier(field.name))throw std::runtime_error("anonymous guarded migration member");
   auto memberPath=path+"."+field.name;
   if(field.width) {
    if(!btf_is_int(model.type(model.resolve(field.id))))throw std::runtime_error("noninteger bitfield");
    leaves.push_back({memberPath,false,true});
   } else guardedLeaves(model,field.id,memberPath,leaves,seen);
  }
  return;
 }
 throw std::runtime_error("guarded migration requires integers, arrays, records or null pointers");
}
static void valueType(e2::BtfModel &model,unsigned id,std::set<unsigned> seen={}) {
 id=model.resolve(id);auto *type=model.type(id);
 if(!seen.insert(id).second)throw std::runtime_error("recursive migration value");
 if(btf_is_int(type))return;
 if(btf_is_array(type)) {valueType(model,btf_array(type)->type,seen);return;}
 if(btf_is_struct(type)) {
  for(unsigned i=0;i<btf_vlen(type);++i) {
   if(btf_member_bitfield_size(type,i))throw std::runtime_error("bitfield migration is unsupported");
   valueType(model,btf_members(type)[i].type,seen);
  }
  return;
 }
 throw std::runtime_error("migration requires pointer-free integer values");
}
int main(int argc,char **argv) {
 if(argc!=9 && argc!=10) {llvm::errs()<<"usage: typed-migration OLD.btf OLD_TYPE NEW.btf NEW_TYPE HEADER FIELD=UNSIGNED_DEFAULT OUTPUT.c REPORT.json [--require-null-pointers]\n";return 2;}
 try {
  bool guarded=argc==10;
  if(guarded && std::string(argv[9])!="--require-null-pointers")throw std::runtime_error("unknown migration policy");
  std::vector<GuardedLeaf> guardedCopies;
  e2::BtfModel old(argv[1],guarded?e2::elfPointerSize(argv[1]):0),next(argv[3],guarded?e2::elfPointerSize(argv[3]):0);auto &a=old.oneLayout(argv[2]);auto &z=next.oneLayout(argv[4]);
  if(!identifier(a.name)||!identifier(z.name)||std::string(argv[5]).find('"')!=std::string::npos)
   throw std::runtime_error("invalid C type/header spelling");
  auto declaration=std::string(argv[6]);auto separator=declaration.find('=');
  if(separator==std::string::npos)throw std::runtime_error("missing default declaration");
  auto addedName=declaration.substr(0,separator);auto text=declaration.substr(separator+1);
  if(text.empty()||!std::all_of(text.begin(),text.end(),[](char c){return c>='0' && c<='9';}))throw std::runtime_error("invalid unsigned default");
  unsigned long long defaultValue=std::stoull(text);
  std::vector<std::pair<e2::Field,e2::Field>> copies;
  const e2::Field *added=nullptr;std::vector<value_layout::Leaf> converted;
  for(auto &field:z.fields) {
   if(!identifier(field.name)||field.width||field.bits%8||field.size<=0||field.bits+field.size>z.size*8)
    throw std::runtime_error("unsupported destination field");
   auto found=std::find_if(a.fields.begin(),a.fields.end(),[&](auto &before){return before.name==field.name;});
   if(found==a.fields.end()) {
    if(added || field.name!=addedName)throw std::runtime_error("every addition requires its declared default");
    auto *type=next.type(next.resolve(field.id));
    if(!btf_is_int(type)||btf_int_encoding(type)||btf_int_offset(type)||btf_int_bits(type)!=unsigned(field.size)||
      (field.size!=8&&field.size!=16&&field.size!=32&&field.size!=64) ||
      (field.size<64 && defaultValue>=(1ULL<<field.size)))throw std::runtime_error("default outside plain unsigned field");
    added=&field;continue;
   }
   if(found->width || found->bits%8 || found->bits+found->size>a.size*8)
    throw std::runtime_error("retained field needs another conversion policy");
   if(guarded) {
    if(found->type!=field.type || found->size!=field.size)throw std::runtime_error("guarded field type or layout changed");
    guardedLeaves(old,found->id,"."+field.name,guardedCopies);
   } else {valueType(old,found->id);valueType(next,field.id);}
   if(found->type==field.type && found->size==field.size)copies.push_back({*found,field});
   else {
    auto plan=value_layout::make(old,found->id,next,field.id);
    for(auto &leaf:plan.leaves){leaf.path="."+field.name+leaf.path;leaf.before+=found->bits/8;leaf.after+=field.bits/8;converted.push_back(leaf);}
   }
  }
  if(!added || copies.size()+std::count_if(z.fields.begin(),z.fields.end(),[&](auto &f){return std::any_of(a.fields.begin(),a.fields.end(),[&](auto &af){return af.name==f.name && (af.type!=f.type || af.size!=f.size);});})!=a.fields.size() || a.version==z.version)throw std::runtime_error("incomplete changed-layout correspondence");
  // Reject overlapping fields in both directions before emitting any store.
  for(auto *layout:{&a,&z})for(unsigned i=0;i<layout->fields.size();++i)for(unsigned j=0;j<i;++j) {
   auto &x=layout->fields[i];auto &y=layout->fields[j];
   if(x.bits<y.bits+y.size && y.bits<x.bits+x.size)throw std::runtime_error("overlapping migration fields");
  }
  std::ofstream output(argv[7]);if(!output)throw std::runtime_error("cannot open C output");
  output<<"/* BTF-generated; caller supplies disjoint, live, stable source and inactive destination. */\n#include \""<<argv[5]<<"\"\n";
  for(auto *layout:{&a,&z}) {
   output<<"_Static_assert(sizeof(struct "<<layout->name<<")=="<<layout->size<<",\"BTF object extent\");\n";
   for(auto &field:layout->fields)output<<"_Static_assert(__builtin_offsetof(struct "<<layout->name<<","<<field.name<<")=="<<field.bits/8<<",\"BTF member offset\");\n";
  }
  for(auto &leaf:converted) {
   output<<"_Static_assert(__builtin_offsetof(struct "<<a.name<<","<<leaf.path.substr(1)<<")=="<<leaf.before<<",\"BTF retained leaf offset\");\n";
   output<<"_Static_assert(__builtin_offsetof(struct "<<z.name<<","<<leaf.path.substr(1)<<")=="<<leaf.after<<",\"BTF retained leaf offset\");\n";
  }
  for(bool reverse:{false,true}) {
   auto &from=reverse?z:a;auto &to=reverse?a:z;
   output<<"int rt_migrate_"<<(reverse?"reverse":"forward")<<"(const struct "<<from.name<<" *restrict source, struct "<<to.name<<" *restrict target) {\n if (!source || !target) return -22;\n";
   if(reverse)output<<" if (source->"<<added->name<<"!="<<defaultValue<<"ULL) return -34;\n";
   if(guarded)for(auto &leaf:guardedCopies)if(leaf.pointer)
    output<<" if (source->"<<leaf.path.substr(1)<<") return -34;\n";
   output<<" __builtin_memset(target,0,sizeof(*target));\n";
   if(guarded)for(auto &leaf:guardedCopies) {
    auto path=leaf.path.substr(1);
    if(leaf.pointer)continue; // target memset clears every checked-null pointer.
    if(leaf.bitfield)output<<" target->"<<path<<"=source->"<<path<<";\n";
    else output<<" __builtin_memcpy(&target->"<<path<<",&source->"<<path<<",sizeof(target->"<<path<<"));\n";
   }

   if(!guarded)for(auto &copy:copies)output<<" __builtin_memcpy(&target->"<<(reverse?copy.first.name:copy.second.name)<<",&source->"<<(reverse?copy.second.name:copy.first.name)<<",sizeof(target->"<<(reverse?copy.first.name:copy.second.name)<<"));\n";
   for(auto &leaf:converted)output<<" target->"<<leaf.path.substr(1)<<"=source->"<<leaf.path.substr(1)<<";\n";
   if(!reverse)output<<" target->"<<added->name<<"="<<defaultValue<<"ULL;\n";
   output<<" return 0;\n}\n";
  }
  llvm::json::Object report{{"old_type",a.name},{"new_type",z.name},{"old_size",a.size},{"new_size",z.size},
    {"from",a.version},{"to",z.version},{"copied",int64_t(copies.size())},{"converted_leaves",converted.size()},{"added",addedName},
    {"default",std::to_string(defaultValue)},{"inverse_requires_current_default",true}};
  if(guarded) {report["requires_null_pointers"]=true;report["guarded_leaves"]=guardedCopies.size();}
  e2::writeJson(argv[8],std::move(report));
  return 0;
 }catch(const std::exception &error){llvm::errs()<<error.what()<<'\n';return 1;}
}
