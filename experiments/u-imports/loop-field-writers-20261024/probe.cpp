// Source diagnostic only. Reuse the census's field coordinates and layouts;
// none of these coordinates is a pointer capability or a loop trip count.
// build.py extracts the helper definitions before the census's main().
#include "componentizer/idioms/field_write_source.h"
#include "llvm/Analysis/LoopInfo.h"
#include <fstream>

int main(int argc,char **argv) {
  if(argc!=5) {
    errs()<<"usage: probe source.bc source.btf selected-names output.tsv\n";
    return 2;
  }
  LLVMContext context;SMDiagnostic error;
  auto module=parseIRFile(argv[1],error,context);
  if(!module){error.print(argv[0],errs());return 1;}
  ebpfos::ImageTypes storage(argv[2],module->getDataLayout());StorageTypes=&storage;
  const auto &image=storage.image;
  if(!image.data){errs()<<image.error<<'\n';return 1;}
  SourceAccesses=std::make_unique<ebpfos::SourceAccessStorage>(*module,storage,
      [&](Type *type,unsigned id){return x86_effects::matchesStorage(storage,type,id);});
  x86_effects::sourceStorageRoots(*module,storage,OriginalStorageRoots,true);
  std::ifstream names(argv[3]);std::set<std::string> selected;
  for(std::string name;std::getline(names,name);)if(!name.empty())selected.insert(name);
  std::error_code ec;raw_fd_ostream output(argv[4],ec);
  if(ec){errs()<<ec.message()<<'\n';return 1;}
  output<<"function\tloop\theader\tdepth\tkind\tinstruction\topcode\tin_loop\tvolatile\tatomic\tbtf_id\ttype\tfield\toffset\tbytes\tunresolved_storage\tread_promotion\n";
  unsigned found=0,loopCount=0,fieldCount=0;
  for(auto &function:*module) {
    if(!selected.count(function.getName().str()))continue;
    ++found;
    if(function.isDeclaration()) {
      output<<function.getName()<<"\t\t\t\tdeclaration\t\t\t\t\t\t\t\t\t\t\t\t0\n";
      continue;
    }
    const auto *signature=prototype(function,image);
    DominatorTree dominance(function);LoopInfo loops(dominance);
    DenseMap<Instruction *,unsigned> sites;DenseMap<BasicBlock *,unsigned> blocks;
    unsigned site=0,block=0;
    for(auto &bb:function){blocks[&bb]=block++;for(auto &instruction:bb)sites[&instruction]=site++;}
    unsigned ordinal=0;
    for(auto *loop:loops.getLoopsInPreorder()) {
      ++loopCount;unsigned id=ordinal++;
      auto prefix=[&](StringRef kind) {
        output<<function.getName()<<'\t'<<id<<'\t'<<blocks[loop->getHeader()]<<'\t'
            <<loop->getLoopDepth()<<'\t'<<kind<<'\t';
      };
      SmallVector<BasicBlock *,8> exiting;loop->getExitingBlocks(exiting);
      prefix("loop");output<<"\t\t\t\t\t\t\t\t\t\t\t0\n";
      SmallVector<Value *,32> pending;SmallPtrSet<Value *,32> visited;
      for(auto *bb:exiting) {
        auto *terminator=bb->getTerminator();
        if(auto *branch=dyn_cast<BranchInst>(terminator);branch && branch->isConditional())
          pending.push_back(branch->getCondition());
        else if(auto *selection=dyn_cast<SwitchInst>(terminator))pending.push_back(selection->getCondition());
        else {prefix("unknown_exit");output<<sites[terminator]<<'\t'<<terminator->getOpcodeName()<<"\t1\t\t\t\t\t\t\t\t\t0\n";}
      }
      if(exiting.empty()){prefix("no_exit");output<<"\t\t\t\t\t\t\t\t\t\t\t0\n";}
      while(!pending.empty()) {
        Value *value=pending.pop_back_val();if(!visited.insert(value).second)continue;
        auto *instruction=dyn_cast<Instruction>(value);if(!instruction || instruction->getFunction()!=&function)continue;
        Value *address=nullptr;Type *valueType=nullptr;bool atomic=false,vol=false;
        if(auto *load=dyn_cast<LoadInst>(instruction)) {
          address=load->getPointerOperand();valueType=load->getType();atomic=load->isAtomic();vol=load->isVolatile();
        } else if(auto *exchange=dyn_cast<AtomicCmpXchgInst>(instruction)) {
          address=exchange->getPointerOperand();valueType=exchange->getCompareOperand()->getType();atomic=true;vol=exchange->isVolatile();
        } else if(auto *rmw=dyn_cast<AtomicRMWInst>(instruction)) {
          address=rmw->getPointerOperand();valueType=rmw->getValOperand()->getType();atomic=true;vol=rmw->isVolatile();
        }
        auto row=[&](StringRef kind) {
          prefix(kind);output<<sites[instruction]<<'\t'<<instruction->getOpcodeName()<<'\t'
              <<unsigned(loop->contains(instruction))<<'\t'<<unsigned(vol)<<'\t'<<unsigned(atomic)<<'\t';
        };
        if(address) {
          auto width=module->getDataLayout().getTypeStoreSize(valueType);
          unsigned bytes=width.isScalable() ? 0 : width.getFixedValue();
          auto bindings=bytes && bytes<=8 ? loadingBindings(address,function,signature,image,true,bytes) : std::vector<Binding>{};
          // A surviving source GEP can still name its field when a PHI has
          // erased the incoming pointer binding. Reuse the checked layout
          // fallback only as a coordinate; it keeps storage unresolved.
          if(bindings.empty() && bytes && bytes<=8)
            bindings=loadingBindings(address,function,signature,image,false,bytes);
          std::set<std::pair<unsigned,uint64_t>> emitted;
          for(auto binding:bindings) {
            if(!binding.root || binding.offset<0)continue;
            std::set<unsigned> active;
            auto field=storedField(image,binding.root,binding.offset,bytes,active,valueType->isPointerTy());
            if(!field || !emitted.emplace(field->root,field->offset).second)continue;
            row("condition_field");output<<field->root<<'\t'<<image.name(field->root)<<'\t'
                <<field->name<<'\t'<<field->offset<<'\t'<<bytes<<'\t'
                <<unsigned(binding.unresolvedStorage)<<"\t0\n";++fieldCount;
          }
          if(emitted.empty()){row("unresolved_load");output<<"\t\t\t\t"<<bytes<<"\t1\t0\n";}
        } else if(auto *call=dyn_cast<CallBase>(instruction)) {
          row(call->isInlineAsm() ? "assembly_condition" : "call_condition");output<<"\t\t\t\t\t1\t0\n";
          // Argument dependencies are reported, not a summary of the callee's
          // reads or effects. Those remain independent proof obligations.
        }
        for(auto &operand:instruction->operands())if(!isa<BasicBlock>(operand) && !isa<Function>(operand))pending.push_back(operand.get());
      }
    }
    if(loops.empty())output<<function.getName()<<"\t\t\t\tno_natural_loop\t\t\t\t\t\t\t\t\t\t\t\t0\n";
  }
  outs()<<"selected="<<selected.size()<<" found="<<found<<" loops="<<loopCount<<" condition_field_rows="<<fieldCount<<'\n';
  return found==selected.size() ? 0 : 1;
}
