// SPDX-License-Identifier: GPL-2.0-only
// Migrate a closed, by-value object graph. Pointer equality selects a BTF
// subobject; no pointer bits, offset integers or unchecked addresses are copied.
#include "../../ownership/btf_model.h"
#include "llvm/Support/raw_ostream.h"
#include <algorithm>
#include <cctype>
#include <fstream>
#include <stdexcept>
struct Node {std::string path;unsigned id;uint64_t offset;bool pointer;bool representation=false;};
static bool identifier(const std::string &s) {
 return !s.empty() && (std::isalpha(s[0]) || s[0]=='_') &&
  std::all_of(s.begin(),s.end(),[](unsigned char c){return std::isalnum(c)||c=='_';});
}
// An unchanged pointer-free union has one numeric storage representation.
// Copy that representation without selecting an active union member. Tags,
// pointers (in any alternative), flexible extents and other kinds refuse.
static bool numericStorage(e2::BtfModel &m,unsigned raw,std::set<unsigned> seen={}) {
 unsigned id=raw;
 while(id) {
  auto *t=m.type(id);
  if(btf_is_type_tag(t) || btf_is_decl_tag(t))return false;
  if(!btf_is_mod(t) && !btf_is_typedef(t))break;
  id=t->type;
 }
 if(!id || !seen.insert(id).second || m.size(raw)<=0)return false;
 auto *t=m.type(id);
 if(btf_is_int(t))return !btf_int_offset(t) && btf_int_bits(t)==t->size*8 &&
  (t->size==1 || t->size==2 || t->size==4 || t->size==8);
 if(btf_is_array(t))return btf_array(t)->nelems && numericStorage(m,btf_array(t)->type,seen);
 if(!btf_is_composite(t))return false;
 for(unsigned i=0;i<btf_vlen(t);++i)
  if(!numericStorage(m,btf_members(t)[i].type,seen))return false;
 return true;
}
static void walk(e2::BtfModel &m,unsigned raw,const std::string &path,uint64_t offset,
 std::vector<Node> &nodes,std::set<unsigned> seen={}) {
 for(unsigned id=raw;id;) {
  auto *t=m.type(id);
  if(btf_is_type_tag(t) || btf_is_decl_tag(t))throw std::runtime_error("qualified pointer domains require another migration policy");
  if(!btf_is_mod(t) && !btf_is_typedef(t))break;
  id=t->type;
 }
 unsigned id=m.resolve(raw);auto *t=m.type(id);
 if(!seen.insert(id).second)throw std::runtime_error("recursive by-value object");
 if(m.size(raw)<=0)throw std::runtime_error("unknown object extent");
 bool unionStorage=btf_is_union(t);
 if(btf_is_struct(t))for(unsigned i=0;i<btf_vlen(t);++i)
  unionStorage|=m.memberName(id,i).empty() && btf_is_union(m.type(m.resolve(btf_members(t)[i].type)));
 if(unionStorage) {
  if(path.empty())throw std::runtime_error("anonymous union needs a retained enclosing member");
  if(!numericStorage(m,raw))throw std::runtime_error("union storage contains pointers or unsupported representation");
  nodes.push_back({path,raw,offset,false,true});return;
 }
 nodes.push_back({path,raw,offset,btf_is_ptr(t)});
 if(btf_is_ptr(t))return;
 if(btf_is_int(t)) {
  if(btf_int_offset(t) || btf_int_bits(t)!=t->size*8 ||
     (t->size!=1 && t->size!=2 && t->size!=4 && t->size!=8))
   throw std::runtime_error("unsupported integer representation");
  return;
 }
 if(btf_is_array(t)) {
  auto *a=btf_array(t);auto stride=m.size(a->type);
  if(!a->nelems || stride<=0)throw std::runtime_error("unknown array extent");
  for(unsigned i=0;i<a->nelems;++i)walk(m,a->type,path+"["+std::to_string(i)+"]",offset+i*stride,nodes,seen);
  return;
 }
 if(!btf_is_struct(t))throw std::runtime_error("requires disjoint integer, pointer, array or struct members");
 // Named fields may themselves have anonymous struct types. Walk their
 // actual BTF IDs, rather than requiring a globally named layout for them.
 std::vector<e2::Field> fields;
 for(unsigned i=0;i<btf_vlen(t);++i) {
  const auto &member=btf_members(t)[i];
  auto bytes=m.size(member.type);auto width=btf_member_bitfield_size(t,i);
  e2::Field f{m.memberName(id,i),"",member.type,btf_member_bit_offset(t,i),width,
    width ? width : bytes<0 ? -1 : bytes*8};
  if(!identifier(f.name) || f.width || f.bits%8 || f.size<=0 ||
     f.bits+f.size>t->size*8)throw std::runtime_error("unsupported member extent");
  for(unsigned j=0;j<i;++j) {
   auto &g=fields[j];
   if(f.bits<g.bits+g.size && g.bits<f.bits+f.size)throw std::runtime_error("overlapping members");
  }
  fields.push_back(f);
  walk(m,f.id,path+"."+f.name,offset+f.bits/8,nodes,seen);
 }
}
static std::string access(const char *root,const std::string &path) {
 return path.empty()?std::string(root):std::string(root)+"->"+path.substr(1);
}
int main(int argc,char **argv) {
 if(argc!=9){llvm::errs()<<"usage: contained-graph OLD.btf OLD_TYPE NEW.btf NEW_TYPE HEADER FIELD=UNSIGNED_DEFAULT OUTPUT.c REPORT.json\n";return 2;}
 try {
  e2::BtfModel old(argv[1],e2::elfPointerSize(argv[1])),next(argv[3],e2::elfPointerSize(argv[3]));
  const auto &a=old.oneLayout(argv[2]),&z=next.oneLayout(argv[4]);
  std::string header=argv[5],declaration=argv[6];auto sep=declaration.find('=');
  if(!identifier(a.name)||!identifier(z.name)||header.find('"')!=std::string::npos || sep==std::string::npos)
   throw std::runtime_error("invalid type, header or default declaration");
  std::string added=declaration.substr(0,sep),number=declaration.substr(sep+1);
  if(!identifier(added)||number.empty()||!std::all_of(number.begin(),number.end(),[](unsigned char c){return std::isdigit(c);}))
   throw std::runtime_error("invalid default");
  auto value=std::stoull(number);const e2::Field *addition=nullptr;
  if(z.fields.size()!=a.fields.size()+1 || a.version==z.version)throw std::runtime_error("requires one declared addition");
  for(auto &f:z.fields) {
   auto match=std::find_if(a.fields.begin(),a.fields.end(),[&](const auto &g){return f.name==g.name;});
   if(match!=a.fields.end()) {
    if(f.type!=match->type || f.size!=match->size)throw std::runtime_error("retained nested type changed");
   } else {
    auto *t=next.type(next.resolve(f.id));
    if(addition || f.name!=added || !btf_is_int(t) || btf_int_encoding(t) || btf_int_offset(t) ||
       btf_int_bits(t)!=t->size*8 || (t->size!=1 && t->size!=2 && t->size!=4 && t->size!=8) ||
       (t->size<8 && value>=(1ULL<<(t->size*8))))throw std::runtime_error("unsupported addition or default");
    addition=&f;
   }
  }
  if(!addition)throw std::runtime_error("missing declared addition");
  std::vector<Node> before,after;walk(old,a.id,"",0,before);walk(next,z.id,"",0,after);
  std::vector<std::pair<Node,Node>> leaves;llvm::json::Array references;
  for(auto &n:before) {
   if(n.path.empty())continue;
   auto *t=old.type(old.resolve(n.id));if(!btf_is_int(t) && !n.pointer && !n.representation)continue;
   auto match=std::find_if(after.begin(),after.end(),[&](const auto &m){return n.path==m.path;});
   if(match==after.end() || old.shape(n.id)!=next.shape(match->id))throw std::runtime_error("incomplete leaf correspondence");
   leaves.push_back({n,*match});
  }
  std::ofstream output(argv[7]);if(!output)throw std::runtime_error("cannot open C output");
  output<<"/* BTF-generated. Caller owns disjoint stable roots and all aliases; users are quiesced. */\n#include \""<<header<<"\"\n";
  for(auto pair:{std::make_pair(&a,&before),std::make_pair(&z,&after)}) {
   output<<"_Static_assert(sizeof(struct "<<pair.first->name<<")=="<<pair.first->size<<",\"BTF extent\");\n";
   for(auto &n:*pair.second)if(!n.path.empty())output<<"_Static_assert(__builtin_offsetof(struct "<<pair.first->name<<","<<n.path.substr(1)<<")=="<<n.offset<<",\"BTF subobject offset\");\n";
  }
  unsigned pointerCount=0,scalarCount=0,representationCount=0,representationBytes=0;
  for(auto &leaf:leaves)if(leaf.first.pointer)++pointerCount;
  else if(leaf.first.representation){++representationCount;representationBytes+=old.size(leaf.first.id);}
  else ++scalarCount;
  for(bool reverse:{false,true}) {
   auto &model=reverse?next:old;auto &sourceNodes=reverse?after:before;auto &targetNodes=reverse?before:after;
   output<<"int rt_migrate_"<<(reverse?"reverse":"forward")<<"(const struct "<<(reverse?z.name:a.name)<<" *restrict source,struct "<<(reverse?a.name:z.name)<<" *restrict target) {\n if(!source || !target)return -22;\n";
   if(reverse)output<<" if(source->"<<added<<"!="<<value<<"ULL)return -34;\n";
   // Capture typed selectors before writing. External, one-past and function
   // addresses have no corresponding contained subobject and refuse first.
   for(auto &pair:leaves)if(pair.first.pointer) {
    const auto &leaf=reverse?pair.second:pair.first;auto *t=model.type(model.resolve(leaf.id));
    std::string pointee=model.shape(t->type,true);llvm::json::Array targets;
    output<<" if("<<access("source",leaf.path);
    for(auto &n:sourceNodes)if(!n.path.empty() && model.shape(n.id,true)==pointee &&
      std::any_of(targetNodes.begin(),targetNodes.end(),[&](const auto &m){return m.path==n.path;})) {
     output<<" && "<<access("source",leaf.path)<<"!=&"<<access("source",n.path);targets.push_back(n.path);
    }
    output<<")return -34;\n";
    if(!reverse)references.push_back(llvm::json::Object{{"field",leaf.path},{"source_offset",leaf.offset},{"destination_offset",pair.second.offset},{"targets",std::move(targets)}});
   }
   output<<" __builtin_memset(target,0,sizeof(*target));\n";
   for(auto &pair:leaves) {
    auto &leaf=reverse?pair.second:pair.first;
    if(leaf.representation){output<<" __builtin_memcpy(&"<<access("target",leaf.path)<<",&"<<access("source",leaf.path)<<","<<model.size(leaf.id)<<");\n";continue;}
    if(!leaf.pointer){output<<" "<<access("target",leaf.path)<<"="<<access("source",leaf.path)<<";\n";continue;}
    auto *t=model.type(model.resolve(leaf.id));std::string pointee=model.shape(t->type,true);
    for(auto &n:sourceNodes)if(!n.path.empty() && model.shape(n.id,true)==pointee &&
      std::any_of(targetNodes.begin(),targetNodes.end(),[&](const auto &m){return m.path==n.path;}))
     output<<" if("<<access("source",leaf.path)<<"==&"<<access("source",n.path)<<")"<<access("target",leaf.path)<<"=&"<<access("target",n.path)<<";\n";
   }
   if(!reverse)output<<" target->"<<added<<"="<<value<<"ULL;\n";
   output<<" return 0;\n}\n";
  }
  e2::writeJson(argv[8],llvm::json::Object{{"old_type",a.name},{"new_type",z.name},{"old_size",a.size},{"new_size",z.size},{"from",a.version},{"to",z.version},{"added",added},{"default",number},{"pointer_leaves",pointerCount},{"scalar_leaves",scalarCount},{"numeric_storage_leaves",representationCount},{"numeric_storage_bytes",representationBytes},{"references",std::move(references)},{"external_references_refuse_before_stores",true},{"inverse_requires_current_default",true}});
  return 0;
 }catch(const std::exception &error){llvm::errs()<<error.what()<<'\n';return 1;}
}
