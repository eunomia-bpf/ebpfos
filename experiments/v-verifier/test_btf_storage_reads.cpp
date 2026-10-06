// SPDX-License-Identifier: GPL-2.0-only
// Test-only fixtures and address-preservation checks through LLVM/libbpf APIs.
#define main storageFixtureMain
#include "../../tools/componentizer/test_btf_native_storage.cpp"
#include "native_storage_reads.h"
#undef main
static int mutate(char **argv) {
  ebpfos::BTF image(argv[2]);StringRef mode=argv[4];
  auto variables=image.find(BTF_KIND_VAR,"native_records");
  auto functions=image.find(BTF_KIND_FUNC,"bpf_rdonly_cast");
  if(variables.size()!=1 || functions.size()!=1)return 1;
  auto *function=const_cast<btf_type *>(image.type(functions[0]));
  unsigned prototype=function->type;
  if(mode=="missing-helper") {
    int name=btf__add_str(image.data,"unavailable_cast");if(name<0)return 1;
    const_cast<btf_type *>(image.type(functions[0]))->name_off=name;
  }
  else if(mode=="wrong-helper") {
    auto *proto=const_cast<btf_type *>(image.type(prototype));
    const_cast<btf_param *>(btf_params(proto))[0].type=btf_params(proto)[1].type;
  } else if(mode=="fastcall" || mode=="parameter-tag" || mode=="unknown-tag") {
    const char *tag=mode=="unknown-tag"?"unknown_contract":mode=="fastcall"?"bpf_fastcall":"bpf_fastcall";
    if(btf__add_decl_tag(image.data,tag,functions[0],mode=="parameter-tag"?0:-1)<0)return 1;
  } else if(mode=="extern") {
    auto *variable=const_cast<btf_type *>(image.type(variables[0]));
    const_cast<struct btf_var *>(btf_var(variable))->linkage=BTF_VAR_GLOBAL_EXTERN;
  } else if(mode=="duplicate-allocation") {
    if(btf__add_datasec(image.data,".duplicate",48)<0 ||
       btf__add_datasec_var_info(image.data,variables[0],0,48)<0)return 1;
  } else if(mode=="extent" || mode=="percpu") {
    for(unsigned id=1;id<btf__type_cnt(image.data);++id) {
      auto *section=const_cast<btf_type *>(image.type(id));if(!btf_is_datasec(section))continue;
      for(unsigned i=0;i<btf_vlen(section);++i)if(btf_var_secinfos(section)[i].type==variables[0]) {
        if(mode=="extent")++const_cast<btf_var_secinfo *>(btf_var_secinfos(section))[i].size;
        else {
          int name=btf__add_str(image.data,".data..percpu");if(name<0)return 1;
          const_cast<btf_type *>(image.type(id))->name_off=name;
        }
        break;
      }
    }
  } else return 1;
  __u32 bytes;auto *raw=btf__raw_data(image.data,&bytes);std::error_code error;
  raw_fd_ostream out(argv[3],error);if(error || !raw)return 1;
  out.write(static_cast<const char *>(raw),bytes);return 0;
}
static int check(char **argv) {
  LLVMContext beforeContext,afterContext;SMDiagnostic error;
  auto before=parseIRFile(argv[2],error,beforeContext),after=parseIRFile(argv[3],error,afterContext);
  if(!before || !after)return 1;
  ImageTypes beforeTypes(argv[4],before->getDataLayout()),afterTypes(argv[4],after->getDataLayout());
  DenseMap<GlobalVariable *,Address> beforeRoots,afterRoots;
  nativeStorageRoots(*before,beforeTypes,beforeRoots);nativeStorageRoots(*after,afterTypes,afterRoots);
  unsigned reads=0;
  for(Function &function:*before) {
    auto *next=after->getFunction(function.getName());if(!next)return 1;
    SmallVector<LoadInst *,8> left,right;unsigned stores=0,nextStores=0;
    for(Instruction &i:instructions(function)){if(auto *l=dyn_cast<LoadInst>(&i))left.push_back(l);stores+=isa<StoreInst>(i);}
    for(Instruction &i:instructions(next)){if(auto *l=dyn_cast<LoadInst>(&i))right.push_back(l);nextStores+=isa<StoreInst>(i);}
    if(left.size()!=right.size() || stores!=nextStores)return 1;
    for(unsigned index=0;index<left.size();++index) {
      auto *load=left[index],*lowered=right[index];
      if(load->isVolatile()!=lowered->isVolatile() || load->getOrdering()!=lowered->getOrdering() ||
         load->getSyncScopeID()!=lowered->getSyncScopeID() || load->getAlign()!=lowered->getAlign() ||
         beforeTypes.layout.getTypeStoreSize(load->getType())!=afterTypes.layout.getTypeStoreSize(lowered->getType()))return 1;
      auto *gep=dyn_cast<GetElementPtrInst>(lowered->getPointerOperand());
      auto *call=gep?dyn_cast<CallInst>(gep->getPointerOperand()):nullptr;
      if(!call || !call->getCalledFunction() || call->getCalledFunction()->getName()!="bpf_rdonly_cast")continue;
      ++reads;if(load->isAtomic() || !isa<StructType>(gep->getSourceElementType()))return 1;
      auto original=storageAddress(beforeTypes,load->getPointerOperand(),beforeRoots);
      auto base=storageAddress(afterTypes,call->getArgOperand(0),afterRoots);
      APInt offset(64,0);if(!original || !base || !gep->accumulateConstantOffset(afterTypes.layout,offset))return 1;
      if(original->global->getName()!=base->global->getName() || original->offset!=base->offset+offset.getSExtValue())return 1;
      auto cell=storageCell(beforeTypes,*original->global,beforeRoots[original->global].object,
                            original->offset,beforeTypes.layout.getTypeStoreSize(load->getType()).getFixedValue());
      auto *id=dyn_cast<ConstantInt>(call->getArgOperand(1));
      if(!cell || !id || id->getZExtValue()!=cell->native || uint64_t(base->offset)!=cell->offset)return 1;
    }
  }
  return reads==unsigned(std::stoul(argv[5]))?0:1;
}
int main(int argc,char **argv) {
  if(argc==4 && StringRef(argv[1])=="--codegen-fixture") {
    LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[2],error,context);
    if(!module)return 1;
    // LLVM 18's BPF backend does not select atomic loads. They are checked
    // unchanged above; omit only this test fixture from the codegen check.
    if(auto *function=module->getFunction("load_atomic"))function->eraseFromParent();
    return write(*module,argv[3])?0:1;
  }
  if(argc==5 && StringRef(argv[1])=="--mutate")return mutate(argv);
  if(argc==6 && StringRef(argv[1])=="--check-reads")return check(argv);
  return storageFixtureMain(argc,argv);
}
