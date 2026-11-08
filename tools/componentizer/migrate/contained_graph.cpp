// SPDX-License-Identifier: GPL-2.0-only
// Migrate retained object values. Typed graph references are rebased through
// subobject identity; opaque union storage retains its representation under caller-owned leases.
#include "value_layout.h"
#include "llvm/Support/raw_ostream.h"
#include <algorithm>
#include <cctype>
#include <fstream>
#include <stdexcept>
struct Node {std::string path;unsigned id;uint64_t offset;bool pointer;bool representation=false;bool readonly=false;bool addressable=true;unsigned width=0;};
static bool emptyUnionPolicy=false,ownedReferences=false;
static unsigned emptyUnions=0,emptyTails=0,emptyRecords=0;
static bool identifier(const std::string &s) {
 return !s.empty() && (std::isalpha(s[0]) || s[0]=='_') &&
  std::all_of(s.begin(),s.end(),[](unsigned char c){return std::isalnum(c)||c=='_';});
}
// An unchanged pointer-free union has one numeric storage representation.
// Classify numeric storage for reporting; opaque retained unions use the same
// representation copy without interpreting a pointer or active alternative.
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
 if(btf_is_enum(t)||btf_is_enum64(t))return t->size==1||t->size==2||t->size==4||t->size==8;
 if(btf_is_int(t))return !btf_int_offset(t) && btf_int_bits(t)==t->size*8 &&
  (t->size==1 || t->size==2 || t->size==4 || t->size==8);
 if(btf_is_array(t))return btf_array(t)->nelems && numericStorage(m,btf_array(t)->type,seen);
 if(!btf_is_composite(t))return false;
 for(unsigned i=0;i<btf_vlen(t);++i)
  if(!numericStorage(m,btf_members(t)[i].type,seen))return false;
 return true;
}
// A const subobject already exists in destination storage. Never cast away its
// qualifier or overwrite it through a whole-object memset/memcpy. A mutable
// union is copied as storage, without choosing any const alternative.
static bool hasConst(e2::BtfModel &m,unsigned raw,std::set<unsigned> seen={}) {
 unsigned id=raw;
 while(id) {
  auto *t=m.type(id);if(btf_is_const(t))return true;
  if(!btf_is_mod(t) && !btf_is_typedef(t))break;
  id=t->type;
 }
 if(!id || !seen.insert(id).second)return false;
 auto *t=m.type(id);
 if(btf_is_array(t))return hasConst(m,btf_array(t)->type,seen);
 if(btf_is_composite(t))for(unsigned i=0;i<btf_vlen(t);++i)
  if(hasConst(m,btf_members(t)[i].type,seen))return true;
 return false;
}
static void walk(e2::BtfModel &m,unsigned raw,const std::string &path,uint64_t offset,
 std::vector<Node> &nodes,std::set<unsigned> seen={},bool readonly=false,bool addressableContainer=true) {
 for(unsigned id=raw;id;) {
  auto *t=m.type(id);
  if(btf_is_type_tag(t) || btf_is_decl_tag(t))throw std::runtime_error("qualified pointer domains require another migration policy");
  readonly|=btf_is_const(t);
  if(!btf_is_mod(t) && !btf_is_typedef(t))break;
  id=t->type;
 }
 unsigned id=m.resolve(raw);auto *t=m.type(id);
 if(!seen.insert(id).second)throw std::runtime_error("recursive by-value object");
 if(m.size(raw)<=0)throw std::runtime_error("unknown object extent");
 // Retained unions have unchanged layouts. Copy their storage once rather
 // than interpreting every overlapping member or clearing pointer alternatives.
 // No active-member fact exists here: aliases in opaque storage remain values
 // owned by the caller, not inferred contained references to rebase.
 if(btf_is_union(t)) {
  if(!numericStorage(m,raw))++emptyUnions;
  nodes.push_back({path,raw,offset,false,true,readonly,addressableContainer});return;
 }
 if(readonly && btf_is_ptr(t))throw std::runtime_error("const pointer cells require another migration policy: "+path);
 if(addressableContainer)nodes.push_back({path,raw,offset,btf_is_ptr(t),false,readonly});
 if(btf_is_ptr(t))return;
 if(btf_is_enum(t)||btf_is_enum64(t)){if(t->size!=1&&t->size!=2&&t->size!=4&&t->size!=8)throw std::runtime_error("unsupported enum representation");return;}
 if(btf_is_int(t)) {
  if(btf_int_offset(t) || btf_int_bits(t)!=t->size*8 ||
     (t->size!=1 && t->size!=2 && t->size!=4 && t->size!=8))
   throw std::runtime_error("unsupported integer representation");
  return;
 }
 if(btf_is_array(t)) {
  auto *a=btf_array(t);auto stride=m.size(a->type);
  if(!a->nelems || stride<=0)throw std::runtime_error("unknown array extent");
  for(unsigned i=0;i<a->nelems;++i)walk(m,a->type,path+"["+std::to_string(i)+"]",offset+i*stride,nodes,seen,readonly);
  return;
 }
 if(!btf_is_struct(t))throw std::runtime_error("requires disjoint integer, pointer, array or struct members: "+path);
 // Named fields may themselves have anonymous struct types. Walk their
 // actual BTF IDs, rather than requiring a globally named layout for them.
 std::vector<e2::Field> fields;
 for(unsigned i=0;i<btf_vlen(t);++i) {
  const auto &member=btf_members(t)[i];
  auto bytes=m.size(member.type);auto width=btf_member_bitfield_size(t,i);
  e2::Field f{m.memberName(id,i),"",member.type,btf_member_bit_offset(t,i),width,
    width ? width : bytes<0 ? -1 : bytes*8};
  auto *fieldType=m.type(m.resolve(f.id));
  if(emptyUnionPolicy && btf_is_array(fieldType) && !btf_array(fieldType)->nelems &&
     i+1==btf_vlen(t) && f.bits==t->size*8 && m.size(btf_array(fieldType)->type)>0){++emptyTails;continue;}
  // Empty C records have no value bytes to move. Their addresses are not
  // migration targets; any non-NULL pointer to one still refuses preflight.
  if(emptyUnionPolicy && btf_is_struct(fieldType) && !fieldType->size && !btf_vlen(fieldType) && !f.width && f.bits<=t->size*8){++emptyRecords;continue;}
  if(f.width) {
   if(!identifier(f.name) || !btf_is_int(fieldType) || f.width>fieldType->size*8 ||
      f.bits+f.width>t->size*8)throw std::runtime_error("unsupported bitfield: "+path+"."+f.name);
   for(auto &g:fields)if(f.bits<g.bits+g.size && g.bits<f.bits+f.size)throw std::runtime_error("overlapping bitfield");
   fields.push_back(f);nodes.push_back({path+"."+f.name,f.id,offset+f.bits/8,false,false,readonly||hasConst(m,f.id),false,(unsigned)f.width});continue;
  }
  bool anonymousUnion=f.name.empty() && btf_is_union(fieldType);
  bool anonymousStruct=emptyUnionPolicy && f.name.empty() && btf_is_struct(fieldType);
  if((!identifier(f.name) && !anonymousUnion && !anonymousStruct) || f.width || f.bits%8 || f.size<=0 ||
     f.bits+f.size>t->size*8)throw std::runtime_error("unsupported member extent: "+path+"."+f.name+" size="+std::to_string(f.size)+" offset="+std::to_string(f.bits));
  for(auto &g:fields) {
   if(f.bits<g.bits+g.size && g.bits<f.bits+f.size)throw std::runtime_error("overlapping members");
  }
  fields.push_back(f);
  if(anonymousStruct)walk(m,f.id,path,offset+f.bits/8,nodes,seen,readonly,false);
  else if(anonymousUnion) {
   // The union itself has no C member spelling. Its BTF extent supplies the
   // representation copy; the synthetic path only pairs the retained nodes.
   walk(m,f.id,path+".__union"+std::to_string(i),offset+f.bits/8,nodes,seen,readonly,false);
 } else walk(m,f.id,path+"."+f.name,offset+f.bits/8,nodes,seen,readonly);
 }
}
// C permits adding a top-level const qualifier when taking a subobject's
// address. Keep nested qualifiers and pointer-domain tags in the type match.
static unsigned unqualified(e2::BtfModel &m,unsigned id,bool &isConst) {
 while(id){auto *t=m.type(id);if(btf_is_const(t)){isConst=true;id=t->type;}
  else if(btf_is_typedef(t))id=t->type;else break;}return id;
}
static bool pointerTarget(e2::BtfModel &m,unsigned pointer,const Node &node) {
 bool requiredConst=false,nodeConst=node.readonly;
 unsigned pointee=unqualified(m,m.type(m.resolve(pointer))->type,requiredConst);
 unsigned object=unqualified(m,node.id,nodeConst);
 // RCU describes the lifetime of the reference, not a different contained
 // object. The migration contract owns both stable roots and all aliases
 // while users are quiesced. Preserve the tag on the actual C field/store;
 // only match its object against that owned subobject inventory. Other
 // address spaces and nested pointer tags are never erased here.
 while(ownedReferences && pointee && btf_is_type_tag(m.type(pointee)) && m.name(pointee)=="rcu")
  pointee=unqualified(m,m.type(pointee)->type,requiredConst);
 // An ordinary void pointer may identify any addressable owned C object.
 // Equality selects a corresponding subobject; no integer address, padding,
 // function address or external object becomes a migration target.
 return (!nodeConst||requiredConst)&&((ownedReferences&&!pointee)||m.shape(pointee,true)==m.shape(object,true));
}
static std::string access(const char *root,const std::string &path) {
 return path.empty()?std::string(root):std::string(root)+"->"+path.substr(1);
}
int main(int argc,char **argv) {
 if(argc<9 || argc>11){llvm::errs()<<"usage: contained-graph OLD.btf OLD_TYPE NEW.btf NEW_TYPE HEADER FIELD=UNSIGNED_DEFAULT OUTPUT.c REPORT.json [--empty-unions] [--owned-references]\n";return 2;}
 try {
  for(int i=9;i<argc;++i){std::string option=argv[i];if(option=="--empty-unions")emptyUnionPolicy=true;else if(option=="--owned-references")ownedReferences=true;else throw std::runtime_error("unknown migration policy");}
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
    if(addition || f.name!=added || hasConst(next,f.id) || !btf_is_int(t) || btf_int_encoding(t) || btf_int_offset(t) ||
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
   auto *t=old.type(old.resolve(n.id));if(!btf_is_int(t) && !btf_is_enum(t) && !btf_is_enum64(t) && !n.pointer && !n.representation)continue;
   auto match=std::find_if(after.begin(),after.end(),[&](const auto &m){return n.path==m.path;});
   if(match==after.end() || n.width!=match->width || old.shape(n.id)!=next.shape(match->id))throw std::runtime_error("incomplete leaf correspondence: "+n.path);
   leaves.push_back({n,*match});
  }
  std::ofstream output(argv[7]);if(!output)throw std::runtime_error("cannot open C output");
  output<<"/* BTF-generated. Caller owns disjoint stable roots and all aliases; users are quiesced. */\n#include \""<<header<<"\"\n";
  for(auto pair:{std::make_pair(&a,&before),std::make_pair(&z,&after)}) {
  }
  unsigned pointerCount=0,scalarCount=0,representationCount=0,representationBytes=0,readonlyCount=0;
  for(auto &leaf:leaves)if(leaf.first.readonly)++readonlyCount;
  for(auto &leaf:leaves)if(leaf.first.pointer)++pointerCount;
  else if(leaf.first.representation){if(numericStorage(old,leaf.first.id)){++representationCount;representationBytes+=old.size(leaf.first.id);}}
  else ++scalarCount;
  const bool split=pointerCount>32;
  const bool phased=split && leaves.size()>512;
  const bool preserve=readonlyCount || emptyUnions || emptyRecords || std::any_of(leaves.begin(),leaves.end(),[](const auto &p){return p.first.width;});
  value_layout::stateDeclaration(output,z.name,added,std::to_string(value));
  for(bool reverse:{false,true}) {
   auto &model=reverse?next:old;auto &sourceNodes=reverse?after:before;auto &targetNodes=reverse?before:after;
   std::string direction=reverse?"reverse":"forward";
   std::string signature="(const struct "+(reverse?z.name:a.name)+" *restrict source,struct "+(reverse?a.name:z.name)+" *restrict target)";
   std::string copySignature=signature.substr(0,signature.size()-1)+", "+
    value_layout::stateValueType(z.name,added)+(reverse?" *":" ")+"added_value)";
   // Large repeated target sets otherwise produce a cross product of pointer
   // fields and comparisons in every copy helper. Share the typed membership
   // and translation functions. This changes neither the accepted subobjects
   // nor preflight-before-store ordering; no pointer bits become an index.
   auto candidates=[&](const Node &leaf) {
    std::vector<const Node *> result;
    for(auto &n:sourceNodes)if(n.addressable && !n.path.empty() && pointerTarget(model,leaf.id,n) &&
      std::any_of(targetNodes.begin(),targetNodes.end(),[&](const auto &m){return m.path==n.path;}))result.push_back(&n);
    return result;
   };
   std::map<std::string,unsigned> pointerHelpers;
   for(auto &pair:leaves)if(pair.first.pointer && !pair.first.readonly) {
    const auto &leaf=reverse?pair.second:pair.first;auto targets=candidates(leaf);
    if(!split || targets.size()<=32)continue;
    auto key=model.shape(leaf.id);if(pointerHelpers.count(key))continue;
    unsigned index=pointerHelpers.size();pointerHelpers.emplace(key,index);
    std::string suffix=direction+"_"+std::to_string(index);
    std::string sourceType=reverse?z.name:a.name,targetType=reverse?a.name:z.name;
    std::string pointerType="__typeof__(((struct "+sourceType+" *)0)->"+leaf.path.substr(1)+")";
    std::string resultType="__typeof__(((struct "+targetType+" *)0)->"+leaf.path.substr(1)+")";
    output<<"static __attribute__((noinline)) int rt_valid_pointer_"<<suffix<<"(const struct "<<sourceType<<" *source,"<<pointerType<<" value) {\n if(!value)return 0;\n";
    for(auto *n:targets)output<<" if(value==&"<<access("source",n->path)<<")return 0;\n";
    output<<" return -34;\n}\n";
    output<<"static __attribute__((noinline)) "<<resultType<<" rt_translate_pointer_"<<suffix<<"(const struct "<<sourceType<<" *source,struct "<<targetType<<" *target,"<<pointerType<<" value) {\n";
    for(auto *n:targets)output<<" if(value==&"<<access("source",n->path)<<")return &"<<access("target",n->path)<<";\n";
   output<<" return 0;\n}\n";
    output<<"__attribute__((noinline)) int rt_check_pointer_"<<suffix<<"(const struct "<<sourceType<<" *source,unsigned field) {\n if(!source)return -22;\n switch(field) {\n";
    unsigned checkedField=0;
    for(auto &other:leaves)if(other.first.pointer && !other.first.readonly) {
     const auto &member=reverse?other.second:other.first;
     if(model.shape(member.id)!=key)continue;
     output<<" case "<<checkedField++<<":return rt_valid_pointer_"<<suffix<<"(source,"<<access("source",member.path)<<");\n";
    }
    output<<" default:return -22;\n }\n}\n";
    // A pointer result retains one caller state per possible address. Store
    // within a real independently verified scalar-returning function instead.
    // The selector chooses a complete BTF field, never an arbitrary byte offset.
    output<<"__attribute__((noinline)) int rt_store_pointer_"<<suffix<<"(const struct "<<sourceType<<" *source,struct "<<targetType<<" *target,unsigned field) {\n if(!source || !target)return -22;\n switch(field) {\n";
    unsigned field=0;
    for(auto &other:leaves)if(other.first.pointer && !other.first.readonly) {
     const auto &member=reverse?other.second:other.first;
     if(model.shape(member.id)!=key)continue;
     output<<" case "<<field++<<": "<<access("target",member.path)<<"=rt_translate_pointer_"<<suffix<<"(source,target,"<<access("source",member.path)<<");return 0;\n";
    }
    output<<" default:return -22;\n }\n}\n";
   }
   auto preflight=[&](unsigned begin,unsigned end){
   // Capture typed selectors before writing. External, one-past and function
   // addresses have no corresponding contained subobject and refuse first.
   for(unsigned i=begin;i<end;++i)if(auto &pair=leaves[i];pair.first.pointer) {
    const auto &leaf=reverse?pair.second:pair.first;llvm::json::Array targets;
    auto helper=pointerHelpers.find(model.shape(leaf.id));
    if(!leaf.readonly && helper!=pointerHelpers.end()) {
     unsigned field=0;
     for(auto &other:leaves)if(other.first.pointer && !other.first.readonly) {
      const auto &member=reverse?other.second:other.first;
      if(model.shape(member.id)!=model.shape(leaf.id))continue;
      if(member.path==leaf.path)break;
      ++field;
     }
     output<<" if(rt_check_pointer_"<<direction<<"_"<<helper->second<<"(source,"<<field<<"))return -34;\n";
     for(auto *n:candidates(leaf))targets.push_back(n->path);
     if(!reverse)references.push_back(llvm::json::Object{{"field",leaf.path},{"source_offset",leaf.offset},{"destination_offset",pair.second.offset},{"targets",std::move(targets)}});
     continue;
    }
    output<<" if("<<access("source",leaf.path);
    for(auto &n:sourceNodes)if(n.addressable && !n.path.empty() && pointerTarget(model,leaf.id,n) &&
      std::any_of(targetNodes.begin(),targetNodes.end(),[&](const auto &m){return m.path==n.path;})) {
     output<<" && "<<access("source",leaf.path)<<"!=&"<<access("source",n.path);targets.push_back(n.path);
    }
    output<<")return -34;\n";
    if(!reverse)references.push_back(llvm::json::Object{{"field",leaf.path},{"source_offset",leaf.offset},{"destination_offset",pair.second.offset},{"targets",std::move(targets)}});
   }
   };
   if(!phased){
   if(split)output<<"static __attribute__((noinline)) int rt_validate_"<<direction<<signature;
   else output<<"static int rt_migrate_"<<direction<<"_copy"<<copySignature;
   output<<" {\n if(!source || !target)return -22;\n";
   preflight(0,leaves.size());
   if(split)output<<" return 0;\n}\n";
   else if(!preserve)output<<" __builtin_memset(target,0,sizeof(*target));\n";
   }
   // Separate preflight from bounded straight-line copy helpers so pointer
   // values cannot remain live across the complete graph's validation/copy.
   // All preflight checks finish before the first target store. The caller's
   // quiescence contract keeps source and target stable between helpers.
   const unsigned chunk=16;
   for(unsigned ordinal=0;ordinal<leaves.size();++ordinal) {
    auto &pair=leaves[ordinal];
    if(split && ordinal%chunk==0){
     if(phased){
      output<<"static __attribute__((noinline)) int rt_visit_"<<direction<<"_"<<ordinal/chunk<<signature.substr(0,signature.size()-1)<<",unsigned validate) {\n if(validate) {\n";
      preflight(ordinal,std::min<unsigned>(ordinal+chunk,leaves.size()));output<<" return 0;\n }\n";
     }else output<<"static __attribute__((noinline)) void rt_copy_"<<direction<<"_"<<ordinal/chunk<<signature<<" {\n";
    }
    auto emitLeaf=[&](){
    auto &leaf=reverse?pair.second:pair.first;
    if(leaf.readonly)return;
    if(leaf.representation){
     auto &destination=reverse?pair.first:pair.second;
     output<<" __builtin_memcpy((unsigned char *)target+"<<destination.offset
      <<",(const unsigned char *)source+"<<leaf.offset<<","<<model.size(leaf.id)<<");\n";return;
    }
    if(!leaf.pointer){output<<" "<<access("target",leaf.path)<<"="<<access("source",leaf.path)<<";\n";return;}

    auto helper=pointerHelpers.find(model.shape(leaf.id));
    if(helper!=pointerHelpers.end()) {
     unsigned field=0;
     for(auto &other:leaves)if(other.first.pointer && !other.first.readonly) {
      const auto &member=reverse?other.second:other.first;
      if(model.shape(member.id)!=model.shape(leaf.id))continue;
      if(member.path==leaf.path)break;
      ++field;
     }
     output<<" (void)rt_store_pointer_"<<direction<<"_"<<helper->second<<"(source,target,"<<field<<");\n";return;
    }

    if(preserve)output<<" "<<access("target",leaf.path)<<"=0;\n";
    for(auto &n:sourceNodes)if(n.addressable && !n.path.empty() && pointerTarget(model,leaf.id,n) &&
      std::any_of(targetNodes.begin(),targetNodes.end(),[&](const auto &m){return m.path==n.path;}))
     output<<" if("<<access("source",leaf.path)<<"==&"<<access("source",n.path)<<")"<<access("target",leaf.path)<<"=&"<<access("target",n.path)<<";\n";
    };
    emitLeaf();
    if(split && (ordinal%chunk==chunk-1 || ordinal+1==leaves.size())){if(phased)output<<" return 0;\n";output<<"}\n";}
   }
   if(split) {
    output<<"static int rt_migrate_"<<direction<<"_copy"<<copySignature<<" {\n if(!source || !target)return -22;\n";
    if(phased){
     // Every validation visit completes before the first copying visit. Share
     // those bounded functions instead of growing the BPF call inventory.
     for(unsigned i=0;i<leaves.size();i+=chunk)output<<" if(rt_visit_"<<direction<<"_"<<i/chunk<<"(source,target,1))return -34;\n";
    }else output<<" int checked=rt_validate_"<<direction<<"(source,target);\n if(checked)return checked;\n";
    if(!preserve)output<<" __builtin_memset(target,0,sizeof(*target));\n";
    for(unsigned i=0;i<leaves.size();i+=chunk)output<<(phased?" (void)rt_visit_":" rt_copy_")<<direction<<"_"<<i/chunk<<(phased?"(source,target,0);\n":"(source,target);\n");
   }
   if(!reverse)output<<" target->"<<added<<"="<<"added_value;\n";
   if(reverse)output<<" *added_value=source->"<<added<<";\n";
   output<<" return 0;\n}\n";
  }
  value_layout::stateWrappers(output,a.name,z.name,std::to_string(value));
  e2::writeJson(argv[8],llvm::json::Object{{"old_type",a.name},{"new_type",z.name},{"old_size",a.size},{"new_size",z.size},{"from",a.version},{"to",z.version},{"added",added},{"default",number},{"empty_records",emptyRecords/2},{"bitfield_leaves",(unsigned)std::count_if(leaves.begin(),leaves.end(),[](const auto &p){return p.first.width;})},{"empty_union_views",emptyUnions/2},{"empty_flexible_tails",emptyTails/2},{"empty_union_leaves",0},{"opaque_union_views",emptyUnions/2},{"opaque_union_pointer_relocation",false},{"retained_added_state","caller-owned object/generation cell"},{"pointer_leaves",pointerCount},{"scalar_leaves",scalarCount},{"readonly_leaves",readonlyCount},{"copy_helper_leaf_limit",split?16:0},{"numeric_storage_leaves",representationCount},{"numeric_storage_bytes",representationBytes},{"references",std::move(references)},{"external_references_refuse_before_stores",true}});
  return 0;
 }catch(const std::exception &error){llvm::errs()<<error.what()<<'\n';return 1;}
}
