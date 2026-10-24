// Match requested source field reads without using an access GEP as identity.
#include "componentizer/idioms/field_write_source.h"
#include <fstream>
int main(int argc,char **argv) {
  if(argc!=7)return 2;
  LLVMContext context;SMDiagnostic error;
  auto module=parseIRFile(argv[1],error,context);
  if(!module){error.print(argv[0],errs());return 1;}
  ebpfos::ImageTypes storage(argv[2],module->getDataLayout());StorageTypes=&storage;
  const auto &image=storage.image;
  if(!image.data){errs()<<image.error<<'\n';return 1;}
  SourceAccesses=std::make_unique<ebpfos::SourceAccessStorage>(*module,storage,
      [&](Type *type,unsigned id){return x86_effects::matchesStorage(storage,type,id);});
  x86_effects::sourceStorageRoots(*module,storage,OriginalStorageRoots,true);
  x86_effects::bindCpuSymbols(*module,argv[2]);
  std::set<std::pair<unsigned,uint64_t>> fields;
  std::ifstream requested(argv[3]);unsigned root;uint64_t offset;
  while(requested>>root>>offset)fields.emplace(root,offset);
  std::set<std::string> names;std::ifstream readers(argv[4]);
  for(std::string name;std::getline(readers,name);)if(!name.empty())names.insert(name);
  std::error_code code;raw_fd_ostream out(argv[5],code);
  if(code)return 1;
  raw_fd_ostream writers(argv[6],code);if(code)return 1;
  writers<<"function\tinstruction\tbtf_id\ttype\tfield\toffset\tbytes\tnew_value\tconditional\tunresolved_storage\tread_promotion\n";
  out<<"function\tinstruction\tbtf_id\ttype\tfield\toffset\tbytes\tunresolved_storage\tread_promotion\n";
  unsigned found=0,rows=0,writeRows=0;
  for(auto &function:*module)if(!function.isDeclaration()) {
    bool reader=names.count(function.getName().str());found+=reader;
    unsigned site=0;auto *signature=prototype(function,image);
    for(auto &instruction:instructions(function)) {
      unsigned current=site++;Value *destination=nullptr,*value=nullptr;
      unsigned bytes=0;bool conditional=false;
      if(auto source=ebpfos::percpuStoreFootprint(instruction,image)) {
        destination=source->first;value=source->second;bytes=source->bytes;
      } else if(auto source=sourceMemoryStore(instruction,image)) {
        destination=source->memory;value=source->value;bytes=source->bytes;
      } else if(auto *store=dyn_cast<StoreInst>(&instruction)) {
        destination=store->getPointerOperand();value=store->getValueOperand();
      } else if(auto *exchange=dyn_cast<AtomicCmpXchgInst>(&instruction)) {
        destination=exchange->getPointerOperand();value=exchange->getNewValOperand();conditional=true;
      } else if(auto *rmw=dyn_cast<AtomicRMWInst>(&instruction)) {
        destination=rmw->getPointerOperand();
        if(rmw->getOperation()==AtomicRMWInst::Xchg)value=rmw->getValOperand();
        bytes=module->getDataLayout().getTypeStoreSize(rmw->getType()).getFixedValue();
      }
      if(destination && value && !bytes) {
        auto size=module->getDataLayout().getTypeStoreSize(value->getType());
        if(!size.isScalable())bytes=size.getFixedValue();
      }
      // Partial/bulk/unbound effects remain in the complete compiler ledger.
      // These rows identify full pointer-cell writes, not closed writer sets.
      if(destination && bytes==module->getDataLayout().getPointerSize(0)) {
        std::set<std::pair<unsigned,uint64_t>> emitted;
        for(auto binding:loadingBindings(destination,function,signature,image,true,bytes)) {
          if(!binding.root || binding.offset<0)continue;
          std::set<unsigned> path;
          auto field=storedField(image,binding.root,binding.offset,bytes,path,true);
          if(!field || !fields.count({field->root,field->offset}) ||
              !emitted.emplace(field->root,field->offset).second)continue;
          std::string kind="unknown_new_word";
          if(value) {
            if(isa<ConstantPointerNull>(value) ||
                (isa<ConstantInt>(value) && cast<ConstantInt>(value)->isZero()))kind="null";
            else {
              SmallPtrSet<Value *,32> active;
              auto origin=pointerOrigin(value,active,module->getDataLayout());
              kind=origin==PointerOrigin::Source ? "source_origin_needs_lifetime_and_null_check" :
                  origin==PointerOrigin::IntegerAddress ? "integer_address_not_pointee" : "unknown_new_word";
            }
          }
          writers<<function.getName()<<'\t'<<current<<'\t'<<field->root<<'\t'<<image.name(field->root)
              <<'\t'<<field->name<<'\t'<<field->offset<<'\t'<<bytes<<'\t'<<kind<<'\t'
              <<unsigned(conditional)<<'\t'<<unsigned(binding.unresolvedStorage)<<"\t0\n";
          ++writeRows;
        }
      }
      auto *load=dyn_cast<LoadInst>(&instruction);
      if(!reader || !load)continue;
      auto *type=load->getType();
      if(!type->isPointerTy() && (!type->isIntegerTy() || type->getIntegerBitWidth()>64))continue;
      auto width=module->getDataLayout().getTypeStoreSize(type);
      if(width.isScalable() || !width.getFixedValue() || width.getFixedValue()>8)continue;
      bytes=width.getFixedValue();std::set<std::pair<unsigned,uint64_t>> emitted;
      for(auto binding:loadingBindings(load->getPointerOperand(),function,signature,image,true,bytes)) {
        if(!binding.root || binding.offset<0)continue;
        std::set<unsigned> path;
        auto field=storedField(image,binding.root,binding.offset,bytes,path,type->isPointerTy());
        if(!field || !fields.count({field->root,field->offset}) ||
            !emitted.emplace(field->root,field->offset).second)continue;
        out<<function.getName()<<'\t'<<current<<'\t'<<field->root<<'\t'<<image.name(field->root)
            <<'\t'<<field->name<<'\t'<<field->offset<<'\t'<<bytes<<'\t'
            <<unsigned(binding.unresolvedStorage)<<"\t0\n";
        ++rows;
      }
    }
  }
  outs()<<"requested="<<names.size()<<" found="<<found<<" fields="<<fields.size()
      <<" rows="<<rows<<" write_rows="<<writeRows<<" read_promotions=0\n";
}
