// SPDX-License-Identifier: GPL-2.0-only
#include "native_entry_pointees.h"
#include <llvm/IR/IRBuilder.h>
#include <llvm/IR/Verifier.h>
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/Support/FileSystem.h>
#include <cassert>
#include <fstream>
#include <cstdio>
using namespace llvm;
int main(int argc,char **argv) {
  assert(argc==2);
  unsigned checks=0;
  for (unsigned variant=0;variant<37;++variant) {
    bool writer=variant>=25 && variant!=35;
    auto *btf=btf__new_empty();
    int word=btf__add_int(btf,"unsigned long",8,0);
    const char *nativeName=variant>=35 ? "":"object";
    int record=variant==12 ? btf__add_union(btf,nativeName,16) : btf__add_struct(btf,nativeName,16);
    assert(btf__add_field(btf,"first",word,0,0)==0);
    assert(btf__add_field(btf,"second",word,variant==12 ? 0:64,0)==0);
    int pointer=btf__add_ptr(btf,(variant==11 || variant==33) ? 0:record);
    int prototype=btf__add_func_proto(btf,word);
    assert(btf__add_func_param(btf,"input",pointer)==0);
    assert(btf__add_func(btf,"native_entry",BTF_FUNC_GLOBAL,prototype)>0);
    __u32 bytes=0;const void *raw=btf__raw_data(btf,&bytes);
    std::string path=std::string(argv[1])+"/native-"+std::to_string(variant)+".btf";
    {std::ofstream stream(path,std::ios::binary);stream.write((const char *)raw,bytes);}
    btf__free(btf);
    LLVMContext context;Module module("entry-pointee-contract",context);
    module.setDataLayout("e-p:64:64");module.setTargetTriple("bpfel");
    auto *address=PointerType::get(context,variant==10 ? 1:0);
    auto *function=Function::Create(FunctionType::get(Type::getInt64Ty(context),{address},false),
        GlobalValue::ExternalLinkage,"native_entry",module);
    if (variant==14)function->getArg(0)->addAttr(Attribute::getWithByValType(context,Type::getInt64Ty(context)));
    DIBuilder debug(module);auto *file=debug.createFile("input.c","/");
    debug.createCompileUnit(dwarf::DW_LANG_C11,file,"class control",false,"",0);
    auto *integer=debug.createBasicType("unsigned long",64,dwarf::DW_ATE_unsigned);
    // Source and native layouts must agree, including same-sized field order.
    // The recovered description comes from actual BTF and keeps its spelling.
    auto *sourceRecord=debug.createStructType(file,(variant==2 || variant==30) ? "wrong":nativeName,file,1,
        variant==16 ? 64:128,64,DINode::FlagZero,nullptr,debug.getOrCreateArray({}));
    sourceRecord=MDNode::replaceWithDistinct(sourceRecord->clone());
    SmallVector<Metadata *,2> fields;
    fields.push_back(debug.createMemberType(sourceRecord,"first",file,1,64,0,
        (variant==17 || variant==18 || variant==26) ? 64:0,DINode::FlagZero,integer));
    if (variant!=16)fields.push_back(debug.createMemberType(sourceRecord,"second",file,1,
        64,0,(variant==17 || variant==18 || variant==26) ? 0:64,DINode::FlagZero,integer));
    debug.replaceArrays(sourceRecord,debug.getOrCreateArray(fields));
    DIType *sourceType=variant==18 ? static_cast<DIType *>(
        debug.createTypedef(sourceRecord,"view_alias",file,1,file)):sourceRecord;
    auto *logical=debug.createPointerType(sourceType,variant==9 ? 32:64);
    auto *erased=debug.createPointerType(nullptr,64,0,variant==13 ? std::optional<unsigned>(0):std::nullopt);
    if (writer) {
      auto *byte=debug.createBasicType("unsigned char",variant==29 ? 16:8,dwarf::DW_ATE_unsigned_char);
      auto *array=debug.createArrayType(256,8,byte,
          debug.getOrCreateArray({debug.getOrCreateSubrange(0,32)}));
      erased=debug.createPointerType(array,64);
      if (variant!=27)function->addParamAttr(0,Attribute::get(context,
          "ebpfos.enclosing.writer.extent",variant==28 ? "31":"32"));
    }
    DIType *physical=variant==3 ? logical:erased;
    auto *signature=debug.createSubroutineType(debug.getOrCreateTypeArray({integer,physical}));
    auto *scope=debug.createFunction(file,"native_entry","native_entry",file,1,signature,1,
        DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
    function->setSubprogram(scope);
    auto *source=debug.createSubroutineType(debug.getOrCreateTypeArray({integer,variant==1 ? erased:logical}));
    if (variant!=8)function->setMetadata("ebpfos.source.value-abi",MDNode::get(context,{source}));
    SmallVector<Metadata *,2> annotations;
    auto tag=[&](StringRef value) {annotations.push_back(MDTuple::get(context,
        {MDString::get(context,"btf_decl_tag"),MDString::get(context,value)}));};
    if (variant!=7)tag(writer ? "arg:nonnull":variant==4 ? "arg:trusted":"arg:untrusted");
    if (variant==5)tag("arg:nonnull");
    if (variant==6)tag("arg:ctx");
    if (variant==15)tag("arg:mem_size:16");
    if (variant==19 || variant==23)tag("arg:readonly");
    if (variant==20 || variant==21)tag("arg:nullable");
    if (variant==21 || variant==23)tag("arg:nonnull");
    if (variant==22)tag("arg:unknown");
    if (variant==24)tag("arg:trusted");
    if (variant==31)tag("arg:mem_size:32");
    if (variant==32)tag("arg:readonly");
    if (variant==34)tag("arg:trusted");
    auto *variable=debug.createParameterVariable(scope,"input",1,file,1,physical,true,
        DINode::FlagZero,debug.getOrCreateArray(annotations));
    IRBuilder<> builder(BasicBlock::Create(context,"entry",function));
    auto *identity=builder.CreatePtrToInt(function->getArg(0),builder.getInt64Ty());
    auto *ret=builder.CreateRet(identity);
    debug.insertDbgValueIntrinsic(function->getArg(0),variable,debug.createExpression(),
        DILocation::get(context,1,0,scope),ret);
    debug.finalize();
    auto *saved=function->getMetadata("ebpfos.source.value-abi");
    unsigned instructionsBefore=function->getInstructionCount();
    ebpfos::ImageTypes types(path.c_str(),module.getDataLayout());
    unsigned changed=component_link::restoreNativePointees(*function,types);
    bool expected=variant==0 || variant==5 || variant==13 || variant==19 ||
        variant==20 || variant==23 || variant==25 || variant==32 || variant==36;
    if (changed!=unsigned(expected))std::fprintf(stderr,"variant %u changed %u expected %u\n",variant,changed,unsigned(expected));
    assert(changed==unsigned(expected));
    assert(function->getInstructionCount()==instructionsBefore);
    assert(ret->getReturnValue()==identity && function->getArg(0)->getType()==address);
    assert(function->getMetadata("ebpfos.source.value-abi")==saved);
    if (expected) {
      auto *recovered=cast<DIDerivedType>(function->getSubprogram()->getType()->getTypeArray()[1]);
      assert(cast<DICompositeType>(recovered->getBaseType())->getSizeInBits()==128);
      bool untrusted=false;
      for (DINode *node:function->getSubprogram()->getRetainedNodes())
        if (auto *parameter=dyn_cast<DILocalVariable>(node);parameter&&parameter->getArg()==1) {
          assert(parameter->getType()==recovered &&
              parameter->getAnnotations().get()==variable->getAnnotations().get());
          auto *tuple=cast<MDTuple>(parameter->getAnnotations().get()->getOperand(0));
          untrusted=cast<MDString>(tuple->getOperand(1))->getString()=="arg:untrusted";
        }
      assert(untrusted==!writer);
    }
    assert(component_link::restoreNativePointees(*function,types)==0);
    assert(!verifyModule(module,&errs()));++checks;
  }
  for(unsigned variant=0;variant<20;++variant) {
    LLVMContext context;Module module("scalar-entry-pointee",context);
    module.setDataLayout("e-p:64:64");module.setTargetTriple("bpfel");
    auto *image=btf__new_empty();unsigned bits=variant==1?16:32;
    assert(btf__add_int(image,"unsigned long",8,0)>0);
    int scalar=variant==2?btf__add_enum(image,"choice",4):
        variant==3?btf__add_enum64(image,"wide_choice",8,false):
        btf__add_int(image,"word",bits/8,variant==1?BTF_INT_SIGNED:0);
    if(variant==2)assert(!btf__add_enum_value(image,"zero",0));
    if(variant==3){assert(!btf__add_enum64_value(image,"zero",0));bits=64;}
    unsigned target=scalar;
    if(variant==4)target=btf__add_const(image,scalar);
    if(variant==5)target=btf__add_typedef(image,"word_alias",scalar);
    if(variant==10)target=0;
    if(variant==11)target=btf__add_ptr(image,scalar);
    if(variant==12){target=btf__add_union(image,"overlap",4);btf__add_field(image,"word",scalar,0,0);}
    if(variant==13)target=btf__add_float(image,"real",4);
    if(variant==17)target=btf__add_array(image,scalar,scalar,2);
    int pointer=btf__add_ptr(image,target),prototype=btf__add_func_proto(image,scalar);
    assert(!btf__add_func_param(image,"input",pointer));
    assert(btf__add_func(image,"scalar_entry",BTF_FUNC_GLOBAL,prototype)>0);
    __u32 bytes=0;const void *raw=btf__raw_data(image,&bytes);
    auto path=std::string(argv[1])+"/scalar-"+std::to_string(variant)+".btf";
    {std::ofstream stream(path,std::ios::binary);stream.write((const char *)raw,bytes);}btf__free(image);
    DIBuilder debug(module);auto *file=debug.createFile("input.c","/");
    debug.createCompileUnit(dwarf::DW_LANG_C11,file,"scalar control",false,"",0);
    DIType *leaf=debug.createBasicType("word",variant==8?64:bits,
        variant==1||variant==9?dwarf::DW_ATE_signed:dwarf::DW_ATE_unsigned);
    if(variant==2||variant==3)leaf=debug.createEnumerationType(file,variant==2?"choice":"wide_choice",file,1,bits,bits,
        debug.getOrCreateArray({debug.createEnumerator("zero",0,variant==3)}),leaf);
    if(variant==4)leaf=debug.createQualifiedType(dwarf::DW_TAG_const_type,leaf);
    if(variant==5)leaf=debug.createTypedef(leaf,"word_alias",file,1,file);
    auto *logical=debug.createPointerType(leaf,64);
    DIType *view=debug.createPointerType(nullptr,64);
    bool writer=variant==6||variant==7||variant==19;
    auto *address=PointerType::get(context,variant==18?1:0);
    auto *function=Function::Create(FunctionType::get(Type::getInt32Ty(context),{address},false),
        GlobalValue::ExternalLinkage,"scalar_entry",module);
    if(writer){
      unsigned extent=variant==7?16:4;
      auto *byte=debug.createBasicType("unsigned char",8,dwarf::DW_ATE_unsigned_char);
      view=debug.createPointerType(debug.createArrayType(extent*8,8,byte,
          debug.getOrCreateArray({debug.getOrCreateSubrange(0,extent)})),64);
      function->addParamAttr(0,Attribute::get(context,"ebpfos.byte.writer.extent",std::to_string(extent)));
    }
    auto *result=debug.createBasicType("unsigned int",32,dwarf::DW_ATE_unsigned);
    auto *scope=debug.createFunction(file,"scalar_entry","scalar_entry",file,1,
        debug.createSubroutineType(debug.getOrCreateTypeArray({result,view})),1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
    function->setSubprogram(scope);
    function->setMetadata("ebpfos.source.value-abi",MDNode::get(context,{
        debug.createSubroutineType(debug.getOrCreateTypeArray({result,logical}))}));
    SmallVector<Metadata *,3> tags;
    auto tag=[&](StringRef value){tags.push_back(MDTuple::get(context,{MDString::get(context,"btf_decl_tag"),MDString::get(context,value)}));};
    if(variant!=15)tag(variant==14?"arg:trusted":writer?"arg:nonnull":"arg:untrusted");
    if(variant==16)tag("arg:mem_size:4");
    if(variant==19)tag("arg:ctx");
    auto *parameter=debug.createParameterVariable(scope,"input",1,file,1,view,true,DINode::FlagZero,debug.getOrCreateArray(tags));
    IRBuilder<> builder(BasicBlock::Create(context,"entry",function));auto *ret=builder.CreateRet(builder.getInt32(0));
    debug.insertDbgValueIntrinsic(function->getArg(0),parameter,debug.createExpression(),DILocation::get(context,1,0,scope),ret);debug.finalize();
    auto attrs=function->getAttributes();auto *saved=function->getMetadata("ebpfos.source.value-abi");
    unsigned before=function->getInstructionCount();ebpfos::ImageTypes types(path.c_str(),module.getDataLayout());
    unsigned changed=component_link::restoreNativePointees(*function,types);
    bool expected=variant<8;
    if(changed!=unsigned(expected))std::fprintf(stderr,"scalar variant %u changed %u expected %u\n",variant,changed,unsigned(expected));
    assert(changed==unsigned(expected));assert(function->getInstructionCount()==before);
    assert(function->getAttributes()==attrs && function->getMetadata("ebpfos.source.value-abi")==saved);
    if(expected)for(DINode *node:function->getSubprogram()->getRetainedNodes())
      if(auto *variable=dyn_cast<DILocalVariable>(node);variable&&variable->getArg()==1)
        assert(variable->getAnnotations().get()==parameter->getAnnotations().get());
    assert(!component_link::restoreNativePointees(*function,types));assert(!verifyModule(module,&errs()));++checks;
  }
  for(unsigned variant=0;variant<16;++variant) {
    auto *image=btf__new_empty();int word=btf__add_int(image,"unsigned long",8,0);
    int values=btf__add_array(image,word,word,variant==2?3:6);
    if(variant==2)values=btf__add_array(image,word,values,2);
    int object=btf__add_struct(image,"matrix",56);
    assert(!btf__add_field(image,"values",values,0,0));
    assert(!btf__add_field(image,"guard",word,384,0));
    int pointer=btf__add_ptr(image,object),prototype=btf__add_func_proto(image,word);
    assert(!btf__add_func_param(image,"input",pointer));
    assert(btf__add_func(image,"matrix_entry",BTF_FUNC_GLOBAL,prototype)>0);
    __u32 size=0;const void *raw=btf__raw_data(image,&size);
    auto path=std::string(argv[1])+"/matrix-"+std::to_string(variant)+".btf";
    {std::ofstream stream(path,std::ios::binary);stream.write((const char *)raw,size);}btf__free(image);
    LLVMContext context;Module module("matrix-entry",context);module.setDataLayout("e-p:64:64");
    module.setTargetTriple("bpfel");DIBuilder debug(module);auto *file=debug.createFile("matrix.c","/");
    debug.createCompileUnit(dwarf::DW_LANG_C11,file,"array control",false,"",0);
    auto *integer=debug.createBasicType("unsigned long",64,dwarf::DW_ATE_unsigned);
    auto *leaf=variant==5 ? debug.createBasicType("long",64,dwarf::DW_ATE_signed):integer;
    auto *count=ConstantAsMetadata::get(ConstantInt::get(Type::getInt64Ty(context),2));
    Metadata *lower=variant==13 ? static_cast<Metadata *>(debug.createExpression({dwarf::DW_OP_constu,0})):
        ConstantAsMetadata::get(ConstantInt::get(Type::getInt64Ty(context),variant==12?1:0));
    Metadata *stride=variant==14 ? ConstantAsMetadata::get(ConstantInt::get(Type::getInt64Ty(context),64)):nullptr;
    auto *first=DISubrange::get(context,count,lower,nullptr,stride);
    auto *last=debug.getOrCreateSubrange(0,variant==4?4:3);
    DIType *array;
    if(variant==0) {
      auto *inner=debug.createArrayType(192,64,leaf,debug.getOrCreateArray({last}));
      array=debug.createArrayType(384,64,inner,debug.getOrCreateArray({first}));
    } else array=debug.createArrayType(variant==9?448:384,64,leaf,
        debug.getOrCreateArray(variant==3 ? SmallVector<Metadata *,2>{debug.getOrCreateSubrange(0,6)}:
            SmallVector<Metadata *,2>{first,last}));
    auto *record=debug.createStructType(file,"matrix",file,1,448,64,DINode::FlagZero,nullptr,
        debug.getOrCreateArray({}));
    auto *field=debug.createMemberType(record,variant==10?"renamed":"values",file,1,384,64,0,DINode::FlagZero,array);
    debug.replaceArrays(record,debug.getOrCreateArray({field,
        debug.createMemberType(record,"guard",file,1,64,64,384,DINode::FlagZero,integer)}));
    auto *physical=debug.createPointerType(record,64);
    DIType *logical=physical;
    if(variant==6)logical=debug.createPointerType(debug.createStructType(file,"other",file,1,448,64,
        DINode::FlagZero,nullptr,debug.getOrCreateArray({field})),64);
    auto *address=PointerType::get(context,variant==11?1:0);
    auto *function=Function::Create(FunctionType::get(Type::getInt64Ty(context),{address},false),
        GlobalValue::ExternalLinkage,"matrix_entry",module);
    auto *scope=debug.createFunction(file,"matrix_entry","matrix_entry",file,1,
        debug.createSubroutineType(debug.getOrCreateTypeArray({integer,physical})),1,
        DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
    function->setSubprogram(scope);
    function->setMetadata("ebpfos.source.value-abi",MDNode::get(context,{
        debug.createSubroutineType(debug.getOrCreateTypeArray({integer,logical}))}));
    SmallVector<Metadata *,3> tags;
    auto tag=[&](StringRef text){tags.push_back(MDTuple::get(context,{
        MDString::get(context,"btf_decl_tag"),MDString::get(context,text)}));};
    tag(variant==7?"arg:trusted":"arg:untrusted");
    if(variant==8 || variant==15)tag("arg:nonnull");
    if(variant==15)tag("arg:nullable");
    auto *parameter=debug.createParameterVariable(scope,"input",1,file,1,physical,true,
        DINode::FlagZero,debug.getOrCreateArray(tags));
    IRBuilder<> builder(BasicBlock::Create(context,"entry",function));
    auto *storage=StructType::get(context,{ArrayType::get(ArrayType::get(builder.getInt64Ty(),3),2),builder.getInt64Ty()});
    auto *tail=builder.CreateInBoundsGEP(storage,function->getArg(0),
        {builder.getInt32(0),builder.getInt32(0),builder.getInt32(1),builder.getInt32(2)});
    auto *head=builder.CreateInBoundsGEP(storage,function->getArg(0),
        {builder.getInt32(0),builder.getInt32(0),builder.getInt32(0),builder.getInt32(0)});
    auto *next=builder.CreateAdd(builder.CreateLoad(builder.getInt64Ty(),tail),builder.getInt64(17));
    builder.CreateStore(next,tail);
    auto *identity=builder.CreateXor(builder.CreateLoad(builder.getInt64Ty(),head),next);
    auto *ret=builder.CreateRet(identity);
    debug.insertDbgValueIntrinsic(function->getArg(0),parameter,debug.createExpression(),
        DILocation::get(context,1,0,scope),ret);debug.finalize();
    auto attrs=function->getAttributes();auto *saved=function->getMetadata("ebpfos.source.value-abi");
    unsigned before=function->getInstructionCount();ebpfos::ImageTypes types(path.c_str(),module.getDataLayout());
    auto save=[&](const char *arm){if(variant!=1)return;std::error_code error;
      raw_fd_ostream stream(std::string(argv[1])+"/matrix-body-"+arm+".bc",error,sys::fs::OF_None);
      assert(!error);WriteBitcodeToFile(module,stream);};
    save("before");
    unsigned changed=component_link::restoreNativePointees(*function,types);
    bool expected=variant==0 || variant==1 || variant==8;
    if(changed!=unsigned(expected))std::fprintf(stderr,"matrix variant %u changed %u expected %u\n",variant,changed,unsigned(expected));
    assert(changed==unsigned(expected));assert(function->getInstructionCount()==before);
    assert(function->getAttributes()==attrs && function->getMetadata("ebpfos.source.value-abi")==saved);
    assert(ret->getReturnValue()==identity && function->getArg(0)->getType()==address);
    if(expected) {
      auto *recovered=cast<DIDerivedType>(function->getSubprogram()->getType()->getTypeArray()[1]);
      assert(ebpfos::objectParameterLayout(types,pointer,recovered));
      assert(!component_link::nativeArrayShapeMismatch(types,pointer,recovered));
      auto *matrix=cast<DICompositeType>(recovered->getBaseType());
      auto *values=cast<DICompositeType>(cast<DIDerivedType>(matrix->getElements()[0])->getBaseType());
      assert(values->getElements().size()==1 && values->getSizeInBits()==384);
      for(DINode *node:function->getSubprogram()->getRetainedNodes())
        if(auto *variable=dyn_cast<DILocalVariable>(node);variable&&variable->getArg()==1)
          assert(variable->getAnnotations().get()==parameter->getAnnotations().get());
    }
    assert(!component_link::restoreNativePointees(*function,types));assert(!verifyModule(module,&errs()));++checks;
    save("after");
  }
  // An opaque address-only source may use the image's complete entry
  // description, while every role, original ABI and instruction stays intact.
  for(unsigned variant=0;variant<12;++variant) {
    auto *image=btf__new_empty();int word=btf__add_int(image,"unsigned long",8,0);
    int object=btf__add_struct(image,"opaque",8);assert(!btf__add_field(image,"value",word,0,0));
    int pointer=btf__add_ptr(image,object),prototype=btf__add_func_proto(image,word);
    assert(!btf__add_func_param(image,"input",pointer));
    assert(btf__add_func(image,"opaque_entry",BTF_FUNC_GLOBAL,prototype)>0);
    __u32 size=0;const void *raw=btf__raw_data(image,&size);
    auto path=std::string(argv[1])+"/opaque-"+std::to_string(variant)+".btf";
    {std::ofstream stream(path,std::ios::binary);stream.write((const char *)raw,size);}btf__free(image);
    LLVMContext context;Module module("opaque-entry",context);module.setDataLayout("e-p:64:64");
    module.setTargetTriple("bpfel");DIBuilder debug(module);auto *file=debug.createFile("opaque.c","/");
    debug.createCompileUnit(dwarf::DW_LANG_C11,file,"opaque control",false,"",0);
    auto *integer=debug.createBasicType("unsigned long",64,dwarf::DW_ATE_unsigned);
    auto forward=[&](StringRef name) {return debug.createPointerType(
        debug.createForwardDecl(dwarf::DW_TAG_structure_type,name,file,file,1),64);};
    auto *logical=forward(variant==1?"other":"opaque");
    auto *physical=variant==2?forward("other"):logical;
    auto *function=Function::Create(FunctionType::get(Type::getInt64Ty(context),
        {PointerType::get(context,0)},false),GlobalValue::ExternalLinkage,"opaque_entry",module);
    auto *scope=debug.createFunction(file,"opaque_entry","opaque_entry",file,1,
        debug.createSubroutineType(debug.getOrCreateTypeArray({integer,physical})),1,
        DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
    function->setSubprogram(scope);auto *saved=MDNode::get(context,{
        debug.createSubroutineType(debug.getOrCreateTypeArray({integer,logical}))});
    function->setMetadata("ebpfos.source.value-abi",saved);
    SmallVector<Metadata *,2> tags;
    auto tag=[&](StringRef text) {tags.push_back(MDTuple::get(context,{
        MDString::get(context,"btf_decl_tag"),MDString::get(context,text)}));};
    if(variant!=10)tag("arg:untrusted");
    if(variant==8)tag("arg:ctx");
    if(variant==9)tag("arg:nullable");
    if(variant==11)tag("arg:trusted");
    auto *parameter=debug.createParameterVariable(scope,"input",1,file,1,physical,true,
        DINode::FlagZero,debug.getOrCreateArray(tags));
    IRBuilder<> builder(BasicBlock::Create(context,"entry",function));
    Value *input=function->getArg(0);
    if(variant==3)builder.CreateLoad(builder.getInt64Ty(),input);
    if(variant==4)input=builder.CreateConstGEP1_64(builder.getInt8Ty(),input,1);
    if(variant==5) {
      auto *callee=Function::Create(FunctionType::get(builder.getVoidTy(),{input->getType()},false),
          GlobalValue::ExternalLinkage,"unknown",module);
      builder.CreateCall(callee,{input});
    }
    auto *bits=builder.CreatePtrToInt(input,variant==6?builder.getInt32Ty():builder.getInt64Ty());
    auto *output=new GlobalVariable(module,bits->getType(),false,GlobalValue::ExternalLinkage,nullptr,"output");
    auto *spill=builder.CreateStore(variant==7?builder.CreateAdd(bits,builder.getInt64(1)):bits,output);
    auto *ret=builder.CreateRet(builder.getInt64(0));
    debug.insertDbgValueIntrinsic(function->getArg(0),parameter,debug.createExpression(),
        DILocation::get(context,1,0,scope),ret);debug.finalize();
    auto attributes=function->getAttributes();unsigned before=function->getInstructionCount();
    ebpfos::ImageTypes types(path.c_str(),module.getDataLayout());
    unsigned changed=component_link::restoreNativePointees(*function,types);
    bool expected=variant==0 || variant==9 || variant==10;
    assert(changed==unsigned(expected));assert(function->getInstructionCount()==before);
    assert(function->getAttributes()==attributes && function->getMetadata("ebpfos.source.value-abi")==saved);
    assert(spill->getPointerOperand()==output && ret->getReturnValue()==builder.getInt64(0));
    if(expected) {
      auto *view=cast<DIDerivedType>(function->getSubprogram()->getType()->getTypeArray()[1]);
      assert(cast<DICompositeType>(view->getBaseType())->getSizeInBits()==64);
      for(DINode *node:function->getSubprogram()->getRetainedNodes())
        if(auto *variable=dyn_cast<DILocalVariable>(node);variable && variable->getArg()==1)
          assert(variable->getAnnotations().get()==parameter->getAnnotations().get());
    }
    assert(!component_link::restoreNativePointees(*function,types));assert(!verifyModule(module,&errs()));++checks;
  }
  std::printf("native entry pointee family: %u controls, instructions/roles unchanged, repeat0 (host only)\n",checks);
}
