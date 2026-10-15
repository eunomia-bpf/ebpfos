// SPDX-License-Identifier: GPL-2.0-only
// Compiler controls: complete native effect parents and their actual children.
#include "pass.cpp"
#include "llvm/IR/Verifier.h"
#include <fstream>

int main(int argc,char **argv) {
  if(argc<2 || argc>3)return 2;
  bool before=argc==3 && StringRef(argv[2])=="--before";
  auto *types=btf__new_empty();if(!types || libbpf_get_error(types))return 2;
  // Raw BTF has no pointer-size header. libbpf recovers this image's ABI
  // from the original long integer type when it parses the saved control.
  int word=btf__add_int(types,"unsigned long",8,0);
  int prototype=btf__add_func_proto(types,word),code=btf__add_ptr(types,prototype);
  auto child=[&](const char *name) {
    int id=btf__add_struct(types,name,8);
    return id>0 && btf__add_field(types,"value",word,0,0)>=0 ? id : -1;
  };
  int nativeChild=child("child"),duplicateChild=child("child"),unrelated=child("unrelated");
  int taggedChild=child("child"),tag=btf__add_decl_tag(types,"effect_annotation",taggedChild,-1);
  int differentChild=btf__add_struct(types,"child",8);
  if(differentChild<0 || btf__add_field(types,"value",code,0,0)<0)return 2;
  int container=btf__add_struct(types,"alias_container",16);
  if(container<0 || btf__add_field(types,"prefix",word,0,0)<0 ||
     btf__add_field(types,"child",nativeChild,64,0)<0 || btf__add_ptr(types,container)<0)return 2;
  auto parent=[&](const char *name,bool callback,bool small=false) {
    int id=btf__add_struct(types,name,small ? 8 : 32);
    if(id<0 || btf__add_field(types,"child",nativeChild,0,0)<0)return -1;
    if(!small && (btf__add_field(types,"value",callback ? code : word,64,0)<0 ||
        btf__add_field(types,"run",code,128,0)<0 ||
        btf__add_field(types,"tail",word,192,0)<0))return -1;
    return id;
  };
  int first=parent("parent",false),second=parent("parent",false);
  int overlay=parent("overlay",true),small=parent("small",false,true);
  int voidPointer=btf__add_ptr(types,0),userVoid=btf__add_type_tag(types,"user",0);
  int userPointer=btf__add_ptr(types,userVoid),rcuVoid=btf__add_type_tag(types,"rcu",0);
  int rcuPointer=btf__add_ptr(types,rcuVoid),nestedTag=btf__add_type_tag(types,"user",rcuVoid);
  int nestedPointer=btf__add_ptr(types,nestedTag),userCode=btf__add_type_tag(types,"user",prototype);
  int taggedCode=btf__add_ptr(types,userCode),voidHolder=btf__add_struct(types,"tagged_void_cell",8);
  if(voidPointer<0 || userVoid<0 || userPointer<0 || rcuVoid<0 || rcuPointer<0 || nestedTag<0 ||
     nestedPointer<0 || userCode<0 || taggedCode<0 || voidHolder<0 ||
     btf__add_field(types,"value",userPointer,0,0)<0)return 2;
  if(word<0 || prototype<0 || code<0 || nativeChild<0 || duplicateChild<0 || unrelated<0 || tag<0 ||
     first<0 || second<0 || overlay<0 || small<0)return 2;
  // Finish the builder before parsing/indexing: source indexes do not follow
  // subsequent additions to BTF's type/string arrays.
  __u32 size=0;auto *raw=btf__raw_data(types,&size);if(!raw)return 2;
  std::ofstream file(argv[1],std::ios::binary);file.write(static_cast<const char *>(raw),size);
  file.close();btf__free(types);if(!file)return 2;

  LLVMContext context;Module module("parent-effect-controls",context);
  module.setTargetTriple("x86_64-linux-gnu");module.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
  IRBuilder<> build(context);
  auto *allocator=Function::Create(FunctionType::get(build.getPtrTy(),false),
      GlobalValue::ExternalLinkage,"erased_allocator",module);
  auto *owner=Function::Create(FunctionType::get(build.getVoidTy(),false),
      GlobalValue::ExternalLinkage,"effect_controls",module);
  auto *entry=BasicBlock::Create(context,"entry",owner);
  build.SetInsertPoint(entry);auto *root=build.CreateCall(allocator);
  auto *address=cast<GetElementPtrInst>(build.CreateGEP(build.getInt8Ty(),root,build.getInt64(8)));
  auto *write=build.CreateStore(build.getInt64(0),address);
  auto *late=build.CreateCall(allocator);build.CreateRetVoid();
  Analysis source(module,argv[1],false);
  if(source.objectType(root))return 1;
  auto reset=[&] {
    source.sourceViews[root]={{root,0,unsigned(nativeChild),{root}}};
    source.effectSourceViews[root]={{root,0,unsigned(first),{root}},
                                  {root,0,unsigned(second),{root}}};
  };
  unsigned checks=0;
  auto check=[&](StringRef label,int64_t offset,uint64_t bytes,bool expected) {
    address->setOperand(1,build.getInt64(offset));IndirectAnalysis effects(source);
    bool data=effects.nonCodeSpan(address,bytes,0,write);
    if(data!=expected){errs()<<label<<": data="<<data<<" expected="<<expected<<"\n";return false;}
    ++checks;return true;
  };
  reset();if(!check("complete parents",8,8,!before) ||
      !check("complete tail",24,8,!before) || !check("child",0,8,true))return 1;
  reset();source.sourceViews[root].push_back({root,0,unsigned(unrelated),{root}});
  if(!check("unrelated ordinary view",8,8,false))return 1;
  reset();source.effectSourceViews[root].push_back({root,0,unsigned(overlay),{root}});
  if(!check("callback parent alternative",8,8,false))return 1;
  reset();source.effectSourceViews[root].push_back({root,0,unsigned(small),{root}});
  if(!check("smaller parent",8,8,false))return 1;
  reset();for(auto &view:source.effectSourceViews[root])view.definitions={late};
  if(!check("non-dominating parents",8,8,false))return 1;
  reset();source.effectSourceViews[root].clear();
  if(!check("missing parents",8,8,false))return 1;
  reset();if(!check("negative span",-8,8,false) ||
      !check("overrun",28,8,false) || !check("callback",16,8,false) ||
      !check("partial callback",16,4,false) || !check("cross callback",12,8,false))return 1;
  reset();address->setOperand(1,build.getInt64(16));IndirectAnalysis effects(source);
  std::set<IndirectAnalysis::Field> affected;
  bool attributed=effects.writeSpanFields(address,8,0,write,affected);
  if(attributed==before || (!before && affected!=std::set<IndirectAnalysis::Field>{
        {unsigned(first),2},{unsigned(second),2}}))return 1;
  ++checks;
  reset();address->setOperand(1,build.getInt64(8));effects.erasedCodeObjects.insert(root);
  if(effects.nonCodeSpan(address,8,0,write))return 1;
  ++checks;
  IndirectAnalysis erasedField(source);
  erasedField.erasedCodeFields.insert({unsigned(second),1});
  if(erasedField.nonCodeSpan(address,8,0,write))return 1;
  ++checks;
  // Duplicate full graphs are effect alternatives, never replacements for
  // their producer/field identities. A child's duplicate can anchor its
  // parent, and every alias's dynamically discovered code storage survives.
  source.objectAssumptions[root]=duplicateChild;
  source.sourceViews[root].clear();
  source.effectSourceViews[root]={{root,0,unsigned(first),{root}}};
  if(source.embeddedRecord(first,duplicateChild,0) ||
     !source.embeddedRecord(first,duplicateChild,0,{},true) ||
     source.embeddedRecord(first,unrelated,0,{},true) ||
     source.embeddedRecord(first,duplicateChild,8,{},true) ||
     source.embeddedRecord(first,taggedChild,0,{},true) ||
     source.embeddedRecord(first,differentChild,0,{},true))return 1;
  checks+=6;
  if(!check("exact graph alias parent",8,8,true))return 1;
  IndirectAnalysis aliases(source);std::set<IndirectAnalysis::Field> aliasFields;
  address->setOperand(1,build.getInt64(16));
  if(!aliases.writeSpanFields(address,8,0,write,aliasFields) ||
     aliasFields!=std::set<IndirectAnalysis::Field>{{unsigned(first),2},{unsigned(second),2}})return 1;
  ++checks;
  aliases.erasedCodeFields.insert({unsigned(second),1});
  if(aliases.dataSpan(first,8,8) || !aliases.containsCodeStorage(first))return 1;
  aliasFields.clear();
  if(!aliases.codeSpanFields(first,8,8,aliasFields) ||
     aliasFields!=std::set<IndirectAnalysis::Field>{{unsigned(second),1}})return 1;
  checks+=3;
  aliases.erasedCodeFields.insert({unsigned(duplicateChild),0});
  if(aliases.dataSpan(first,0,8))return 1;
  aliasFields.clear();
  if(!aliases.codeSpanFields(first,0,8,aliasFields) ||
     !aliasFields.count({unsigned(duplicateChild),0}))return 1;
  checks+=2;
  aliases.erasedCodeRecords.insert(second);
  if(aliases.dataSpan(first,24,8) || !aliases.containsCodeStorage(first) ||
     aliases.codeSpanFields(first,24,8,aliasFields))return 1;
  checks+=3;
  source.bindingRecords.insert(duplicateChild);
  address->setOperand(1,build.getInt64(0));
  if(aliases.nonBindingSpan(address,8,write))return 1;
  ++checks;
  // Exercise installation from the retained source declaration rather than
  // only hand-installing the parent used by the effect controls above.
  DIBuilder debug(module);auto *fileInfo=debug.createFile("effects.c",".");
  debug.createCompileUnit(dwarf::DW_LANG_C,fileInfo,"controls",true,"",0);
  auto *signature=debug.createSubroutineType(debug.getOrCreateTypeArray({}));
  auto *scope=debug.createFunction(fileInfo,"effect_controls","effect_controls",fileInfo,1,signature,
      1,DINode::FlagZero,DISubprogram::SPFlagDefinition);
  owner->setSubprogram(scope);
  auto *debugWord=debug.createBasicType("unsigned long",64,dwarf::DW_ATE_unsigned);
  auto *debugChild=debug.createStructType(fileInfo,"child",fileInfo,1,64,64,DINode::FlagZero,nullptr,
      debug.getOrCreateArray({debug.createMemberType(fileInfo,"value",fileInfo,1,64,64,0,DINode::FlagZero,debugWord)}));
  auto *debugParent=debug.createStructType(fileInfo,"alias_container",fileInfo,1,128,64,DINode::FlagZero,nullptr,
      debug.getOrCreateArray({debug.createMemberType(fileInfo,"prefix",fileInfo,1,64,64,0,DINode::FlagZero,debugWord),
      debug.createMemberType(fileInfo,"child",fileInfo,1,64,64,64,DINode::FlagZero,debugChild)}));
  auto *variable=debug.createAutoVariable(scope,"container",fileInfo,1,debug.createPointerType(debugParent,64));
  build.SetInsertPoint(write);auto *parentAddress=build.CreateGEP(build.getInt8Ty(),root,build.getInt64(-8));
  debug.insertDbgValueIntrinsic(parentAddress,variable,DIExpression::get(context,{}),
      DILocation::get(context,1,0,scope),write);debug.finalize();
  ImageTypes descriptions(argv[1],module.getDataLayout());source.indexSourceViews(descriptions);
  if(!source.sourceViews[root].empty() || source.effectSourceViews[root].size()!=1 ||
     source.effectSourceViews[root].front().record!=unsigned(container) ||
     source.effectSourceViews[root].front().offset!=-8 || source.objectType(root)!=unsigned(duplicateChild))return 1;
  IndirectAnalysis installed(source);
  if(!installed.nonCodeSpan(parentAddress,8,0,write) || installed.nonCodeSpan(parentAddress,24,0,write))return 1;
  checks+=3;
  source.objectAssumptions.erase(root);source.bindingRecords.erase(duplicateChild);
  // Native optimization may eliminate the original FUNC/prototype while
  // retaining a whole source formal at a reduced physical argument index.
  // Its complete record can describe effects without recovering that ABI.
  auto *formalOwner=Function::Create(FunctionType::get(build.getVoidTy(),
      {build.getPtrTy(),build.getInt64Ty()},false),GlobalValue::ExternalLinkage,"formal_effect_controls",module);
  build.SetInsertPoint(BasicBlock::Create(context,"entry",formalOwner));
  auto *formalAddress=build.CreateGEP(build.getInt8Ty(),formalOwner->getArg(0),build.getInt64(8));
  auto *formalWrite=build.CreateStore(build.getInt64(0),formalAddress);
  auto *formalReturn=build.CreateRetVoid();
  DIBuilder formalDebug(module);
  formalDebug.createCompileUnit(dwarf::DW_LANG_C,fileInfo,"formal controls",true,"",0);
  auto *formalSignature=formalDebug.createSubroutineType(formalDebug.getOrCreateTypeArray(
      {nullptr,debugWord,formalDebug.createPointerType(debugParent,64),debugWord}));
  auto *formalScope=formalDebug.createFunction(fileInfo,"formal_effect_controls","formal_effect_controls",fileInfo,1,
      formalSignature,1,DINode::FlagZero,DISubprogram::SPFlagDefinition);
  formalOwner->setSubprogram(formalScope);
  auto *formalVariable=formalDebug.createParameterVariable(formalScope,"object",2,fileInfo,1,
      formalDebug.createPointerType(debugParent,64));
  auto *formalDescription=cast<DbgValueInst>(formalDebug.insertDbgValueIntrinsic(formalOwner->getArg(0),formalVariable,
      DIExpression::get(context,{}),DILocation::get(context,1,0,formalScope),formalWrite));
  formalDebug.finalize();
  auto formalCheck=[&](StringRef label,bool expected,bool marked=false,bool nativeInput=false,bool unknownInput=false) {
    Analysis recovered(module,argv[1],false);IndirectAnalysis memory(recovered);
    if(recovered.prototype(formalOwner) || recovered.sourceParameter(formalOwner->getArg(0))!=-1 ||
       recovered.objectType(formalOwner->getArg(0)) || recovered.addressField(formalAddress,0,formalWrite).first)return false;
    if(marked)memory.erasedCodeFields.insert({unsigned(duplicateChild),0});
    if(nativeInput || unknownInput) {
      auto *input=Function::Create(FunctionType::get(build.getVoidTy(),{build.getPtrTy()},false),
          GlobalValue::ExternalLinkage,"formal_input_controls",module);
      build.SetInsertPoint(BasicBlock::Create(context,"entry",input));
      auto *call=build.CreateCall(formalOwner,{input->getArg(0),build.getInt64(0)});build.CreateRetVoid();
      recovered.indexSourceInputs(call,formalOwner);
      if(nativeInput)recovered.objectAssumptions[input->getArg(0)]=overlay;
      bool data=memory.nonCodeSpan(formalAddress,8,0,formalWrite);
      if(data!=expected){errs()<<label<<": data="<<data<<" expected="<<expected<<"\n";return false;}
      input->eraseFromParent();++checks;return true;
    }
    bool data=memory.nonCodeSpan(formalAddress,8,0,formalWrite);
    if(data!=expected){errs()<<label<<": data="<<data<<" expected="<<expected<<"\n";return false;}
    ++checks;return true;
  };
  if(!formalCheck("retained reduced formal",true) ||
     !formalCheck("formal code transport",false,true) ||
     !formalCheck("known callback input",false,false,true) ||
     !formalCheck("unknown actual input",false,false,false,true))return 1;
  formalDescription->replaceVariableLocationOp(0U,PoisonValue::get(build.getPtrTy()));
  if(!formalCheck("erased formal",false))return 1;
  formalDescription->replaceVariableLocationOp(0U,formalOwner->getArg(0));
  formalDescription->setExpression(DIExpression::get(context,{dwarf::DW_OP_LLVM_fragment,0,32}));
  if(!formalCheck("partial formal",false))return 1;
  formalDescription->setExpression(DIExpression::get(context,{}));
  formalDescription->moveBefore(formalReturn);
  if(!formalCheck("late formal",false))return 1;
  formalDescription->moveBefore(formalWrite);
  {
    Analysis recovered(module,argv[1],false);IndirectAnalysis memory(recovered);
    if(memory.nonCodeSpan(formalAddress,9,0,formalWrite))return 1;
    ++checks;
  }
  // A void pointee has no DIType, but its pointer still carries every BTF
  // tag. Match the complete description without ignoring annotations or
  // mistaking absent data for a callable prototype.
  DIBuilder pointerDebug(module);
  auto pointer=[&](DIType *pointee,std::initializer_list<const char *> tags,uint64_t bits=64) {
    SmallVector<Metadata *,2> annotations;
    for(auto *tag:tags)annotations.push_back(MDNode::get(context,
      {MDString::get(context,"btf_type_tag"),MDString::get(context,tag)}));
    return pointerDebug.createPointerType(pointee,bits,0,std::nullopt,"",
        pointerDebug.getOrCreateArray(annotations));
  };
  auto *plain=pointer(nullptr,{}),*user=pointer(nullptr,{"user"});
  auto *rcu=pointer(nullptr,{"rcu"}),*nested=pointer(nullptr,{"user","rcu"});
  auto describe=[&](StringRef label,unsigned native,DIType *description,bool expected) {
    std::set<std::pair<unsigned,DIType *>> seen;
    bool actual=source.effectStorageDescription(descriptions,native,description,seen);
    if(actual!=expected){errs()<<label<<": match="<<actual<<" expected="<<expected<<"\n";return false;}
    ++checks;return true;
  };
  if(!describe("tagged void",userPointer,user,true) ||
     !describe("plain void",voidPointer,plain,true) ||
     !describe("missing pointer tag",userPointer,plain,false) ||
     !describe("unexpected pointer tag",voidPointer,user,false) ||
     !describe("different pointer tag",userPointer,rcu,false) ||
     !describe("second tagged void",rcuPointer,rcu,true) ||
     !describe("ordered tag chain",nestedPointer,nested,true) ||
     !describe("reversed tag chain",nestedPointer,pointer(nullptr,{"rcu","user"}),false) ||
     !describe("incomplete tag chain",nestedPointer,user,false) ||
     !describe("short pointer",userPointer,pointer(nullptr,{"user"},32),false) ||
     !describe("nonvoid pointee",userPointer,pointer(debugWord,{"user"}),false) ||
     !describe("callable is not void",taggedCode,user,false))return 1;
  auto *cellDescription=pointerDebug.createStructType(fileInfo,"tagged_void_cell",fileInfo,1,64,64,
      DINode::FlagZero,nullptr,pointerDebug.getOrCreateArray({pointerDebug.createMemberType(fileInfo,
        "value",fileInfo,1,64,64,0,DINode::FlagZero,user)}));
  build.SetInsertPoint(write);auto *cell=build.CreateAlloca(StructType::get(build.getPtrTy()));
  auto *cellVariable=pointerDebug.createAutoVariable(scope,"cell",fileInfo,1,cellDescription);
  pointerDebug.insertDeclare(cell,cellVariable,DIExpression::get(context,{}),
      DILocation::get(context,1,0,scope),write);pointerDebug.finalize();
  source.indexLocalStorage(descriptions);IndirectAnalysis pointerEffects(source);
  if(source.localEffectStorage[cell]!=SmallVector<unsigned,2>{unsigned(voidHolder)} ||
     !pointerEffects.nonCodeSpan(cell,8) || pointerEffects.nonCodeSpan(cell,9))return 1;
  checks+=3;
  pointerEffects.erasedCodeFields.insert({unsigned(voidHolder),0});
  if(pointerEffects.nonCodeSpan(cell,1))return 1;
  ++checks;
  if(verifyModule(module,&errs()))return 1;
  outs()<<checks<<" parent-span controls: pass ("<<(before ? "before" : "after")<<")\n";
}
