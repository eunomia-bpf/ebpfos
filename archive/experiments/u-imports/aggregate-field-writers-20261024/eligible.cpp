// Locate actual source writes whose typed GEP survives an erased binding.
#include "componentizer/idioms/field_write_source.h"
int main(int argc,char **argv) {
  if(argc!=4)return 2;
  LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
  if(!module){error.print(argv[0],errs());return 1;}
  ebpfos::ImageTypes storage(argv[2],module->getDataLayout());StorageTypes=&storage;
  auto &image=storage.image;if(!image.data)return 1;
  SourceAccesses=std::make_unique<ebpfos::SourceAccessStorage>(*module,storage,
      [&](Type *type,unsigned id){return x86_effects::matchesStorage(storage,type,id);});
  x86_effects::sourceStorageRoots(*module,storage,OriginalStorageRoots,true);
  std::error_code ec;raw_fd_ostream output(argv[3],ec);if(ec)return 1;
  output<<"function\tinstruction\tbtf_id\ttype\tfield\toffset\tbytes\topcode\n";
  unsigned count=0,functions=0;
  for(auto &function:*module) {
    if(function.isDeclaration())continue;++functions;
    auto *signature=prototype(function,image);unsigned index=0;
    for(auto &instruction:instructions(function)) {
      unsigned site=index++;Value *destination=nullptr,*value=nullptr;
      if(auto *store=dyn_cast<StoreInst>(&instruction)){destination=store->getPointerOperand();value=store->getValueOperand();}
      else if(auto *exchange=dyn_cast<AtomicCmpXchgInst>(&instruction)){destination=exchange->getPointerOperand();value=exchange->getNewValOperand();}
      else if(auto *rmw=dyn_cast<AtomicRMWInst>(&instruction)){destination=rmw->getPointerOperand();value=rmw->getValOperand();}
      if(!destination || isa<AllocaInst>(getUnderlyingObject(destination)))continue;
      auto width=module->getDataLayout().getTypeStoreSize(value->getType());
      if(width.isScalable() || !width.getFixedValue() || width.getFixedValue()>8)continue;
      unsigned bytes=width.getFixedValue();
      if(!loadingBindings(destination,function,signature,image,true).empty())continue;
      for(auto address:SourceAccesses->writes(destination,bytes)) {
        std::set<unsigned> active;
        auto field=storedField(image,address.object,address.offset,bytes,active,value->getType()->isPointerTy());
        if(!field)continue;
        output<<function.getName()<<'\t'<<site<<'\t'<<field->root<<'\t'<<image.name(field->root)<<'\t'
            <<field->name<<'\t'<<field->offset<<'\t'<<bytes<<'\t'<<instruction.getOpcodeName()<<'\n';++count;
      }
    }
  }
  outs()<<"functions="<<functions<<" missing_field_observations="<<count<<'\n';return 0;
}
