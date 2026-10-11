// SPDX-License-Identifier: GPL-2.0-only
// Diagnostic wrappers around original canonical IR; no product contracts.
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/ADT/DenseSet.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IR/ValueHandle.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Linker/Linker.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Transforms/Utils/Local.h"
#include "../../tools/componentizer/btf_image_types.h"
#include "../../tools/componentizer/debug_linkage.h"
#include "../../tools/componentizer/plan/koperation_emitter.h"
#include <fstream>
#include "../typed-pointer-stores/typed_subobject_views.h"
#include "../typed-pointer-stores/constant_field_indices.h"
using namespace llvm;

static void tag(Function &f, StringRef contract) {
  auto &c=f.getContext(); auto *sp=f.getSubprogram(); if(!sp)return;
  SmallVector<Metadata *,8> nodes;
  DenseMap<DILocalVariable *,DILocalVariable *> replacements;
  for(auto *n:sp->getRetainedNodes()) {
    auto *v=dyn_cast<DILocalVariable>(n);
    if(!v || !v->getArg() || !f.getArg(v->getArg()-1)->getType()->isPointerTy()) {
      nodes.push_back(n);continue;
    }
    auto *annotations=MDTuple::get(c,{MDTuple::get(c,{
        MDString::get(c,"btf_decl_tag"),MDString::get(c,contract)})});
    auto *newv=DILocalVariable::get(c,sp,v->getName(),v->getFile(),v->getLine(),
        v->getType(),v->getArg(),v->getFlags(),v->getAlignInBits(),annotations);
    nodes.push_back(newv);replacements[v]=newv;
  }
  sp->replaceRetainedNodes(MDTuple::get(c,nodes));
  for(auto &i:instructions(f))if(auto *d=dyn_cast<DbgVariableIntrinsic>(&i))
    if(auto *v=replacements.lookup(d->getVariable()))d->setVariable(v);
}
int main(int argc,char **argv) {
  if(argc!=5 && argc!=6)return 2;
  LLVMContext c; SMDiagnostic e;auto m=parseIRFile(argv[1],e,c);
  if(!m){e.print(argv[0],errs());return 2;}
  StringRef name=argv[2],mode=argv[3];auto *f=m->getFunction(name);
  if(!f || f->isDeclaration())return 2;
  CallInst *sourceGs=nullptr;
  if(mode=="current-source-inline") {
    if(argc!=6)return 2;
    auto producer=parseIRFile(argv[5],e,c);
    if(!producer || Linker::linkModules(*m,std::move(producer)))return 2;
    auto *slot=m->getGlobalVariable("current_task",true);
    if(!slot)return 2;
    for(auto &function:*m)for(auto &instruction:instructions(function))
      if(auto *call=dyn_cast<CallInst>(&instruction);call && call->isInlineAsm() &&
          call->arg_size()==1 && call->getType()->isIntegerTy(64) &&
          call->getArgOperand(0)==slot) {
        if(sourceGs)return 2;sourceGs=call;
      }
    if(!sourceGs)return 2;
    // Only a read instruction is copied into the existing diagnostic entry;
    // the actual product MC decoder and matching-image binder decide its form.
    for(auto &global:m->globals())if(!global.isDeclaration())global.setLinkage(GlobalValue::InternalLinkage);
  }
  if(mode=="array-fields") {
    unsigned lowered=constantFieldIndices(*f);outs()<<"CONSTANT_FIELD_BLOCKS "<<lowered<<'\n';
    if(verifyModule(*m,&errs()))return 2;
    std::error_code ec;raw_fd_ostream out(argv[4],ec,sys::fs::OF_None);
    if(ec)return 2;WriteBitcodeToFile(*m,out);return 0;
  }
  if(mode=="fields" || mode=="fields-named") {
    std::ofstream out(argv[4]);unsigned known=0,unknown=0;
    ebpfos::ImageTypes image(std::getenv("EBPFOS_TYPE_BTF"),m->getDataLayout());
    for(auto &i:instructions(f))if(auto *s=dyn_cast<StoreInst>(&i)) {
      auto *access=s->getMetadata("ebpfos.btf.access");
      if(!access) {
        // A source GEP into a fully matched defined global type describes the
        // written field even before its CPU address producer is supported.
        // This emits authority only; it grants no pointer type or bounds.
        auto *gep=dyn_cast<GEPOperator>(s->getPointerOperand());
        unsigned root=0;APInt offset(m->getDataLayout().getIndexSizeInBits(0),0);
        auto width=m->getDataLayout().getTypeStoreSize(s->getValueOperand()->getType()).getFixedValue();
        if(gep && gep->accumulateConstantOffset(m->getDataLayout(),offset) && offset.isNonNegative())
          for(auto &g:m->globals())if(g.getValueType()==gep->getSourceElementType()) {
            SmallVector<MDNode *,1> descriptions;g.getMetadata(LLVMContext::MD_dbg,descriptions);
            for(auto *n:descriptions) {
              auto *v=cast<DIGlobalVariableExpression>(n)->getVariable();
              unsigned candidate=image.fromDebug(v->getType());
              if(!candidate) {
                // The strict whole-graph matcher can be ambiguous because
                // of callback prototypes unrelated to this store. For this
                // diagnostic authority row, require the original symbol's
                // BTF record and the exact named source member, offset and
                // stored type to agree; this supplies no pointer capability.
                DIType *debug=v->getType();
                while(auto *d=dyn_cast<DIDerivedType>(debug))debug=d->getBaseType();
                auto *record=dyn_cast<DICompositeType>(debug);
                int variable=btf__find_by_name_kind(image.image.data,g.getName().str().c_str(),BTF_KIND_VAR);
                if(record && variable>0) {
                  unsigned id=image.image.strip(image.image.type(variable)->type);
                  auto *actual=image.image.type(id);
                  if(btf_is_struct(actual) && image.image.name(id)==record->getName() &&
                     actual->size*8==record->getSizeInBits())
                    for(auto *member:record->getElements())if(auto *d=dyn_cast<DIDerivedType>(member))
                      if(d->getTag()==dwarf::DW_TAG_member && !d->isBitField() &&
                         d->getOffsetInBits()==offset.getZExtValue()*8) {
                        auto source=image.fromDebug(d->getBaseType());
                        for(unsigned index=0;index<btf_vlen(actual);++index) {
                          auto member=btf_members(actual)[index];
                          if(d->getName()!=btf__name_by_offset(image.image.data,member.name_off) ||
                             btf_member_bitfield_size(actual,index) ||
                             btf_member_bit_offset(actual,index)!=d->getOffsetInBits())continue;
                          auto *pointer=dyn_cast<DIDerivedType>(d->getBaseType());
                          bool pointerSlot=pointer && pointer->getTag()==dwarf::DW_TAG_pointer_type &&
                              pointer->getSizeInBits()==width*8 &&
                              btf_is_ptr(image.image.type(member.type)) && width==8;
                          // A field-authority row names the slot, not its
                          // pointee graph. This cannot type a stored value.
                          if(pointerSlot || (source && image.equivalent(source,member.type)))candidate=id;
                        }
                      }
                }
              }
              if(candidate && btf__resolve_size(image.image.data,candidate)==
                  static_cast<int64_t>(m->getDataLayout().getTypeAllocSize(g.getValueType()).getFixedValue()) &&
                  image.field(candidate,offset.getSExtValue(),width)) {
                if(root && root!=candidate)return 2;root=candidate;
              }
            }
          }
        if(root){
          if(mode=="fields-named")out<<f->getName().str()<<'\t';
          out<<root<<'\t'<<offset.getSExtValue()<<'\t'<<width<<'\n';++known;continue;
        }
        ++unknown;continue;
      }
      auto number=[&](unsigned n){return cast<ConstantInt>(cast<ConstantAsMetadata>(access->getOperand(n))->getValue())->getSExtValue();};
      if(mode=="fields-named")out<<f->getName().str()<<'\t';
      out << number(0) << '\t' << number(1) << '\t'
          << m->getDataLayout().getTypeStoreSize(s->getValueOperand()->getType()).getFixedValue() << '\n';++known;
    }
    outs()<<"SOURCE_WRITE_SET known="<<known<<" unknown="<<unknown<<'\n';return !out?2:0;
  }
  SourceSubobjectViews subobjects{f,f->arg_size(),{}};
  if(mode=="trusted-views") {subobjects=sourceSubobjectViews(*f);f=subobjects.function;}
  for(auto &fn:*m)if(!fn.isDeclaration()) {
    if(&fn!=f)fn.setLinkage(GlobalValue::InternalLinkage);
    fn.setVisibility(GlobalValue::DefaultVisibility);
    fn.setSection("");fn.removeFnAttr("target-cpu");fn.removeFnAttr("target-features");
    fn.removeFnAttr("tune-cpu");fn.removeFnAttr("fentry-call");
  }
  if(auto *cus=m->getNamedMetadata("llvm.dbg.cu"))for(auto *n:cus->operands()) {
    auto *cu=cast<DICompileUnit>(n);cu->replaceEnumTypes(nullptr);
    cu->replaceRetainedTypes(nullptr);cu->replaceGlobalVariables(nullptr);
    cu->replaceImportedEntities(nullptr);cu->replaceMacros(nullptr);
  }
  auto *ptr=PointerType::getUnqual(c);auto *u64=Type::getInt64Ty(c);
  auto *u32=Type::getInt32Ty(c);IRBuilder<> b(c);
  if(mode=="native" || mode=="native-task" || mode=="native-export") {
    // Kernel IR overrides the stack alignment to eight bytes. The separate
    // user-space oracle calls libc, whose SysV ABI requires sixteen.
    auto *flags=m->getNamedMetadata("llvm.module.flags");
    SmallVector<MDNode *,8> kept;
    for(auto *n:flags->operands())
      if(cast<MDString>(n->getOperand(1))->getString()!="override-stack-alignment")kept.push_back(n);
    flags->clearOperands();for(auto *n:kept)flags->addOperand(n);
    if(mode=="native-export") {
      f->setName("native_lru");
      f->setLinkage(GlobalValue::ExternalLinkage);
      f->setCallingConv(CallingConv::C);
    } else if(mode=="native-task") {
      auto *task=StructType::getTypeByName(c,"struct.task_struct");
      auto types=f->getSubprogram()->getType()->getTypeArray();
      DIType *type=cast<DIType>(types[1]);
      while(auto *d=dyn_cast<DIDerivedType>(type))type=d->getBaseType();
      unsigned offset=0;bool found=false;
      for(auto *n:cast<DICompositeType>(type)->getElements())
        if(auto *d=dyn_cast<DIDerivedType>(n))if(d->getName()=="prio") {
          offset=d->getOffsetInBits()/8;found=d->getSizeInBits()==32;
        }
      if(!task || !found)return 2;
      auto *main=Function::Create(FunctionType::get(u32,false),GlobalValue::ExternalLinkage,"main",*m);
      b.SetInsertPoint(BasicBlock::Create(c,"entry",main));
      auto *object=b.CreateAlloca(task);
      auto get=m->getOrInsertFunction("getpriority",FunctionType::get(u32,{u32,u32},false));
      auto set=m->getOrInsertFunction("setpriority",FunctionType::get(u32,{u32,u32,u32},false));
      auto print=m->getOrInsertFunction("printf",FunctionType::get(u32,{ptr},true));
      auto *format=b.CreateGlobalStringPtr("NATIVE nice=%d result=%u rc=%d\n");
      for(unsigned nice:{0u,1u,5u,10u,19u}) {
        auto *rc=b.CreateCall(set,{b.getInt32(0),b.getInt32(0),b.getInt32(nice)});
        auto *observed=b.CreateCall(get,{b.getInt32(0),b.getInt32(0)});
        // SCHED_OTHER: Linux static priority is MAX_RT_PRIO+20+nice.
        // Populate only the source field read by unchanged task_prio IR.
        b.CreateStore(b.CreateAdd(observed,b.getInt32(120)),
            b.CreateGEP(b.getInt8Ty(),object,b.getInt64(offset)));
        auto *value=b.CreateCall(f,{object});value->setCallingConv(f->getCallingConv());
        b.CreateCall(print,{format,observed,value,rc});
      }
      b.CreateRet(b.getInt32(0));
    } else {
    // Four possible object topologies, each repeated sixteen times.
    auto *dev=StructType::getTypeByName(c,"struct.device");
    auto *priv=StructType::getTypeByName(c,"struct.device_private");
    if(!dev || !priv)return 2;
    auto *main=Function::Create(FunctionType::get(u32,false),GlobalValue::ExternalLinkage,"main",*m);
    b.SetInsertPoint(BasicBlock::Create(c,"entry",main));
    auto *d=b.CreateAlloca(dev),*p=b.CreateAlloca(priv);
    auto printfn=m->getOrInsertFunction("printf",FunctionType::get(u32,{ptr},true));
    auto *format=b.CreateGlobalStringPtr("NATIVE input=%u result=%u\n");
    for(unsigned i=0;i<64;i++) {
      b.CreateStore(i&1?static_cast<Value *>(p):ConstantPointerNull::get(ptr),b.CreateStructGEP(dev,d,2));
      auto *member=b.CreateStructGEP(priv,p,2);
      auto *node=cast<StructType>(priv->getElementType(2));
      b.CreateStore(i&2?static_cast<Value *>(p):ConstantPointerNull::get(ptr),b.CreateStructGEP(node,member,0));
      auto *call=b.CreateCall(f,{d});call->setCallingConv(f->getCallingConv());
      b.CreateCall(printfn,{format,b.getInt32(i),b.CreateZExtOrTrunc(call,u32)});
    }
    b.CreateRet(b.getInt32(0));
    }
  } else {
    auto *entry=Function::Create(FunctionType::get(u64,{ptr},false),GlobalValue::ExternalLinkage,"control",*m);
    entry->setSection("memory_control");
    DIBuilder di(*m);auto *file=di.createFile("typed-memory-control",".");
    auto *cu=di.createCompileUnit(dwarf::DW_LANG_C,file,"LLVM canonical IR control",true,"",0);
    auto *intdi=di.createBasicType("unsigned long",64,dwarf::DW_ATE_unsigned);
    auto *contextType=di.createPointerType(nullptr,64);
    auto *sp=di.createFunction(file,"control","control",file,1,
        di.createSubroutineType(di.getOrCreateTypeArray({intdi,contextType})),1,
        DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
    entry->setSubprogram(sp);b.SetInsertPoint(BasicBlock::Create(c,"entry",entry));
    b.SetCurrentDebugLocation(DILocation::get(c,1,1,sp));
    auto *context=di.createParameterVariable(sp,"ctx",1,file,1,contextType,true);
    di.insertDbgValueIntrinsic(entry->getArg(0),context,di.createExpression(),
        DILocation::get(c,1,1,sp),b.GetInsertBlock());
    SmallVector<Value *,4> args;
    for(auto &a:f->args()) {
      if(a.getArgNo()>=subobjects.originalArguments) {
        args.push_back(args[subobjects.origins[a.getArgNo()-subobjects.originalArguments]]);continue;
      }
      if(a.getType()->isPointerTy()) {
        if(mode=="percpu") {args.push_back(ConstantPointerNull::get(ptr));continue;}
        unsigned offset=name=="device_is_bound"?0:name=="__bpf_lru_node_move_to_free"?32+8*a.getArgNo():8;
        if(mode=="core-load") {
          // Context producers describe original canonical types; no pointer
          // checks are inserted in the actual core body.
          if(name=="rb_insert_color" || name=="rb_erase")offset=64+8*a.getArgNo();
          else if(name=="del_named_trigger")offset=80;
          else if(name=="save_named_trigger")offset=a.getArgNo()?80:8;
          else if(name=="__add_hash_entry" || name=="free_hash_entry")offset=88+8*a.getArgNo();
          else return 2;
        }
        args.push_back(b.CreateLoad(ptr,b.CreateGEP(b.getInt8Ty(),entry->getArg(0),b.getInt64(offset))));
      }else args.push_back(ConstantInt::get(a.getType(),name=="__bpf_lru_node_move_to_free"?2:0));
    }
    if(mode=="current" || mode=="current-kop" || mode=="current-kop-inline") {
      auto *helper=ConstantExpr::getIntToPtr(b.getInt64(158),ptr);
      if(mode=="current") args[0]=b.CreateCall(FunctionType::get(ptr,false),helper);
      else {
        const char *path=std::getenv("EBPFOS_TYPE_BTF");
        if(!path)return 2;
        ebpfos::BTF image(path);
        auto ids=image.find(BTF_KIND_FUNC,"bpf_ebpfos_kop_current_task");
        if(ids.size()!=1)return 2;
        auto *bits=koperation_data::emitKoperation(b,ids.front(),ids.front(),{},64,true);
        args[0]=b.CreateIntToPtr(bits,ptr);
      }
    }
    if(mode=="current-source-inline") {
      auto *read=cast<CallInst>(sourceGs->clone());
      b.Insert(read);read->setDebugLoc(b.getCurrentDebugLocation());
      args[0]=b.CreateIntToPtr(read,ptr);
    }
    if(mode=="walk-global" || mode=="walk-untrusted" || mode=="object-walk") {
      auto *task=StructType::getTypeByName(c,"struct.task_struct");
      // Retain the actual source offset for group_leader from DWARF.
      auto types=f->getSubprogram()->getType()->getTypeArray();
      DIType *t=cast<DIType>(types[1]);
      while(auto *d=dyn_cast<DIDerivedType>(t))t=d->getBaseType();
      unsigned off=0;bool found=false;
      for(auto *n:cast<DICompositeType>(t)->getElements())if(auto *d=dyn_cast<DIDerivedType>(n))
        if(d->getName()=="group_leader"){off=d->getOffsetInBits()/8;found=true;}
      if(!task || !found)return 2;
      args[0]=b.CreateLoad(ptr,b.CreateGEP(b.getInt8Ty(),args[0],b.getInt64(off)));
    }
    if(mode=="invalid-global" || mode=="object-invalid")args[0]=ConstantExpr::getIntToPtr(b.getInt64(7),ptr);
    auto *call=b.CreateCall(f,args);call->setCallingConv(f->getCallingConv());
    if(f->getReturnType()->isVoidTy())b.CreateRet(b.getInt64(0));
    else if(f->getReturnType()->isPointerTy())b.CreateRet(b.CreatePtrToInt(call,u64));
    else b.CreateRet(b.CreateZExtOrTrunc(call,u64));
    if(mode=="trusted" || mode=="trusted-views" || mode=="core-load" || mode=="current" || mode=="current-kop" || mode=="current-kop-inline" || mode=="walk-global" || mode=="invalid-global")tag(*f,"arg:trusted");
    else if(!mode.starts_with("object-"))tag(*f,"arg:untrusted");
    f->setLinkage(GlobalValue::ExternalLinkage);f->addFnAttr(Attribute::NoInline);
    ebpfos::normalizeDebugLinkage(*f);
    if(mode=="inline" || mode=="percpu" || mode=="current-kop-inline" || mode=="current-source-inline") {
      if(mode=="percpu") {
        DenseSet<GlobalVariable *> symbols;
        auto expose=[&](GlobalVariable *symbol) {
          if(!symbols.insert(symbol).second)return;
          symbol->setSection(".ksyms");symbol->setVisibility(GlobalValue::DefaultVisibility);
          SmallVector<MDNode *,1> globals;symbol->getMetadata(LLVMContext::MD_dbg,globals);
          symbol->eraseMetadata(LLVMContext::MD_dbg);
          for(auto *node:globals) {
            auto *expression=cast<DIGlobalVariableExpression>(node);auto *v=expression->getVariable();
            auto *desc=di.createGlobalVariableExpression(v->getScope(),v->getName(),v->getLinkageName(),
                v->getFile(),v->getLine(),v->getType(),false,false,expression->getExpression(),nullptr,
                nullptr,v->getAlignInBits());
            symbol->addMetadata(LLVMContext::MD_dbg,*desc);
          }
        };
        SmallVector<IntToPtrInst *,4> casts;
        for(auto &i:instructions(f))if(auto *cast=dyn_cast<IntToPtrInst>(&i))casts.push_back(cast);
        for(auto *conversion:casts) {
          auto *add=dyn_cast<BinaryOperator>(conversion->getOperand(0));
          if(!add || add->getOpcode()!=Instruction::Add)continue;
          GlobalVariable *symbol=nullptr;
          CallInst *delta=nullptr;
          for(auto &op:add->operands())if(auto *ce=dyn_cast<ConstantExpr>(op))
            if(ce->getOpcode()==Instruction::PtrToInt)symbol=dyn_cast<GlobalVariable>(ce->getOperand(0));
          for(auto &op:add->operands())if(auto *call=dyn_cast<CallInst>(op))delta=call;
          if(!symbol || !delta || !delta->isInlineAsm() ||
             cast<InlineAsm>(delta->getCalledOperand())->getAsmString()!="movq %gs:$1, $0" ||
             delta->arg_size()!=1 || delta->getArgOperand(0)->getName()!="this_cpu_off")return 2;
          expose(symbol);
          b.SetInsertPoint(conversion);auto *helper=ConstantExpr::getIntToPtr(b.getInt64(154),ptr);
          auto *selected=b.CreateCall(FunctionType::get(ptr,{ptr},false),helper,{symbol});
          conversion->replaceAllUsesWith(selected);conversion->eraseFromParent();
          // Remove a redundant, non-volatile selector only when its address
          // computation has no remaining executable users. Never drop effects.
          WeakTrackingVH saved(delta);
          if(!cast<InlineAsm>(delta->getCalledOperand())->hasSideEffects()) {
            RecursivelyDeleteTriviallyDeadInstructions(add);
            if(auto *remaining=dyn_cast_or_null<CallInst>(saved))
              if(remaining->use_empty())remaining->eraseFromParent();
          }
        }
        // Diagnostic for the direct GS field-read form of the same real
        // per-CPU object. Preserve each read's width and volatility; do not
        // invent a region for a scalar delta or any other assembly family.
        SmallVector<CallInst *,4> reads;
        for(auto &i:instructions(f))if(auto *read=dyn_cast<CallInst>(&i))
          if(read->isInlineAsm())reads.push_back(read);
        for(auto *read:reads) {
          auto *assembly=cast<InlineAsm>(read->getCalledOperand());
          if(assembly->getAsmString()!="movq %gs:$1, $0" || read->arg_size()!=1 ||
             !read->getType()->isIntegerTy(64))continue;
          auto *gep=dyn_cast<GEPOperator>(read->getArgOperand(0));
          if(!gep)continue;
          auto *symbol=dyn_cast<GlobalVariable>(gep->getPointerOperand());
          APInt offset(64,0);
          if(!symbol || (!symbols.contains(symbol) &&
              !symbol->getSection().starts_with(".data..percpu")) ||
             !gep->accumulateConstantOffset(m->getDataLayout(),offset) ||
             offset.isNegative() || offset.getZExtValue()+8>
                 m->getDataLayout().getTypeAllocSize(symbol->getValueType()).getFixedValue())continue;
          expose(symbol);b.SetInsertPoint(read);
          auto *helper=ConstantExpr::getIntToPtr(b.getInt64(154),ptr);
          auto *selected=b.CreateCall(FunctionType::get(ptr,{ptr},false),helper,{symbol});
          auto *loaded=b.CreateLoad(read->getType(),b.CreateGEP(b.getInt8Ty(),selected,
              b.getInt64(offset.getZExtValue())));
          loaded->setVolatile(assembly->hasSideEffects());
          loaded->setAlignment(commonAlignment(symbol->getAlign().value_or(
              m->getDataLayout().getABITypeAlign(symbol->getValueType())),offset.getZExtValue()));
          read->replaceAllUsesWith(loaded);read->eraseFromParent();
        }
        // O2 may delete the now-unused plain GS read, never a volatile effect.
        // Any surviving assembly remains unsupported by this diagnostic.
      }
      f->removeFnAttr(Attribute::NoInline);f->setLinkage(GlobalValue::InternalLinkage);
      InlineFunctionInfo info;if(!InlineFunction(*call,info).isSuccess())return 2;
    }
    di.finalize();(void)cu;
    auto *license=new GlobalVariable(*m,ArrayType::get(b.getInt8Ty(),4),true,
        GlobalValue::ExternalLinkage,ConstantDataArray::getString(c,"GPL",true),"_license");
    license->setSection("license");
    m->setTargetTriple("bpfel");m->setDataLayout("e-m:e-p:64:64-i64:64-n32:64-S128");
  }
  if(verifyModule(*m,&errs()))return 2;
  std::error_code ec;raw_fd_ostream out(argv[4],ec,sys::fs::OF_None);
  if(ec)return 2;WriteBitcodeToFile(*m,out);return 0;
}
