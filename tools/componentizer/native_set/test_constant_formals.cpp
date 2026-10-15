// SPDX-License-Identifier: GPL-2.0-only
#include "constant_formal_calls.h"
#include "../component_link/parameter_debug.h"
#include "../idioms/source_initializer_witnesses.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/raw_ostream.h"
#include <fstream>
using namespace llvm;
int main(int argc,char **argv) {
  if(argc==3) {
    LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);if(!module)return 2;
    auto *source=module->getFunction("operation_global");auto *global=module->getGlobalVariable("fixed_global");
    if(!source || !source->getMetadata(ebpfos::nativeConstantFormals) || !global || !global->hasInitializer() ||
        !global->hasAvailableExternallyLinkage() || !isa<ConstantInt>(global->getInitializer()) ||
        !cast<ConstantInt>(global->getInitializer())->isZero())return 3;
    ebpfos::ImageTypes types(argv[2],module->getDataLayout());ebpfos::native_set::List list;list.sources["operation_global"]="operation_global";
    auto match=[](ebpfos::ImageTypes &t,Type *value,unsigned id){auto *type=t.image.type(t.image.strip(id));return type && ((value->isPointerTy() && btf_is_ptr(type)) || (value->isIntegerTy() && btf_is_int(type) && value->getIntegerBitWidth()==type->size*8));};
    if(ebpfos::native_set::bindConstantFormalCalls(*module,list,types,match)!=1)return 4;
    auto *owner=module->getFunction("lowered_global");auto *call=dyn_cast<CallInst>(&owner->getEntryBlock().front());
    if(!call || call->arg_size()!=3 || call->getArgOperand(0)!=global || global->hasZeroLiveUses())return 5;
    ebpfos::preserveInitializerWitnesses(*module);
    if(!global->hasExternalLinkage() || verifyModule(*module,&errs()))return 6;
    outs()<<"extraction-and-storage,pass\n";return 0;
  }
  if(argc!=2)return 2;
  SmallVector<StringRef,24> labels={"tag","global","boolean","normalized","nocall","nocall_cpp","poison","empty_location","empty_live_location","empty_after_constant","missing","conflicting","expression","wrong_width","wrong_type","address","bundle","musttail","byval","wrong_cc","register_metadata","bad_kind","duplicate_live","global_extern","pointer_bits","callback"};
  for(StringRef label:labels) {
    LLVMContext c;Module m(label,c);m.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");m.setTargetTriple("x86_64-unknown-linux-gnu");m.addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
    auto *word=Type::getInt64Ty(c);auto *integer=Type::getInt32Ty(c);auto *ptr=PointerType::getUnqual(c);
    auto *physical=FunctionType::get(word,{ptr,word},false);std::string name="operation_"+label.str();
    auto *source=Function::Create(physical,GlobalValue::InternalLinkage,name,m);
    if(label=="wrong_cc")source->setCallingConv(CallingConv::X86_FastCall);
    if(label=="nocall" || label=="nocall_cpp")source->setCallingConv(CallingConv::Fast);
    source->addFnAttr(Attribute::NoInline);
    if(label=="byval")source->addParamAttr(0,Attribute::getWithByValType(c,word));
    DIBuilder d(m);auto *file=d.createFile("constants.c",".");auto *unit=d.createCompileUnit(label=="nocall_cpp"?dwarf::DW_LANG_C_plus_plus:dwarf::DW_LANG_C11,file,"control",true,"",0);
    auto *u64=d.createBasicType("unsigned long",64,dwarf::DW_ATE_unsigned);auto *u32=d.createBasicType("unsigned int",32,dwarf::DW_ATE_unsigned);auto *boolean=d.createBasicType("_Bool",8,dwarf::DW_ATE_boolean);auto *pointer=d.createPointerType(u64,64);
    bool global=label=="global" || label=="global_extern" || label=="pointer_bits" || label=="callback";
    DIType *fixedType=global?static_cast<DIType *>(pointer):label=="boolean"?static_cast<DIType *>(boolean):u32;
    auto *sig=d.createSubroutineType(d.getOrCreateTypeArray({u64,fixedType,pointer,u64}),DINode::FlagZero,(label=="nocall" || label=="nocall_cpp")?dwarf::DW_CC_nocall:0);
    auto *scope=d.createFunction(unit,name,name,file,1,sig,1,DINode::FlagZero,DISubprogram::SPFlagDefinition|DISubprogram::SPFlagLocalToUnit);source->setSubprogram(scope);
    auto *block=BasicBlock::Create(c,"entry",source);IRBuilder<> b(block);auto *location=DILocation::get(c,1,0,scope);b.SetCurrentDebugLocation(location);
    Constant *fixed=ConstantInt::get(label=="boolean"?Type::getInt1Ty(c):integer,label=="boolean"?0:17);
    if(global) {
      auto *g=new GlobalVariable(m,word,false,GlobalValue::ExternalLinkage,label=="global_extern"?nullptr:ConstantInt::get(word,0),"fixed_global");g->setDSOLocal(true);fixed=g;
      if(label=="pointer_bits")fixed=ConstantExpr::getIntToPtr(ConstantInt::get(word,16),ptr);
      if(label=="callback")fixed=Function::Create(FunctionType::get(Type::getVoidTy(c),false),GlobalValue::ExternalLinkage,"callback",m);
    }
    if(label=="poison")fixed=PoisonValue::get(integer);
    SmallVector<Metadata *,3> variables;
    auto describe=[&](unsigned index,Value *value,DIType *type,DIExpression *expression){auto *var=d.createParameterVariable(scope,"p"+std::to_string(index),index,file,1,type,false);variables.push_back(var);d.insertDbgValueIntrinsic(value,var,expression,location,block);return var;};
    auto *expression=label=="expression"?d.createExpression({dwarf::DW_OP_deref}):d.createExpression();
    DILocalVariable *constant=nullptr;
    if(label!="missing")constant=describe(1,fixed,fixedType,expression);
    if(label=="conflicting")d.insertDbgValueIntrinsic(ConstantInt::get(integer,19),constant,d.createExpression(),location,block);
    if(label=="empty_after_constant")
      cast<DbgValueInst>(d.insertDbgValueIntrinsic(fixed,constant,d.createExpression(),location,block))
          ->setRawLocation(MDNode::get(c,{}));
    describe(2,source->getArg(0),pointer,d.createExpression());describe(3,source->getArg(1),u64,d.createExpression());scope->replaceRetainedNodes(d.getOrCreateArray(variables));
    if(label=="empty_location" || label=="empty_live_location")
      for(Instruction &instruction:*block)
        if(auto *value=dyn_cast<DbgValueInst>(&instruction);
            value && value->getVariable()->getArg()==(label=="empty_location"?1:2))
          value->setRawLocation(MDNode::get(c,{}));
    b.CreateRet(source->getArg(1));
    auto *ownerType=label=="musttail"?physical:FunctionType::get(word,{ptr,word},false);auto *owner=Function::Create(ownerType,GlobalValue::ExternalLinkage,"lowered_"+label.str(),m);IRBuilder<> callBuilder(BasicBlock::Create(c,"entry",owner));
    SmallVector<Value *,2> args{owner->getArg(0),owner->getArg(1)};SmallVector<OperandBundleDef,1> bundles;if(label=="bundle")bundles.emplace_back("deopt",ArrayRef<Value *>({owner->getArg(1)}));auto *call=callBuilder.CreateCall(source,args,bundles);call->setCallingConv(source->getCallingConv());call->setAttributes(source->getAttributes());if(label=="musttail")call->setTailCallKind(CallInst::TCK_MustTail);callBuilder.CreateRet(call);
    if(label=="address")new GlobalVariable(m,ptr,false,GlobalValue::ExternalLinkage,source,"stored");
    d.finalize();
    if(label=="global") {std::error_code ec;raw_fd_ostream output(std::string(argv[1])+"/extraction-input.bc",ec);if(ec)return 2;WriteBitcodeToFile(m,output);}
    auto *facts=ebpfos::sourceNativeConstantFormals(*source);
    if(label=="normalized") {if(!facts || !component_link::normalizePrivateParameters(*source,nullptr,true) || source->getMetadata(ebpfos::nativeConstantFormals)!=facts)return 3;}
    if(label=="register_metadata") {if(!facts)return 3;source->setMetadata(ebpfos::nativeConstantFormals,facts);source->addFnAttr("ebpfos.asm.register-abi");}
    if(label=="bad_kind" || label=="duplicate_live") {
      if(!facts)return 3;auto *rows=cast<MDNode>(facts->getOperand(1));SmallVector<Metadata *,3> changed(rows->operands());auto number=[&](unsigned n){return ConstantAsMetadata::get(ConstantInt::get(integer,n));};
      if(label=="bad_kind")changed[0]=MDNode::get(c,{number(2),ValueAsMetadata::get(fixed)});
      else changed[2]=changed[1];
      source->setMetadata(ebpfos::nativeConstantFormals,MDNode::get(c,{facts->getOperand(0),MDNode::get(c,changed)}));
    }
    btf *image=btf__new_empty();int nativeWord=btf__add_int(image,"unsigned long",8,0);int nativePtr=btf__add_ptr(image,nativeWord);int nativeFixed=global?nativePtr:btf__add_int(image,label=="boolean"?"_Bool":"unsigned int",label=="wrong_width"?8:label=="boolean"?1:4,label=="boolean"?BTF_INT_BOOL:0);
    int proto=btf__add_func_proto(image,nativeWord);btf__add_func_param(image,"fixed",label=="wrong_type"?nativePtr:nativeFixed);btf__add_func_param(image,"state",nativePtr);btf__add_func_param(image,"x",nativeWord);btf__add_func(image,name.c_str(),BTF_FUNC_GLOBAL,proto);
    unsigned size;const void *data=btf__raw_data(image,&size);std::string path=std::string(argv[1])+"/"+label.str()+".btf";std::ofstream out(path,std::ios::binary);out.write(static_cast<const char *>(data),size);out.close();btf__free(image);
    ebpfos::ImageTypes types(path.c_str(),m.getDataLayout());ebpfos::native_set::List list;list.sources[name]=name;
    auto match=[](ebpfos::ImageTypes &t,Type *value,unsigned id){if(!id)return value->isVoidTy();auto *type=t.image.type(t.image.strip(id));return type && ((value->isPointerTy() && btf_is_ptr(type)) || (value->isIntegerTy() && btf_is_int(type) && value->getIntegerBitWidth()==(btf_int_encoding(type)&BTF_INT_BOOL?1:type->size*8)));};
    unsigned count=ebpfos::native_set::bindConstantFormalCalls(m,list,types,match);bool expected=label=="tag" || label=="global" || label=="boolean" || label=="normalized" || label=="nocall";
    if(bool(count)!=expected || verifyModule(m,&errs())){errs()<<"failed "<<label<<" captured="<<bool(facts)<<" changed="<<count<<'\n';return 1;}
    if(expected) {auto *entry=m.getFunction(name);if(!entry || !entry->isDeclaration() || entry->arg_size()!=3)return 4;
      if(label!="normalized"){std::error_code ec;raw_fd_ostream output(std::string(argv[1])+"/"+label.str()+".bc",ec);if(ec)return 2;WriteBitcodeToFile(m,output);}}
    outs()<<label<<",pass\n";
  }
}
