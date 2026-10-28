// SPDX-License-Identifier: GPL-2.0-only
#include "../btf_image.h"
#include "../btf_image_types.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
static bool sameType(ebpfos::BTF &a,unsigned x,ebpfos::BTF &b,unsigned y,
                     std::set<std::pair<unsigned,unsigned>> &seen,bool partial=false,
                     bool pointerTarget=false) {
  if (!x || !y)return x==y;
  auto *s=a.type(x),*t=b.type(y);
  if (s && t && partial && btf_is_fwd(t) &&
      (btf_is_struct(s) || btf_is_union(s)))
    return pointerTarget && a.name(x)==b.name(y) && bool(btf_is_union(s))==bool(btf_kflag(t));
  if (!seen.insert({x,y}).second)return true;
  if (!s || !t || btf_kind(s)!=btf_kind(t) || a.name(x)!=b.name(y) ||
      btf_vlen(s)!=btf_vlen(t) || btf_kflag(s)!=btf_kflag(t))return false;
  unsigned kind=btf_kind(s);
  if (kind==BTF_KIND_INT)return s->size==t->size && btf_int_encoding(s)==btf_int_encoding(t);
  if (kind==BTF_KIND_STRUCT || kind==BTF_KIND_UNION) {
    if (s->size!=t->size)return false;
    for (unsigned i=0;i<btf_vlen(s);++i) {
      auto p=btf_members(s)[i],q=btf_members(t)[i];
      if (StringRef(btf__name_by_offset(a.data,p.name_off))!=btf__name_by_offset(b.data,q.name_off) ||
          btf_member_bit_offset(s,i)!=btf_member_bit_offset(t,i) ||
          btf_member_bitfield_size(s,i)!=btf_member_bitfield_size(t,i) ||
          !sameType(a,p.type,b,q.type,seen,partial))return false;
    }
    return true;
  }
  if (kind==BTF_KIND_FUNC_PROTO) {
    if (!sameType(a,s->type,b,t->type,seen,partial))return false;
    for (unsigned i=0;i<btf_vlen(s);++i)
      if (!sameType(a,btf_params(s)[i].type,b,btf_params(t)[i].type,seen,partial))return false;
    return true;
  }
  if (kind==BTF_KIND_ARRAY) {
    auto *p=btf_array(s),*q=btf_array(t);
    return p->nelems==q->nelems && sameType(a,p->type,b,q->type,seen,partial);
  }
  if (kind==BTF_KIND_ENUM) {
    if (s->size!=t->size)return false;
    for (unsigned i=0;i<btf_vlen(s);++i) {
      auto p=btf_enum(s)[i],q=btf_enum(t)[i];
      if (p.val!=q.val || StringRef(btf__name_by_offset(a.data,p.name_off))!=
          btf__name_by_offset(b.data,q.name_off))return false;
    }
    return true;
  }
  return sameType(a,s->type,b,t->type,seen,partial,kind==BTF_KIND_PTR || pointerTarget);
}
static uint64_t number(MDNode *node,unsigned index) {
  return mdconst::extract<ConstantInt>(node->getOperand(index))->getZExtValue();
}
static int fixtureFailure(unsigned line) {
  llvm::errs() << "BTF fixture assertion at line " << line << '\n';
  return 1;
}
int main(int argc,char **argv) {
  if (argc==4 && StringRef(argv[1])=="--add-component-root") {
    LLVMContext context; SMDiagnostic error;
    auto module=parseIRFile(argv[2],error,context);
    if (!module) return 2;
    auto *source=module->getFunction("forward_parameter");
    if (!source || source->isVarArg()) return fixtureFailure(__LINE__);
    source->setMetadata("ebpfos.component.entry",MDTuple::get(context,{
        MDString::get(context,"1"),MDString::get(context,"fixture"),
        MDString::get(context,"forward_parameter")}));
    if (verifyModule(*module,&errs())) return fixtureFailure(__LINE__);
    std::error_code ec; raw_fd_ostream output(argv[3],ec,sys::fs::OF_None);
    if (ec) return 2; WriteBitcodeToFile(*module,output); return 0;
  }
  if (argc==3 && (StringRef(argv[1])=="--check-definition-variables" ||
                 StringRef(argv[1])=="--check-import-variables")) {
    LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[2],error,context);
    if (!module)return 2;
    unsigned checked=0;
    for (auto &function:*module) {
      auto *scope=function.getSubprogram();
      bool imports=StringRef(argv[1])=="--check-import-variables";
      if (function.isDeclaration()!=imports || !scope || !scope->getType())continue;
      if (imports && (scope->getName()!=function.getName() || scope->getLine()!=17 ||
          scope->getFile()->getFilename()!="erased-import-fixture"))return fixtureFailure(__LINE__);
      auto signature=scope->getType()->getTypeArray();
      auto check=[&](DILocalVariable *variable) {
        if (!variable || !variable->getArg())return true;
        if (variable->getScope()!=scope)return !imports;
        if (imports && (variable->getName()!="source_arg" || variable->getLine()!=23))return false;
        ++checked;
        bool matches=variable->getArg()<signature.size() &&
            variable->getType()==signature[variable->getArg()];
        if (!matches)errs()<<function.getName()<<": parameter "<<variable->getArg()
            <<" debug variable disagrees with recovered prototype\n";
        return matches;
      };
      for (auto *node:scope->getRetainedNodes())
        if (!check(dyn_cast<DILocalVariable>(node)))return fixtureFailure(__LINE__);
      for (auto &instruction:instructions(function))
        if (auto *value=dyn_cast<DbgVariableIntrinsic>(&instruction))
          if (!check(value->getVariable()))return fixtureFailure(__LINE__);
    }
    return checked ? 0 : 1;
  }
  if (argc==4 && StringRef(argv[1])=="--check-source-records") {
    LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[2],error,context);
    if (!module)return 2;
    auto *function=module->getFunction("source_only_record");
    if (!function || function->arg_size()!=1)return fixtureFailure(__LINE__);
    bool expected=StringRef(argv[3])=="matched";
    unsigned fields=0;
    for (auto &instruction:instructions(function))
      fields+=instruction.getMetadata("ebpfos.btf.access")!=nullptr;
    if (function->getAttributes().hasParamAttr(0,"ebpfos.btf.pointee")!=expected ||
        fields!=(expected ? 2u : 0u))return fixtureFailure(__LINE__);
    return 0;
  }
  if (argc==3 && StringRef(argv[1])=="--check-tags") {
    LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[2],error,context);
    if (!module)return 2;
    for (const char *name:{"source_only_tagged","source_only_unknown_tag"}) {
      auto *function=module->getFunction(name);
      if (!function || function->arg_size()!=1)return fixtureFailure(__LINE__);
      bool known=StringRef(name)=="source_only_tagged";
      if (function->getAttributes().hasParamAttr(0,"ebpfos.btf.pointee")!=known)return fixtureFailure(__LINE__);
      unsigned fields=0;
      for (auto &instruction:instructions(function))
        fields+=instruction.getMetadata("ebpfos.btf.access")!=nullptr;
      if ((fields!=0)!=known)return fixtureFailure(__LINE__);
    }
    return 0;
  }
  if (argc==4 && (StringRef(argv[1])=="--erase-imports" ||
                 StringRef(argv[1])=="--erase-annotated-imports")) {
    LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[2],error,context);
    if (!module)return 2;
    DIBuilder debug(*module,true);auto *file=debug.createFile("erased-import-fixture",".");
    auto scalar=[&](Type *type)->DIType* {
      if (type->isVoidTy())return nullptr;
      if (type->isPointerTy())return debug.createPointerType(nullptr,64);
      return debug.createBasicType("u"+std::to_string(type->getIntegerBitWidth()),type->getIntegerBitWidth(),dwarf::DW_ATE_unsigned);
    };
    for (auto &function:*module)if (function.isDeclaration() && !function.isIntrinsic()) {
      SmallVector<Metadata *,8> signature{scalar(function.getReturnType())};
      for (auto &arg:function.args())signature.push_back(scalar(arg.getType()));
      bool annotated=StringRef(argv[1])=="--erase-annotated-imports";
      auto annotation=[&](StringRef name) {
        return debug.getOrCreateArray({MDTuple::get(context,{
            MDString::get(context,"btf_decl_tag"),MDString::get(context,name)})});
      };
      auto *scope=debug.createFunction(file,function.getName(),function.getName(),file,17,
          debug.createSubroutineType(debug.getOrCreateTypeArray(signature)),0,DINode::FlagPrototyped,
          DISubprogram::SPFlagOptimized,nullptr,nullptr,nullptr,
          annotated ? annotation("source_function") : DINodeArray());
      function.setSubprogram(scope);
      if (annotated) {
        SmallVector<Metadata *,4> parameters;
        for (auto &arg:function.args())
          parameters.push_back(debug.createParameterVariable(scope,"source_arg",arg.getArgNo()+1,file,23,
              cast<DIType>(signature[arg.getArgNo()+1]),false,DINode::FlagZero,
              annotation("source_parameter")));
        scope->replaceRetainedNodes(MDTuple::get(context,parameters));
      }
    }
    debug.finalize();if (verifyModule(*module,&errs()))return fixtureFailure(__LINE__);
    std::error_code errorCode;raw_fd_ostream out(argv[3],errorCode,sys::fs::OF_None);
    if (errorCode)return 2;WriteBitcodeToFile(*module,out);return 0;
  }
  if (argc!=3 && argc!=4 && argc!=5)return 2;
  ebpfos::BTF image(argv[1]);LLVMContext context;SMDiagnostic error;
  auto module=parseIRFile(argv[2],error,context);
  if (!image.data || !module)return 2;
  if (argc>=4) {
    ebpfos::BTF emitted(argv[3]);if (!emitted.data)return 2;
    ebpfos::ImageTypes nativeTypes(argv[1],module->getDataLayout()), emittedTypes(argv[3],module->getDataLayout());
    for (auto &function:*module) {
      if (function.isIntrinsic() || (argc==4 && function.isDeclaration()))continue;
      if (argc==5 && StringRef(argv[4])=="imports-only" && !function.isDeclaration())continue;
      if (argc==5 && StringRef(argv[4])=="definitions-only" && function.isDeclaration())continue;
      if (function.getName().starts_with("refused_")) {
        if (function.getSubprogram())return fixtureFailure(__LINE__);
        continue;
      }
      auto source=image.find(BTF_KIND_FUNC,function.getName());
      auto target=emitted.find(BTF_KIND_FUNC,function.getName());
      std::set<std::pair<unsigned,unsigned>> seen;
      if (source.size()!=1 || target.size()!=1)return fixtureFailure(__LINE__);
      auto *logical=function.getMetadata("ebpfos.source.value-abi");
      if (logical) {
        auto *signature=logical->getNumOperands()==1 ? dyn_cast<DISubroutineType>(logical->getOperand(0)) : nullptr;
        if (!signature || !nativeTypes.describes(image.type(source[0])->type,signature) ||
            !function.getSubprogram() || !emittedTypes.describes(emitted.type(target[0])->type,function.getSubprogram()->getType()))
          return fixtureFailure(__LINE__);
      } else if (!sameType(image,image.type(source[0])->type,emitted,emitted.type(target[0])->type,seen)) {
        errs()<<"prototype mismatch: "<<function.getName()<<"\n";return fixtureFailure(__LINE__);
      }
    }
  }
  if (argc==5)return 0;
  auto name=[&](unsigned id){return image.name(image.strip(id));};
  for (const char *symbol:{"refused_parameter","refused_member","refused_graph_seed","refused_graph_cached"})
    if (!module->getFunction(symbol) || module->getFunction(symbol)->getSubprogram())return fixtureFailure(__LINE__);
  for (const char *symbol:{"follow","read_value","container","bad_container","bits","narrow","restore","same","mixed","union_read","flag_read"}) {
    auto *function=module->getFunction(symbol);
    if (!function || !function->getSubprogram())return fixtureFailure(__LINE__);
    unsigned fields=0,containers=0,integerPointers=0;
    for (Instruction &instruction:instructions(function)) {
      if (auto *access=instruction.getMetadata("ebpfos.btf.access")) {
        ++fields;auto *field=image.type(image.strip(number(access,2)));
        if (StringRef(symbol)=="follow" && (!btf_is_ptr(field) || name(field->type)!="child"))return fixtureFailure(__LINE__);
      }
      if (instruction.getMetadata("ebpfos.btf.container")) {
        ++containers;auto *fact=instruction.getMetadata("ebpfos.btf.pointee");
        if (!fact || name(number(fact,0))!="parent" || number(fact,1))return fixtureFailure(__LINE__);
      }
      if (instruction.getType()->isIntegerTy() && instruction.getMetadata("ebpfos.btf.pointee"))++integerPointers;
      if ((StringRef(symbol)=="narrow" || StringRef(symbol)=="restore") && isa<IntToPtrInst>(instruction) &&
          instruction.getMetadata("ebpfos.btf.pointee"))return fixtureFailure(__LINE__);
      if (StringRef(symbol)=="mixed" && isa<SelectInst>(instruction) && instruction.getMetadata("ebpfos.btf.pointee"))return fixtureFailure(__LINE__);
    }
    if (StringRef(symbol)=="follow" && !fields)return fixtureFailure(__LINE__);
    if (StringRef(symbol)=="bits" && !integerPointers)return fixtureFailure(__LINE__);
    if (StringRef(symbol)=="container" && containers!=1)return fixtureFailure(__LINE__);
    if (StringRef(symbol)=="bad_container" && containers)return fixtureFailure(__LINE__);
    if (StringRef(symbol)=="union_read" && fields)return fixtureFailure(__LINE__);
  }
  return 0;
}
