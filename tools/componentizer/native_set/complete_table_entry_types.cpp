// SPDX-License-Identifier: GPL-2.0-only
// Retain missing callable types from actual homogeneous function-pointer tables.
// Optimized wrappers may carry an inlined callee's debug prototype instead.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <llvm/BinaryFormat/Dwarf.h>
#include <llvm/IR/Constants.h>
#include <llvm/IR/DebugInfoMetadata.h>
#include <llvm/IR/Module.h>
#include <llvm/IRReader/IRReader.h>
#include <llvm/Object/ObjectFile.h>
#include <llvm/Support/Endian.h>
#include <llvm/Support/JSON.h>
#include <llvm/Support/SourceMgr.h>
#include <fstream>
#include <map>
#include <set>
#include <stdexcept>
#include <iostream>
#include "native_alias.h"
#include "../component_link/unused_argument.h"
using namespace llvm;
using namespace llvm::object;
static unsigned peel(const btf *b,unsigned id){
 for(unsigned n=0;id&&n<64;++n){auto *t=btf__type_by_id(b,id);if(!t)return 0;
  if(btf_is_mod(t)||btf_is_typedef(t)||btf_is_type_tag(t)){id=t->type;continue;}return id;
 }return 0;
}
static bool physical(const btf *b,unsigned id,Type *t){
 id=peel(b,id);if(!id)return t->isVoidTy();auto *x=btf__type_by_id(b,id);
 if(btf_is_int(x)||btf_is_enum(x)||btf_is_enum64(x))return t->isIntegerTy(x->size*8);
 return btf_is_ptr(x)&&t->isPointerTy();
}
static bool parameters(const btf_type *p,unsigned &fixed,bool &variadic){
 if(!p||!btf_is_func_proto(p))return false;
 fixed=btf_vlen(p);variadic=false;
 for(unsigned i=0;i<btf_vlen(p);++i)if(!btf_params(p)[i].type){
  // BTF's unnamed, trailing type-zero parameter is the C ellipsis, not a
  // physical argument or a contract for any of the caller's anonymous values.
  if(i+1!=btf_vlen(p)||btf_params(p)[i].name_off)return false;
  --fixed;variadic=true;
 }
 return true;
}
static std::string callable(const btf *b,unsigned proto,Function *f){
 auto *p=btf__type_by_id(b,proto);auto *ft=f->getFunctionType();
 if(f->isDeclaration()||f->getCallingConv()!=CallingConv::C)return "non_definition_or_C_ABI";
 unsigned fixed=0;bool variadic=false;
 if(!parameters(p,fixed,variadic)||ft->isVarArg()!=variadic||ft->getNumParams()!=fixed||
    !physical(b,p->type,ft->getReturnType()))return "physical_signature";
 unsigned result=peel(b,p->type);if(result&&btf_is_ptr(btf__type_by_id(b,result)))return "pointer_result_obligations";
 for(unsigned i=0;i<f->arg_size();++i){auto &a=*f->getArg(i);
  if(!physical(b,btf_params(p)[i].type,a.getType()))return "physical_argument";
  // A table's declared pointer type is sufficient only when the original body
  // cannot inspect it. Used pointer arguments need a source/nominal proof.
  if(a.getType()->isPointerTy()&&!component_link::unusedNativeArgument(a))return "used_pointer_requires_source_type";
  for(auto k:{Attribute::StructRet,Attribute::ByVal,Attribute::InAlloca,Attribute::Preallocated,Attribute::Nest,Attribute::SwiftSelf,Attribute::SwiftError})
   if(a.hasAttribute(k))return "hidden_argument_ABI";
 }
 return {};
}
static DIType *unqualified(DIType *type){
 for(unsigned depth=0;type&&depth<32;++depth){
  auto *d=dyn_cast<DIDerivedType>(type);
  if(!d||!(d->getTag()==dwarf::DW_TAG_typedef||d->getTag()==dwarf::DW_TAG_const_type||
      d->getTag()==dwarf::DW_TAG_volatile_type||d->getTag()==dwarf::DW_TAG_restrict_type))return type;
  type=d->getBaseType();
 }return nullptr;
}
static bool sourceDeclaration(GlobalVariable &g,Function &function){
 // The C frontend emits &function with its actual FunctionDecl pointer type.
 // DI only associates that retained type with the source declaration; the
 // callable BTF prototype below comes from the real pointer VAR, not registers.
 SmallVector<DIGlobalVariableExpression *,1> declarations;g.getDebugInfo(declarations);
 auto *scope=function.getSubprogram();
 if(declarations.size()!=1||!scope||!scope->getType())return false;
 auto *pointer=dyn_cast_or_null<DIDerivedType>(unqualified(declarations[0]->getVariable()->getType()));
 if(!pointer||pointer->getTag()!=dwarf::DW_TAG_pointer_type||pointer->getSizeInBits()!=64)return false;
 auto *signature=dyn_cast_or_null<DISubroutineType>(unqualified(pointer->getBaseType()));
 return signature&&signature->getCC()==scope->getType()->getCC()&&
     signature->getTypeArray().get()==scope->getType()->getTypeArray().get();
}
int main(int argc,char **argv)try{
 if(argc!=5){errs()<<"usage: complete-table-entry-types native.bc actual-vmlinux out.btf report.json\n";return 2;}
 LLVMContext c;SMDiagnostic e;auto m=parseIRFile(argv[1],e,c);if(!m){e.print(argv[0],errs());return 3;}
 const auto &dl=m->getDataLayout();if(!dl.isLittleEndian()||dl.getPointerSize()!=8)throw std::runtime_error("unsupported pointer ABI");
 auto binary=ObjectFile::createObjectFile(argv[2]);if(!binary)throw std::runtime_error(toString(binary.takeError()));auto &elf=*binary->getBinary();
 struct Symbol{uint64_t address;SectionRef section;};std::map<std::string,Symbol> symbols;
 for(auto s:elf.symbols()){
  auto name=s.getName();auto address=s.getAddress();auto section=s.getSection();
  if(!name||!address||!section){if(!name)consumeError(name.takeError());if(!address)consumeError(address.takeError());if(!section)consumeError(section.takeError());continue;}
  if(*section!=elf.section_end())symbols.emplace(name->str(),Symbol{*address,**section});
 }
 auto *b=btf__parse(argv[2],nullptr);if(!b||libbpf_get_error(b))throw std::runtime_error("invalid native BTF");
 unsigned before=btf__type_cnt(b); unsigned old_size=0;auto *old_raw=(const char*)btf__raw_data(b,&old_size);std::vector<char> old(old_raw,old_raw+old_size);
 json::Array rows;std::set<std::string> added;unsigned tables=0,entries=0,existing=0,witnesses=0;
 for(auto &g:m->globals()){
  if(g.getName().starts_with("__ebpfos_source_function_type_")){
   auto *f=g.hasInitializer()?dyn_cast<Function>(g.getInitializer()->stripPointerCasts()):nullptr;
   if(!f)continue;++witnesses;++entries;
   std::string name=f->getName().str();
   if(btf__find_by_name_kind(b,name.c_str(),BTF_KIND_FUNC)>0){++existing;continue;}
   unsigned prototype=0;int variable=btf__find_by_name_kind(b,g.getName().str().c_str(),BTF_KIND_VAR);
   if(variable>0){
    unsigned type=peel(b,btf__type_by_id(b,variable)->type);auto *t=btf__type_by_id(b,type);
    // The storage producer can retain one exact whole-allocation value field.
    if(t&&btf_is_struct(t)&&btf_vlen(t)==1&&btf_members(t)[0].offset==0&&t->size==8){
     type=peel(b,btf_members(t)[0].type);t=btf__type_by_id(b,type);
    }
    if(t&&btf_is_ptr(t))prototype=peel(b,t->type);
   }
   std::string refusal;auto symbol=symbols.find(name),storage=symbols.find(g.getName().str());
   unsigned fixed=0;bool variadic=false;
   auto *p=btf__type_by_id(b,prototype);
   if(!g.isConstant()||!g.getValueType()->isPointerTy()||f->isDeclaration()||
       f->getCallingConv()!=CallingConv::C)refusal="not_constant_source_C_function_pointer";
   else if(!sourceDeclaration(g,*f))refusal="source_declaration_type_differs";
   else if(!p||!btf_is_func_proto(p))refusal="missing_source_pointer_prototype";
   else if(!parameters(p,fixed,variadic)||variadic!=f->isVarArg())refusal="source_pointer_variadic_signature";
   else if(symbol==symbols.end()||!symbol->second.section.isText()||storage==symbols.end())refusal="missing_live_symbol";
   else {
    auto data=storage->second.section.getContents();if(!data)throw std::runtime_error(toString(data.takeError()));
    auto offset=storage->second.address-storage->second.section.getAddress();
    if(offset>data->size()||data->size()-offset<8)refusal="source_pointer_extent";
    else if(support::endian::read64le(data->data()+offset)!=symbol->second.address)refusal="live_source_pointer_differs";
   }
   json::Object row{{"table",g.getName().str()},{"index",0},{"function",name},
     {"prototype",prototype},{"prototype_source","C function declaration pointer VAR"},
     {"status",refusal.empty()?"retained":"refused"},{"reason",refusal}};
   if(refusal.empty()){
    int id=btf__add_func(b,name.c_str(),BTF_FUNC_GLOBAL,prototype);
    if(id<0)throw std::runtime_error("cannot append source callable type");
    row["function_id"]=id;added.insert(name);
   }
   rows.push_back(std::move(row));continue;
  }
  auto *array=dyn_cast<ArrayType>(g.getValueType());if(!array||!array->getElementType()->isPointerTy()||!g.hasInitializer())continue;
  unsigned fi=0;
  int variable=btf__find_by_name_kind(b,g.getName().str().c_str(),BTF_KIND_VAR);
  if(variable>0){
   auto *v=btf__type_by_id(b,variable);unsigned ai=peel(b,v->type);auto *at=btf__type_by_id(b,ai);
   // Typed global storage may expose its original value as a single field.
   // Unwrap only an exact,whole-allocation,offset-zero representation.
   if(at&&btf_is_struct(at)&&btf_vlen(at)==1&&btf_members(at)[0].offset==0){
    unsigned inner=peel(b,btf_members(at)[0].type);auto *it=btf__type_by_id(b,inner);
    if(it&&btf_is_array(it)&&btf__resolve_size(b,inner)==at->size){ai=inner;at=it;}
   }
   if(at&&btf_is_array(at)){
    auto *ba=btf_array(at);unsigned pi=peel(b,ba->type);auto *pt=btf__type_by_id(b,pi);
    if(pt&&btf_is_ptr(pt)&&ba->nelems==array->getNumElements())fi=peel(b,pt->type);
   }
  }
  auto *fp=btf__type_by_id(b,fi);if(!fp||!btf_is_func_proto(fp))continue;
  auto table=symbols.find(g.getName().str());if(table==symbols.end())continue;
  auto data=table->second.section.getContents();if(!data)throw std::runtime_error(toString(data.takeError()));
  auto offset=table->second.address-table->second.section.getAddress();
  if(offset>data->size()||array->getNumElements()>(data->size()-offset)/8)throw std::runtime_error("table extent mismatch");
  ++tables;
  for(unsigned i=0;i<array->getNumElements();++i){auto *entry=g.getInitializer()->getAggregateElement(i);auto *value=entry?dyn_cast<GlobalValue>(entry->stripPointerCasts()):nullptr;
   auto *f=dyn_cast_or_null<Function>(value);
   if(auto *alias=dyn_cast_or_null<GlobalAlias>(value))f=ebpfos::native_set::nativeAliasTarget(*alias);
   if(!f)continue;++entries;
   std::string name=value->getName().str();if(btf__find_by_name_kind(b,name.c_str(),BTF_KIND_FUNC)>0){++existing;continue;}
   std::string refusal;auto symbol=symbols.find(name);
   if(symbol==symbols.end())refusal="missing_live_symbol";
   else if(support::endian::read64le(data->data()+offset+8*i)!=symbol->second.address)refusal="live_table_target_differs";
   else refusal=callable(b,fi,f);
   json::Object row{{"table",g.getName().str()},{"index",i},{"function",name},{"prototype",fi},{"prototype_source","retained table VAR"},{"status",refusal.empty()?"retained":"refused"},{"reason",refusal}};
   if(refusal.empty()){
    int id=btf__add_func(b,name.c_str(),BTF_FUNC_GLOBAL,fi);if(id<0)throw std::runtime_error("cannot append callable type");row["function_id"]=id;added.insert(name);
   }
   rows.push_back(std::move(row));
  }
 }
 unsigned size=0;auto *raw=(const char*)btf__raw_data(b,&size);auto *oh=(const btf_header*)old.data();auto *nh=(const btf_header*)raw;
 if(nh->type_len<oh->type_len||nh->str_len<oh->str_len||memcmp(old.data()+oh->hdr_len+oh->type_off,raw+nh->hdr_len+nh->type_off,oh->type_len)||memcmp(old.data()+oh->hdr_len+oh->str_off,raw+nh->hdr_len+nh->str_off,oh->str_len))throw std::runtime_error("retained types or strings changed");
 std::ofstream out(argv[3],std::ios::binary);out.write(raw,size);if(!out)throw std::runtime_error("BTF write failed");
 json::Object report{{"tables",tables},{"source_type_witnesses",witnesses},{"entries",entries},{"existing_entries",existing},{"types_before",before},{"types_after",btf__type_cnt(b)},{"added",added.size()},{"rows",std::move(rows)}};
 std::ofstream record(argv[4]);record<<formatv("{0:2}\n",json::Value(std::move(report))).str();btf__free(b);return 0;
}catch(const std::exception &e){errs()<<e.what()<<"\n";return 1;}
