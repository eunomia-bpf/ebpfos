// SPDX-License-Identifier: GPL-2.0-only
#include "function_route/route_btf.h"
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
int main(int argc,char **argv) {
  if (argc==5 && StringRef(argv[1])=="--describe-global-types") {
    LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[2],error,context);
    if (!module)return 2;
    auto *storage=module->getGlobalVariable("component_storage");
    SmallVector<DIGlobalVariableExpression *,2> descriptions;
    if (!storage)return 1;storage->getDebugInfo(descriptions);
    if (descriptions.size()!=1)return 1;
    auto *source=descriptions[0]->getVariable();
    auto *pointer=dyn_cast<DIDerivedType>(source->getType());
    if (!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type)return 1;
    DIBuilder debug(*module,true);bool lost=StringRef(argv[4]).starts_with("lost");
    DIScope *scope=source->getScope();
    for (StringRef name:{"native_pointer","native_const","native_tag"}) {
      auto *global=module->getGlobalVariable(name);if (!global)return 1;
      DIType *type=lost ? debug.createPointerType(nullptr,64) : pointer;
      if (!lost && name=="native_const")
        type=debug.createPointerType(debug.createQualifiedType(dwarf::DW_TAG_const_type,
            pointer->getBaseType()),64);
      if (!lost && name=="native_tag") {
        auto *tag=MDTuple::get(context,{MDString::get(context,"btf_type_tag"),MDString::get(context,"borrowed")});
        type=debug.createPointerType(pointer->getBaseType(),64,0,std::nullopt,"",debug.getOrCreateArray({tag}));
      }
      DINodeArray annotations;
      if (name=="native_pointer") {
        auto *tag=MDTuple::get(context,{MDString::get(context,"btf_decl_tag"),MDString::get(context,"source_global")});
        annotations=debug.getOrCreateArray({tag});
      }
      global->addDebugInfo(debug.createGlobalVariableExpression(scope,name,name,
          source->getFile(),source->getLine(),type,false,false,nullptr,nullptr,nullptr,64,annotations));
    }
    auto *wrong=module->getGlobalVariable("wrong_abi");if (!wrong)return 1;
    wrong->addDebugInfo(debug.createGlobalVariableExpression(source->getFile(),"wrong_abi","wrong_abi",
        source->getFile(),source->getLine(),debug.createBasicType("unsigned long",64,dwarf::DW_ATE_unsigned),false,false));
    debug.finalize();
    if (verifyModule(*module,&errs()))return 1;
    std::error_code errorCode;raw_fd_ostream out(argv[3],errorCode,sys::fs::OF_None);
    if (errorCode)return 2;WriteBitcodeToFile(*module,out);return 0;
  }
  if (argc==4 && StringRef(argv[1])=="--duplicate-var") {
    ebpfos::BTF image(argv[2]);if (!image.data)return 2;
    auto ids=image.find(BTF_KIND_VAR,"native_pointer");
    if (ids.size()!=1 || btf__add_var(image.data,"native_pointer",BTF_VAR_GLOBAL_ALLOCATED,
        image.type(ids[0])->type)<0)return 1;
    __u32 size;auto *data=btf__raw_data(image.data,&size);
    std::error_code error;raw_fd_ostream out(argv[3],error,sys::fs::OF_None);
    if (error || !data)return 2;out.write(static_cast<const char *>(data),size);return 0;
  }
  if (argc==4 && StringRef(argv[1])=="--erase-global-types") {
    LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[2],error,context);
    if (!module)return 2;
    SmallPtrSet<DIGlobalVariableExpression *,8> erased;
    for (auto &global:module->globals())if (global.getSection()==".ksyms") {
      SmallVector<DIGlobalVariableExpression *,2> descriptions;global.getDebugInfo(descriptions);
      erased.insert(descriptions.begin(),descriptions.end());global.eraseMetadata(LLVMContext::MD_dbg);
    }
    if (auto *units=module->getNamedMetadata("llvm.dbg.cu"))
      for (auto *node:units->operands())if (auto *cu=dyn_cast<DICompileUnit>(node)) {
        SmallVector<Metadata *,8> retained;
        for (auto *expression:cu->getGlobalVariables())
          if (!erased.count(expression))retained.push_back(expression);
        cu->replaceGlobalVariables(DIGlobalVariableExpressionArray(MDTuple::get(context,retained)));
      }
    if (verifyModule(*module,&errs()))return 1;
    std::error_code errorCode;raw_fd_ostream out(argv[3],errorCode,sys::fs::OF_None);
    if (errorCode)return 2;WriteBitcodeToFile(*module,out);return 0;
  }
  if (argc==5 && (StringRef(argv[4])=="globals-only" || StringRef(argv[4])=="globals-partial")) {
    ebpfos::BTF image(argv[1]),emitted(argv[3]);
    LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[2],error,context);
    if (!image.data || !emitted.data || !module)return 2;
    unsigned checked=0;
    for (auto &global:module->globals()) {
      if (!global.isDeclaration() || global.getSection()!=".ksyms" ||
          !global.getValueType()->isPointerTy())continue;
      auto source=image.find(BTF_KIND_VAR,global.getName());
      if (source.size()!=1)continue;
      auto target=emitted.find(BTF_KIND_VAR,global.getName());
      std::set<std::pair<unsigned,unsigned>> seen;
      bool partial=StringRef(argv[4])=="globals-partial";
      if (partial && target.size()==1) {
        auto *pointer=emitted.type(emitted.strip(emitted.type(target[0])->type));
        if (!pointer || !btf_is_ptr(pointer))return 1;
        auto *record=emitted.type(emitted.strip(pointer->type));
        if (!record || !(btf_is_struct(record) || btf_is_union(record)))return 1;
      }
      if (target.size()!=1 || !sameType(image,image.type(source[0])->type,
          emitted,emitted.type(target[0])->type,seen,partial)) {
        errs()<<"global type differs from native VAR: "<<global.getName()<<'\n';return 1;
      }
      ++checked;
    }
    return checked ? 0 : 1;
  }
  if (argc==4 && StringRef(argv[1])=="--add-admission-root") {
    LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[2],error,context);
    if (!module)return 2;
    auto *source=module->getFunction("forward_parameter");
    if (!source || source->isVarArg())return 1;
    auto *root=Function::Create(FunctionType::get(Type::getInt32Ty(context),
        {PointerType::get(context,0)},false),GlobalValue::ExternalLinkage,
        "definition_root",*module);
    root->setSection("fentry/forward_parameter");
    // Test-only admission metadata enables the normal contract consumer.
    SmallVector<Metadata *,9> contract(9,MDString::get(context,"fixture"));
    root->setMetadata("ebpfos.route.admission",MDTuple::get(context,contract));
    IRBuilder<> body(BasicBlock::Create(context,"entry",root));
    SmallVector<Value *,4> arguments;
    for (auto &argument:source->args()) {
      auto *slot=body.CreateGEP(body.getInt64Ty(),root->getArg(0),body.getInt64(argument.getArgNo()));
      arguments.push_back(body.CreateLoad(argument.getType(),slot));
    }
    body.CreateCall(source,arguments);body.CreateRet(body.getInt32(0));
    if (verifyModule(*module,&errs()))return 1;
    std::error_code errorCode;raw_fd_ostream out(argv[3],errorCode,sys::fs::OF_None);
    if (errorCode)return 2;WriteBitcodeToFile(*module,out);return 0;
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
          scope->getFile()->getFilename()!="erased-import-fixture"))return 1;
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
        if (!check(dyn_cast<DILocalVariable>(node)))return 1;
      for (auto &instruction:instructions(function))
        if (auto *value=dyn_cast<DbgVariableIntrinsic>(&instruction))
          if (!check(value->getVariable()))return 1;
    }
    return checked ? 0 : 1;
  }
  if (argc==4 && StringRef(argv[1])=="--check-source-records") {
    LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[2],error,context);
    if (!module)return 2;
    auto *function=module->getFunction("source_only_record");
    if (!function || function->arg_size()!=1)return 1;
    bool expected=StringRef(argv[3])=="matched";
    unsigned fields=0;
    for (auto &instruction:instructions(function))
      fields+=instruction.getMetadata("ebpfos.btf.access")!=nullptr;
    if (function->getAttributes().hasParamAttr(0,"ebpfos.btf.pointee")!=expected ||
        fields!=(expected ? 2u : 0u))return 1;
    return 0;
  }
  if (argc==3 && StringRef(argv[1])=="--check-tags") {
    LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[2],error,context);
    if (!module)return 2;
    for (const char *name:{"source_only_tagged","source_only_unknown_tag"}) {
      auto *function=module->getFunction(name);
      if (!function || function->arg_size()!=1)return 1;
      bool known=StringRef(name)=="source_only_tagged";
      if (function->getAttributes().hasParamAttr(0,"ebpfos.btf.pointee")!=known)return 1;
      unsigned fields=0;
      for (auto &instruction:instructions(function))
        fields+=instruction.getMetadata("ebpfos.btf.access")!=nullptr;
      if ((fields!=0)!=known)return 1;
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
    debug.finalize();if (verifyModule(*module,&errs()))return 1;
    std::error_code errorCode;raw_fd_ostream out(argv[3],errorCode,sys::fs::OF_None);
    if (errorCode)return 2;WriteBitcodeToFile(*module,out);return 0;
  }
  if (argc!=3 && argc!=4 && argc!=5)return 2;
  ebpfos::BTF image(argv[1]);LLVMContext context;SMDiagnostic error;
  auto module=parseIRFile(argv[2],error,context);
  if (!image.data || !module)return 2;
  if (argc>=4) {
    ebpfos::BTF emitted(argv[3]);if (!emitted.data)return 2;
    for (auto &function:*module) {
      if (function.isIntrinsic() || (argc==4 && function.isDeclaration()))continue;
      if (argc==5 && StringRef(argv[4])=="imports-only" && !function.isDeclaration())continue;
      if (argc==5 && StringRef(argv[4])=="definitions-only" && function.isDeclaration())continue;
      if (function.getName().starts_with("refused_")) {
        if (function.getSubprogram())return 1;
        continue;
      }
      auto source=image.find(BTF_KIND_FUNC,function.getName());
      auto target=emitted.find(BTF_KIND_FUNC,function.getName());
      std::set<std::pair<unsigned,unsigned>> seen;
      if (source.size()!=1 || target.size()!=1 ||
          !sameType(image,image.type(source[0])->type,emitted,emitted.type(target[0])->type,seen))return 1;
    }
  }
  if (argc==5)return 0;
  auto name=[&](unsigned id){return image.name(image.strip(id));};
  for (const char *symbol:{"refused_parameter","refused_member","refused_graph_seed","refused_graph_cached"})
    if (!module->getFunction(symbol) || module->getFunction(symbol)->getSubprogram())return 1;
  for (const char *symbol:{"follow","read_value","container","bad_container","bits","narrow","restore","same","mixed","union_read","flag_read"}) {
    auto *function=module->getFunction(symbol);
    if (!function || !function->getSubprogram())return 1;
    unsigned fields=0,containers=0,integerPointers=0;
    for (Instruction &instruction:instructions(function)) {
      if (auto *access=instruction.getMetadata("ebpfos.btf.access")) {
        ++fields;auto *field=image.type(image.strip(number(access,2)));
        if (StringRef(symbol)=="follow" && (!btf_is_ptr(field) || name(field->type)!="child"))return 1;
      }
      if (instruction.getMetadata("ebpfos.btf.container")) {
        ++containers;auto *fact=instruction.getMetadata("ebpfos.btf.pointee");
        if (!fact || name(number(fact,0))!="parent" || number(fact,1))return 1;
      }
      if (instruction.getType()->isIntegerTy() && instruction.getMetadata("ebpfos.btf.pointee"))++integerPointers;
      if ((StringRef(symbol)=="narrow" || StringRef(symbol)=="restore") && isa<IntToPtrInst>(instruction) &&
          instruction.getMetadata("ebpfos.btf.pointee"))return 1;
      if (StringRef(symbol)=="mixed" && isa<SelectInst>(instruction) && instruction.getMetadata("ebpfos.btf.pointee"))return 1;
    }
    if (StringRef(symbol)=="follow" && !fields)return 1;
    if (StringRef(symbol)=="bits" && !integerPointers)return 1;
    if (StringRef(symbol)=="container" && containers!=1)return 1;
    if (StringRef(symbol)=="bad_container" && containers)return 1;
    if (StringRef(symbol)=="union_read" && fields)return 1;
  }
  return 0;
}
