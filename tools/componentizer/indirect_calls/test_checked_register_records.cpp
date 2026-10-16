// SPDX-License-Identifier: GPL-2.0-only
// One generic record-register ABI class PoC. Host/LLVM checks, not KVM.
#include "checked_exports.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
#include <fstream>
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=5)return 2;
  LLVMContext c;SMDiagnostic diagnostic;auto module=parseIRFile(argv[1],diagnostic,c);
  if(!module)return 2;
  ebpfos::ImageTypes source(argv[2],module->getDataLayout());
  unsigned controls=0;
  auto require=[&](bool ok){++controls;if(!ok)errs()<<"record ABI control "<<controls<<" failed\n";assert(ok);};
  // An enum is a DICompositeType too, but it already has the correct C ABI.
  // Its identity/values and typedefs must survive the public prototype.
  {
    DIBuilder debug(*module);auto *file=debug.createFile("enum-controls","compiler");
    for(unsigned bits:{32,64}) {
      auto *integer=debug.createBasicType("unsigned",bits,dwarf::DW_ATE_unsigned);
      auto *enumeration=debug.createEnumerationType(file,"enum_control",file,1,bits,0,
        debug.getOrCreateArray({debug.createEnumerator("ZERO",0,true)}),integer);
      auto *alias=debug.createTypedef(enumeration,"enum_alias",file,1,file);
      auto *qualified=debug.createQualifiedType(dwarf::DW_TAG_const_type,alias);
      for(DIType *type:{static_cast<DIType *>(enumeration),static_cast<DIType *>(alias),static_cast<DIType *>(qualified)})
        require(ebpfos::checkedRegisterDescription(type,IntegerType::get(c,bits),debug)==type);
    }
    debug.finalize();
  }
  auto *b=btf__new_empty();require(b);
  int u32=btf__add_int(b,"u32",4,0),u64=btf__add_int(b,"u64",8,0),u16=btf__add_int(b,"u16",2,0);
  int ptr=btf__add_ptr(b,u32),floating=btf__add_float(b,"double",8);
  auto record=[&](const char *name,int size,int type,int offset=0,int bitfield=0) {
    int id=btf__add_struct(b,name,size);require(id>0);require(!btf__add_field(b,"value",type,offset,bitfield));return id;
  };
  int exact=record("exact",4,u32),nested=record("nested",4,exact),wide=record("wide",8,u64);
  int pointer=record("pointer",8,ptr),padded=record("padded",8,u32),shortRecord=record("short_record",2,u16);
  int shifted=record("shifted",8,u32,32),bits=record("bits",4,u32,0,16),real=record("real",8,floating);
  int multiple=record("multiple",8,u32);require(!btf__add_field(b,"second",u32,32,0));
  int unionType=btf__add_union(b,"union_record",4);require(!btf__add_field(b,"value",u32,0,0));
  int zero=btf__add_struct(b,"zero_sized",0);require(zero>0);
  int forward=btf__add_fwd(b,"forward",BTF_FWD_STRUCT);require(forward>0);
  __u32 bytes=0;auto *data=btf__raw_data(b,&bytes);require(data && bytes);
  std::string unit=std::string(argv[3])+".unit.btf";{std::ofstream f(unit,std::ios::binary);f.write((const char *)data,bytes);}
  ebpfos::BTF types(unit.c_str());
  for(auto id:{exact,nested,wide})require(ebpfos::checkedIntegerRecord(types,id)==unsigned(id==wide?64:32));
  require(ebpfos::checkedRegisterType(types,Type::getInt32Ty(c),exact));
  require(!ebpfos::checkedRegisterType(types,Type::getInt64Ty(c),exact));
  for(auto id:{pointer,padded,shortRecord,shifted,bits,real,multiple,unionType,zero,forward})
    require(!ebpfos::checkedIntegerRecord(types,id));
  json::Array calls;
  const char *names[]={"record_s32_case","record_u32_case","record_u64_case","record_return_case","record_nested_case","record_device_case","record_span_case","record_pair_case"};
  for(auto name:names) {
    auto *function=module->getFunction(name);auto ids=source.image.find(BTF_KIND_FUNC,name);
    require(function && !function->isDeclaration() && ids.size()==1);
    unsigned prototype=source.image.type(ids[0])->type;
    require(ebpfos::CheckedDispatch::nativeABI(*function,source,prototype));
    auto shape=[](Type *type)->std::string {if(type->isPointerTy())return "ptr";return "i"+std::to_string(type->getIntegerBitWidth());};
    json::Array args;for(auto &arg:function->args())args.push_back(shape(arg.getType()));
    calls.push_back(json::Object{{"prototype",prototype},{"result",shape(function->getReturnType())},
                                {"parameters",std::move(args)}});
  }
  json::Object requests{{"dispatch",std::move(calls)},{"references",json::Array{}},{"checked_status",true}};
  std::error_code definitionError;raw_fd_ostream definitions(std::string(argv[3])+".def",definitionError);require(!definitionError);
  auto report=ebpfos::checkedExports(*module,source,requests,definitions);
  {std::error_code error;raw_fd_ostream out(std::string(argv[3])+".requests.json",error);require(!error);out<<json::Value(std::move(requests));}
  require(report.getInteger("dispatch_entries")==8);
  for(auto &row:*report.getArray("entries")) {
    auto *entry=module->getFunction(*row.getAsObject()->getString("entry"));require(entry);
    auto signature=entry->getSubprogram()->getType()->getTypeArray();
    auto *returned=dyn_cast_or_null<DIType>(signature[0]);
    while(auto *alias=dyn_cast_or_null<DIDerivedType>(returned)) {
      auto tag=alias->getTag();if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
        tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
      returned=alias->getBaseType();
    }
    require(isa_and_nonnull<DIBasicType>(returned));
    auto id=row.getAsObject()->getInteger("prototype");auto *witness=module->getFunction("__ebpfos_checked_status_p"+std::to_string(*id)+"_type");
    require(witness && source.image.type(*id));
    // Every original C graph is the actual emitted witness, rather than an
    // integer-shaped substitute for the prototype guard.
    std::set<std::pair<unsigned,DIType *>> matched;
    require(source.describes(*id,witness->getSubprogram()->getType(),matched,true,true));
  }
  auto index=ebpfos::CheckedDispatch::nativeCatalog(*module,source,{});require(index.first==8);
  require(!verifyModule(*module,&errs()));
  Module callers("record-callers",c);callers.setTargetTriple("bpf");callers.setDataLayout(module->getDataLayout());
  auto *abort=Function::Create(FunctionType::get(Type::getVoidTy(c),{Type::getInt64Ty(c)},false),
    GlobalValue::ExternalLinkage,"bpf_throw",callers);abort->setSection(".ksyms");
  for(unsigned i=0;i<8;++i) {
    auto *original=module->getFunction(names[i]);auto *physical=original->getFunctionType();
    SmallVector<Type *,4> formals{Type::getInt64Ty(c)};formals.append(physical->param_begin(),physical->param_end());
    auto *owner=Function::Create(FunctionType::get(physical->getReturnType(),formals,false),
      GlobalValue::ExternalLinkage,std::string("call_")+names[i],callers);
    IRBuilder<> builder(BasicBlock::Create(c,"entry",owner));SmallVector<Value *,4> args;
    for(unsigned j=1;j<owner->arg_size();++j)args.push_back(owner->getArg(j));
    auto *call=builder.CreateCall(physical,builder.CreateIntToPtr(owner->getArg(0),PointerType::getUnqual(c)),args);
    builder.CreateRet(call);
    auto *row=(*report.getArray("entries"))[i].getAsObject();
    auto *entry=module->getFunction(*row->getString("entry"));
    auto *import=Function::Create(entry->getFunctionType(),GlobalValue::ExternalLinkage,entry->getName(),callers);
    import->setSection(".ksyms");require(ebpfos::CheckedDispatch::replace(*call,*import,abort));
  }
  require(!verifyModule(callers,&errs()));
  {std::error_code error;raw_fd_ostream out(std::string(argv[3])+".callers.bc",error);require(!error);WriteBitcodeToFile(callers,out);}
  std::error_code error;raw_fd_ostream out(argv[3],error);require(!error);WriteBitcodeToFile(*module,out);
  std::ofstream mapping(argv[4]);mapping<<"symbol,prototype,entry\n";
  for(unsigned i=0;i<8;++i){auto *row=(*report.getArray("entries"))[i].getAsObject();mapping<<names[i]<<','<<*row->getInteger("prototype")<<','<<row->getString("entry")->str()<<'\n';}
  outs()<<json::Value(json::Object{{"controls",controls},{"registered_host_targets",index.first},{"cases",8},
    {"original_bodies_changed",0},{"KVM",false}})<<'\n';btf__free(b);
}
