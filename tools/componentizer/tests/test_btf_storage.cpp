// SPDX-License-Identifier: GPL-2.0-only
// Test-only LLVM fixtures and checks of the actual type pass output.
#include "../btf_type_pass.cpp"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
static bool write(Module &module,char *path){if(verifyModule(module,&errs()))return false;std::error_code e;raw_fd_ostream out(path,e);if(e)return false;WriteBitcodeToFile(module,out);return true;}
int main(int argc,char **argv){
  if(argc==4 && StringRef(argv[1])=="--duplicate"){
    ebpfos::BTF image(argv[2]);auto ids=image.find(BTF_KIND_VAR,"source_records");
    if(ids.size()!=1 || btf__add_var(image.data,"source_records",BTF_VAR_GLOBAL_ALLOCATED,image.type(ids[0])->type)<0)return 1;
    __u32 bytes;auto*raw=btf__raw_data(image.data,&bytes);std::error_code e;raw_fd_ostream out(argv[3],e);if(e||!raw)return 1;out.write(static_cast<const char*>(raw),bytes);return 0;
  }
  LLVMContext c;SMDiagnostic e;auto m=parseIRFile(argv[2],e,c);if(!m)return 2;
  if(argc==4 && StringRef(argv[1])=="--padded-unions") {
    ImageTypes types(argv[3],m->getDataLayout());
    for (auto entry:{std::pair<StringRef,bool>{"scalar_union",true},
                    {"record_union",true},{"pointer_union",true},
                    {"hidden_pointer_union",true},{"gap_record",true},{"tail_record",true}}) {
      auto *global=m->getGlobalVariable(entry.first);
      auto ids=types.image.find(BTF_KIND_VAR,entry.first);
      if(!global || ids.size()!=1)return 1;
      unsigned id=types.image.type(ids[0])->type;
      if(matchesStorage(types,global->getValueType(),id)!=entry.second) {
        errs()<<entry.first<<": unexpected physical union match\n";return 1;
      }
    }
    auto ids=types.image.find(BTF_KIND_VAR,"scalar_union");
    unsigned id=types.image.type(ids[0])->type;
    auto *byte=Type::getInt8Ty(c),*word=Type::getInt64Ty(c);
    auto hidden=types.image.find(BTF_KIND_VAR,"hidden_pointer_union");
    if(hidden.size()!=1 || matchesStorage(types,
        StructType::get(c,{word,ArrayType::get(byte,24)}),
        types.image.type(hidden[0])->type))return 1;
    for(auto *invalid:{StructType::get(c,{Type::getInt32Ty(c),ArrayType::get(byte,28)}),
                      StructType::get(c,{word,ArrayType::get(word,3)}),
                      StructType::get(c,{word,ArrayType::get(byte,16)}),
                      StructType::get(c,{word,byte,ArrayType::get(byte,23)}),
                      StructType::get(c,{PointerType::get(c,0),ArrayType::get(byte,24)})})
      if(matchesStorage(types,invalid,id))return 1;
    for(StringRef name:{"gap_record","tail_record"}) {
      auto fields=types.image.find(BTF_KIND_VAR,name);if(fields.size()!=1)return 1;
      unsigned type=types.image.type(fields[0])->type;
      auto *ptr=PointerType::get(c,0);
      auto *bad=name=="gap_record"?StructType::get(c,{ptr,word}):StructType::get(c,{word,ptr});
      auto *small=Type::getInt32Ty(c);
      auto *badValue=name=="gap_record"?StructType::get(c,{word,small}):StructType::get(c,{small,word});
      if(!matchesStorage(types,StructType::get(c,{word,word}),type) ||
         matchesStorage(types,bad,type) || matchesStorage(types,badValue,type))return 1;
    }
    outs()<<"padded aggregate storage and pointer refusals passed\n";
    return 0;
  }
  if(argc==5 && StringRef(argv[1])=="--debug-roots") {
    // Linking can rename storage independently of its source declaration.
    // Omit this VAR match while retaining the real debug record and layout.
    auto *global=m->getGlobalVariable("source_single");if(!global)return 1;
    global->setName("linked_single");
    ImageTypes types(argv[3],m->getDataLayout());
    DenseMap<GlobalVariable *,Address> strict,debug;
    unsigned before=sourceStorageRoots(*m,types,strict);
    unsigned after=sourceStorageRoots(*m,types,debug,true);
    outs()<<json::Value(json::Object{{"strict",before},{"debug",after},
      {"linked_record",debug.count(global)!=0}})<<'\n';
    return 0;
  }
  if(argc==5 && StringRef(argv[1])=="--prepare"){
    StringRef mode=argv[4];
    for(GlobalVariable&g:m->globals())if(g.getName().starts_with("source_")){
      if(mode=="extern"){g.setInitializer(nullptr);g.setSection(".ksyms");}
      if(mode=="missing")g.eraseMetadata(LLVMContext::MD_dbg);
      if(mode=="expression"){
        SmallVector<DIGlobalVariableExpression*,2>d;g.getDebugInfo(d);g.eraseMetadata(LLVMContext::MD_dbg);
        for(auto*x:d)g.addDebugInfo(DIGlobalVariableExpression::get(c,x->getVariable(),DIExpression::get(c,{dwarf::DW_OP_plus_uconst,8})));
      }
    }
    auto*g=m->getGlobalVariable("source_records");auto*array=dyn_cast<ArrayType>(g->getValueType());if(!array)return 1;
    auto*record=dyn_cast<StructType>(array->getElementType());if(!record || record->getNumElements()!=3)return 1;
    if(mode=="integer-expression"){
      auto*f=m->getFunction("load_record");if(!f)return 1;
      auto*address=ConstantExpr::getPtrToInt(g,Type::getInt64Ty(c));
      auto offset=m->getDataLayout().getTypeAllocSize(record).getFixedValue()+m->getDataLayout().getStructLayout(record)->getElementOffset(1);
      address=ConstantExpr::getAdd(address,ConstantInt::get(Type::getInt64Ty(c),offset));
      address=ConstantExpr::getIntToPtr(address,PointerType::get(c,0));
      for(Instruction&i:instructions(f))if(auto*l=dyn_cast<LoadInst>(&i))l->setOperand(0,address);
    }
    if(mode=="wrong-ir")record->setBody({PointerType::get(c,0),Type::getInt32Ty(c),record->getElementType(2)});
    if(mode=="wrong-bound"){
      auto*n=new GlobalVariable(*m,ArrayType::get(array->getElementType(),1),g->isConstant(),g->getLinkage(),ConstantAggregateZero::get(ArrayType::get(array->getElementType(),1)),"short_array");
      n->setSection(g->getSection());n->setAlignment(g->getAlign());SmallVector<DIGlobalVariableExpression*,2>d;g->getDebugInfo(d);for(auto*x:d)n->addDebugInfo(x);
      n->takeName(g);g->replaceAllUsesWith(n);g->eraseFromParent();
    }
    return write(*m,argv[3])?0:1;
  }
  if(argc==5 && StringRef(argv[1])=="--check"){
    ebpfos::BTF image(argv[3]);if(!image.data)return 2;bool records=StringRef(argv[4])=="records",single=records || StringRef(argv[4])=="single";
    unsigned pointer=0;for(auto id:image.find(BTF_KIND_STRUCT,"bank"))for(unsigned i=0;i<btf_vlen(image.type(id));i++){
      auto field=btf_members(image.type(id))[i];if(StringRef(btf__name_by_offset(image.data,field.name_off))=="p")pointer=field.type;
    }
    if(!pointer)return 1;unsigned pointee=image.type(image.strip(pointer))->type;
    for(Function&f:*m)if(!f.isDeclaration())for(Instruction&i:instructions(f)){
      bool expected=f.getName()=="load_component"?(StringRef(argv[4])!="all-invalid"):f.getName()=="load_record"?records:f.getName()=="load_single"?single:(f.getName()=="load_bits" || f.getName()=="load_truncated")?records:false;
      if(auto*load=dyn_cast<LoadInst>(&i)){
        if(bool(load->getMetadata("ebpfos.btf.access"))!=expected){errs()<<f.getName()<<": wrong access description\n";return 1;}
        auto*node=load->getMetadata("ebpfos.btf.pointee");if(bool(node)!=expected)return 1;
        if(node && uint64_t(mdconst::extract<ConstantInt>(node->getOperand(0))->getZExtValue())!=pointee)return 1;
      }
      if(f.getName()=="load_bits" && isa<PtrToIntInst>(i) && bool(i.getMetadata("ebpfos.btf.pointee"))!=records)return 1;
      if(f.getName()=="load_truncated" && (isa<PtrToIntInst>(i) || isa<TruncInst>(i)) &&
         !i.getType()->isIntegerTy(64) && i.getMetadata("ebpfos.btf.pointee"))return 1;
      if(isa<TruncInst>(i) && i.getMetadata("ebpfos.btf.pointee"))return 1;
    }
    return 0;
  }
  return 2;
}
