// SPDX-License-Identifier: GPL-2.0-only
#include "checked_exports.h"
#include "../native_set/declarations.h"
#include "../native_set/native_boundary_addresses.h"
#include "../native_set/native_private_symbols.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv) {
  // Extend the already generated native module without reconstructing its
  // published debug signatures. An explicit boundary list also requests a
  // monotonic callable-catalog refresh using the same source/ABI/effect proof.
  // Without that list callable permissions stay intact; collisions refuse.
  bool extend=argc>=2 && StringRef(argv[1])=="--extend";
  if(extend){--argc;++argv;}
  const char *nativeBtf=nullptr;
  if(argc>=3 && StringRef(argv[1])=="--native-btf") {
    nativeBtf=argv[2];argc-=2;argv+=2;
  }
  bool destructive=argc>=2 && StringRef(argv[1])=="--destructive-dispatch";
  if(destructive){--argc;++argv;}
  bool upgrade=argc>=2 && StringRef(argv[1])=="--upgrade-status";
  if(upgrade){--argc;++argv;}
  if((extend && argc!=6 && argc!=7) || (destructive && argc!=6 && argc!=7) ||
     (upgrade && argc!=7) ||
     (nativeBtf && argc>=2 && (StringRef(argv[1])=="--prototype-only" ||
                              StringRef(argv[1])=="--retain-boundary"))) {
    errs()<<"native BTF/extension options require the ordinary catalog interface\n";return 2;
  }
  if(argc==4 && StringRef(argv[1])=="--prototype-only") {
    LLVMContext context;SMDiagnostic diagnostic;
    auto module=parseIRFile(argv[2],diagnostic,context);
    if(!module){diagnostic.print(argv[0],errs());return 1;}
    SmallVector<GlobalVariable *> captures;
    for(auto &global:module->globals())if(global.getName().starts_with("ebpfos_native_proto_capture_")) {
      auto *value=global.hasInitializer()?dyn_cast<ConstantStruct>(global.getInitializer()):nullptr;
      auto *target=value && value->getNumOperands()==1 ? dyn_cast<Function>(value->getOperand(0)->stripPointerCasts()):nullptr;
      if(!target || !target->isDeclaration() || target->isIntrinsic() ||
         target->getCallingConv()!=CallingConv::C || target->isVarArg() || target->getAddressSpace() ||
         (target->getSubprogram() && !target->getSubprogram()->getAnnotations().empty())) {
        errs()<<"prototype capture requires an original function declaration\n";return 1;
      }
      captures.push_back(&global);
    }
    if(captures.empty())return 1;
    SmallPtrSet<GlobalVariable *,8> retained(captures.begin(),captures.end());
    for(auto it=module->global_begin();it!=module->global_end();) {
      auto &global=*it++;if(retained.count(&global))continue;
      global.replaceAllUsesWith(PoisonValue::get(global.getType()));global.eraseFromParent();
    }
    for(auto it=module->alias_begin();it!=module->alias_end();) {
      auto &alias=*it++;alias.replaceAllUsesWith(PoisonValue::get(alias.getType()));alias.eraseFromParent();
    }
    for(auto it=module->ifunc_begin();it!=module->ifunc_end();) {
      auto &function=*it++;function.replaceAllUsesWith(PoisonValue::get(function.getType()));function.eraseFromParent();
    }
    for(auto &function:*module){if(!function.isDeclaration())function.deleteBody();function.setSubprogram(nullptr);}
    module->setModuleInlineAsm("");
    SmallVector<GlobalValue *> used(captures.begin(),captures.end());appendToCompilerUsed(*module,used);
    if(verifyModule(*module,&errs()))return 1;
    std::error_code error;raw_fd_ostream output(argv[3],error);if(error)return 1;
    WriteBitcodeToFile(*module,output);
    outs()<<json::Value(json::Object{{"prototype_captures",captures.size()},{"callable_bodies",0}})<<'\n';return 0;
  }
  if(argc==5 && StringRef(argv[1])=="--retain-boundary") {
    LLVMContext context;SMDiagnostic diagnostic;
    auto module=parseIRFile(argv[2],diagnostic,context);
    if(!module){diagnostic.print(argv[0],errs());return 1;}
    auto retained=ebpfos::native_set::nativeBoundaryAddresses(*module,ebpfos::native_set::read(argv[3],false));
    if(verifyModule(*module,&errs()))return 1;
    std::error_code error;raw_fd_ostream output(argv[4],error);if(error)return 1;
    WriteBitcodeToFile(*module,output);
    outs()<<json::Value(json::Object{{"retained_native_entries",retained}})<<'\n';return 0;
  }
  if(argc!=4 && argc!=6 && argc!=7) {
    errs()<<"usage: native-function-catalog NATIVE_IR SOURCE_BTF OUTPUT_BC [REQUESTS_JSON OUTPUT_DEF [BOUNDARY_DEF]]\n";
    errs()<<"       native-function-catalog --retain-boundary PREOPT_IR BOUNDARY_DEF OUTPUT_BC\n";
    errs()<<"       native-function-catalog --prototype-only SOURCE_UNIT_IR OUTPUT_BC\n";
    errs()<<"       native-function-catalog --extend NATIVE_IR SOURCE_BTF OUTPUT_BC NEW_REQUESTS_JSON OUTPUT_DEF [BOUNDARY_DEF]\n";
    errs()<<"       Prefix ordinary/--extend arguments with --native-btf NATIVE_BTF to prove callable membership against the native image; exports still use SOURCE_BTF.\n";
    errs()<<"       --destructive-dispatch emits separate KF_DESTRUCTIVE status entries and retains that effect in the L1 guard. Requires matching updated L1 native IR.\n";
    errs()<<"       A destructive_dispatch=true request selects the same catalog/entry mode.\n";
    errs()<<"       Follow with --upgrade-status to emit that interface for every existing registered status provider in BOUNDARY_DEF.\n";
    return 2;
  }
  json::Object requests;
  if(argc>=6) {
    auto buffer=MemoryBuffer::getFile(argv[4]);
    if(!buffer) {
      errs()<<"cannot read dispatch request JSON "<<argv[4]<<": "
            <<buffer.getError().message()<<"\n";return 1;
    }
    auto parsed=json::parse((*buffer)->getBuffer());
    if(!parsed){errs()<<toString(parsed.takeError());return 1;}
    auto *object=parsed->getAsObject();if(!object)return 1;
    requests=std::move(*object);
    if(destructive)requests["destructive_dispatch"]=true;
    destructive=ebpfos::checkedDestructiveRequests(requests);
  }
  if(upgrade && !destructive) {
    errs()<<"status upgrade requires destructive dispatch requests or --destructive-dispatch\n";return 2;
  }
  LLVMContext c;SMDiagnostic diagnostic;auto module=parseIRFile(argv[1],diagnostic,c);
  if(!module){diagnostic.print(argv[0],errs());return 1;}
  ebpfos::ImageTypes source(argv[2],module->getDataLayout());
  std::unique_ptr<ebpfos::ImageTypes> nativeTypes;
  if(nativeBtf)nativeTypes=std::make_unique<ebpfos::ImageTypes>(nativeBtf,module->getDataLayout());
  auto &catalogTypes=nativeTypes ? *nativeTypes : source;
  std::set<std::string> restricted;
  std::set<std::string> statusProviders;
  json::Array privateSymbols;
  unsigned retained=0;
  if(argc==7) {
    auto list=ebpfos::native_set::read(argv[6],false);
    if(!extend) {
      retained=ebpfos::native_set::nativeBoundaryAddresses(*module,list);
      privateSymbols=ebpfos::native_set::nativePrivateSymbols(*module,list);
    }
    for(auto &row:list.contracts)restricted.insert(row.arguments[0]);
    for(auto &[name,row]:list.entries) {
      if(upgrade && StringRef(name).starts_with("__ebpfos_checked_status_p"))statusProviders.insert(name);
      SmallVector<StringRef> flags;StringRef(row.arguments.back()).split(flags,'|');
      for(auto flag:flags)if(flag.trim()!="0" && flag.trim()!="KF_RET_NULL" &&
          !(destructive && flag.trim()=="KF_DESTRUCTIVE"))restricted.insert(name);
    }
  }
  json::Object report;
  if(extend) {
    // A missing catalog must not turn an extension into permission to call
    // arbitrary native addresses. Its original checked storage stays intact.
    for(auto name:{"ebpfos_checked_native_functions","ebpfos_checked_native_function_count"}) {
      auto *catalog=module->getNamedGlobal(name);
      if(!catalog || !catalog->hasInitializer() || catalog->isWeakForLinker()) {
        errs()<<"extension requires the original defined callable catalog\n";return 1;
      }
    }
    report["extended"]=true;
    if(argc==7) {
      auto *count=dyn_cast<ConstantInt>(module->getNamedGlobal("ebpfos_checked_native_function_count")->getInitializer());
      if(!count || count->getBitWidth()!=32)report_fatal_error("native catalog count ABI differs");
      auto before=count->getZExtValue();
      auto [accepted,refused]=ebpfos::CheckedDispatch::nativeCatalog(*module,catalogTypes,restricted,true);
      report["previous_callable"]=before;report["callable"]=accepted;
      report["added_callable"]=accepted-before;report["refused"]=refused;
    }
  } else {
    auto [accepted,refused]=ebpfos::CheckedDispatch::nativeCatalog(*module,catalogTypes,restricted);
    report["callable"]=accepted;report["refused"]=refused;
  }
  if(argc==7 && !extend)report["retained_native_entries"]=retained;
  if(argc==7 && !extend)report["private_symbols"]=std::move(privateSymbols);
  if(argc>=6) {
    if(upgrade) {
      auto *calls=requests.getArray("dispatch");
      if(!calls || requests.getBoolean("checked_status")!=true)return 1;
      std::set<std::pair<int64_t,int64_t>> seen;
      for(auto &value:*calls) {
        auto *row=value.getAsObject();auto prototype=row ? row->getInteger("prototype") : std::nullopt;
        if(!prototype)return 1;
        seen.emplace(*prototype,row->getInteger("null_mask").value_or(0));
      }
      unsigned added=0;
      for(auto &name:statusProviders) {
        StringRef suffix=name;suffix.consume_front("__ebpfos_checked_status_p");
        unsigned mask=ebpfos::checkedEntryNullMask(name),prototype=0;
        if(mask==~0U)return 1;
        if(mask)suffix=suffix.take_front(suffix.find("_null"));
        if(suffix.getAsInteger(10,prototype) || !prototype)return 1;
        if(!seen.emplace(prototype,mask).second)continue;
        auto *provider=module->getFunction(name),*witness=module->getFunction(name+"_type");
        if(!provider || provider->isDeclaration() || !witness || witness->isDeclaration() ||
           witness->getCallingConv()!=CallingConv::C)return 1;
        auto spelling=[](Type *type)->std::string {
          if(type->isVoidTy())return "void";
          if(type->isPointerTy() && !type->getPointerAddressSpace())return "ptr";
          if(type->isIntegerTy() && type->getIntegerBitWidth()<=64)return "i"+std::to_string(type->getIntegerBitWidth());
          report_fatal_error("unsupported retained status provider register ABI");
        };
        json::Array parameters;for(auto &arg:witness->args())parameters.push_back(spelling(arg.getType()));
        json::Object row{{"prototype",prototype},{"result",spelling(witness->getReturnType())},
          {"parameters",std::move(parameters)}};
        if(mask)row["null_mask"]=mask;
        calls->push_back(std::move(row));++added;
      }
      report["upgraded_requests"]=added;
    }
    std::error_code ec;raw_fd_ostream definitions(argv[5],ec);if(ec)return 1;
    report["exports"]=ebpfos::checkedExports(*module,source,requests,definitions);
  }
  if(verifyModule(*module,&errs()))return 1;
  std::error_code error;raw_fd_ostream output(argv[3],error);if(error)return 1;WriteBitcodeToFile(*module,output);
  outs()<<formatv("{0:2}\n",json::Value(std::move(report)));
}
