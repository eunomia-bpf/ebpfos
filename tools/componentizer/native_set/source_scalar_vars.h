// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "computed_scalar_vars.h"
#include "encoded_storage_values.h"
#include "../btf/btf_object_layout.h"
#include "../idioms/source_initializer_witnesses.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"

namespace ebpfos::native_set {
// A concrete native IR fragment still denotes its original C member when
// DWARF omits its location. Check the complete native parent layout and the
// existing integer projection before describing the separately allocated cell.
inline llvm::DIType *sourceScalarFragmentLayout(ImageTypes &types,llvm::DIType *source,
    uint64_t offset,uint64_t bits) {
  using namespace llvm;
  if(offset%8 || bits%8 || !bits)return nullptr;
  auto *projected=scalarSourceFragment(source,offset,bits);if(!projected)return nullptr;
  unsigned kind=isa<DIBasicType>(source)?BTF_KIND_INT:
      source->getTag()==dwarf::DW_TAG_typedef?BTF_KIND_TYPEDEF:BTF_KIND_STRUCT;
  DirectStorageTypes native(types.image);
  for(unsigned id:types.image.find(kind,source->getName())) {
    std::set<std::pair<unsigned,DIType *>> seen;
    if(!types.describes(id,source,seen,false,true))continue;
    unsigned member=native.scalarFragment(id,offset/8,bits/8);
    if(!member)continue;
    seen.clear();
    if(types.describes(member,projected,seen,false,true))return projected;
  }
  return nullptr;
}
// Assembly-defined storage may have a real, sized ELF allocation and a C
// extern declaration, but no native DWARF variable location. A matching native
// source definition can retain that C meaning after optimization drops its
// location. The C witness supplies meaning; the ELF supplies identity/extent, never its name
// alone. A physical LLVM scalar placeholder supplies no C declaration.
// Array elements must match an existing native C type. Do not infer storage
// types from the bytes of an untyped allocation.
template<class StorageMatches>
inline std::vector<ComputedScalar> sourceScalarVariables(const char *sourcePath,
    const char *typePath,const StaticDataIdentities &allocations,StorageMatches storageMatches) {
  using namespace llvm;
  LLVMContext context;SMDiagnostic error;
  auto source=getLazyIRFileModule(sourcePath,error,context);
  if(!source) {error.print("source storage",errs());report_fatal_error("cannot read storage declarations");}
  ImageTypes types(typePath,source->getDataLayout());std::vector<ComputedScalar> result;
  DIBuilder debug(*source,true);
  for(GlobalVariable &global:source->globals()) {
    Type *physical=global.getValueType();auto *integer=dyn_cast<IntegerType>(physical);
    bool array=isa<ArrayType>(physical);
    if((!integer && !array) || (array && !global.isDeclaration()) ||
        (!global.hasExternalLinkage() && !(global.hasInternalLinkage() && !global.isDeclaration())) ||
        global.isThreadLocal() || global.getAddressSpace() ||
        sourceGlobalMetadata(global,"ebpfos.runtime.capture") ||
        !types.image.find(BTF_KIND_VAR,global.getName()).empty())continue;
    uint64_t bytes=integer?types.layout.getTypeAllocSize(integer).getFixedValue():0;
    if(integer && ((bytes!=1 && bytes!=2 && bytes!=4 && bytes!=8) || (integer->getBitWidth()!=bytes*8 && integer->getBitWidth()!=1)))continue;
    auto allocation=array?allocations.externalAllocation(global.getName()):
        global.isDeclaration()?allocations.externalAllocation(global.getName(),bytes):
        allocations.namedAllocation(global.getName(),bytes);
    bool localDefinition=!global.isDeclaration() && allocations.contains(global.getName(),bytes);
    if((global.hasInternalLinkage() && !localDefinition) ||
        (!global.isDeclaration() && !localDefinition && !allocations.externalAllocation(global.getName(),bytes)))continue;
    if(!allocation)continue;
    SmallVector<DIGlobalVariableExpression *,2> descriptions;sourceGlobalDebug(global,descriptions);
    // Native LLVM retains the exact one-bit physical allocation and affine
    // C value expression even when final DWARF drops its location. Preserve
    // both facts; the importer must compose the same declaration/expression.
    if(integer && integer->getBitWidth()==1 && !global.isDeclaration())
      if(auto contract=EncodedStorageValues::sourceContract(global.getName(),descriptions)) {
        bool logical=true;
        for(auto *description:descriptions) {
          auto *variable=description->getVariable();
          auto name=variable->getLinkageName().empty()?variable->getName():variable->getLinkageName();
          logical&=name==global.getName() &&
              (!variable->isLocalToUnit() || !variable->getLinkageName().empty());
          auto *meaning=variable->getType();bool found=false;
          for(unsigned id:types.image.find(BTF_KIND_INT,meaning->getName())) {
            std::set<std::pair<unsigned,DIType *>> seen;
            found|=types.describes(id,meaning,seen,false,true);
          }
          logical&=found;
        }
        unsigned cell=0;
        if(logical)for(unsigned id=1;id<btf__type_cnt(types.image.data);++id) {
          auto *type=types.image.type(id);
          if(btf_is_int(type) && type->size==1 && btf_int_bits(type)==8 &&
              !btf_int_offset(type) && !(btf_int_encoding(type)&~BTF_INT_CHAR) &&
              !types.declarationTags.count(id)){cell=id;break;}
        }
        if(cell) {
          result.push_back({*allocation,cell,false,true,localDefinition?BTF_VAR_STATIC:BTF_VAR_GLOBAL_ALLOCATED,{},*contract});
          continue;
        }
      }
    SmallVector<DIType *,2> declarations;
    for(auto *description:descriptions) {
      auto *variable=description->getVariable();
      auto *expression=description->getExpression();auto part=expression->getFragmentInfo();
      DIType *projected=nullptr;
      if(!global.isDeclaration() && integer && part && expression->getNumElements()==3 &&
          expression->getElement(0)==dwarf::DW_OP_LLVM_fragment &&
          integer->getBitWidth()==part->SizeInBits)
        projected=sourceScalarFragmentLayout(types,variable->getType(),part->OffsetInBits,part->SizeInBits);
      StringRef name=variable->getLinkageName().empty()?variable->getName():variable->getLinkageName();
      auto *meaning=variable->getType();SmallPtrSet<DIType *,8> aliases;
      while(auto *alias=dyn_cast_or_null<DIDerivedType>(meaning)) {
        if(alias->getTag()!=dwarf::DW_TAG_typedef || !alias->getAnnotations().empty() ||
            !aliases.insert(meaning).second){meaning=nullptr;break;}
        meaning=alias->getBaseType();
      }
      auto *boolean=dyn_cast_or_null<DIBasicType>(meaning);
      bool bit=integer && integer->getBitWidth()==1;
      const uint64_t widening[]={dwarf::DW_OP_LLVM_convert,1,dwarf::DW_ATE_unsigned,
          dwarf::DW_OP_LLVM_convert,8,dwarf::DW_ATE_unsigned,dwarf::DW_OP_stack_value};
      std::vector<StorageValueOperation> operations;
      for(auto op:description->getExpression()->expr_ops())
        operations.push_back({op.getOp(),op.getNumArgs()?op.getArg(0):0});
      bool representation=projected || description->getExpression()->getNumElements()==0 ||
          (!global.isDeclaration() && identityScalarStorage(operations,bytes)) ||
          (bit && description->getExpression()->getElements()==ArrayRef<uint64_t>(widening));
      // Promoted locals retain their concrete linkage spelling. An arbitrary
      // TU-local definition cannot identify a same-named whole-image object.
      if((global.isDeclaration() && (variable->isLocalToUnit() || name!=global.getName())) ||
          (!global.isDeclaration() && (!variable->isDefinition() || name!=global.getName() ||
            (variable->isLocalToUnit() && variable->getLinkageName().empty()))) ||
          !representation || (bit && (!boolean || boolean->getEncoding()!=dwarf::DW_ATE_boolean ||
            boolean->getSizeInBits()!=8)) || !variable->getAnnotations().empty()) {
        declarations.clear();break;
      }
      declarations.push_back(projected?projected:variable->getType());
    }
    // The existing configured-header typeof witness also preserves extern
    // types when optimization drops debug metadata on the declaration itself.
    // Its actual initializer must address this same LLVM global.
    if(descriptions.empty())for(auto &witness:source->globals()) {
      if(witness.getName()!=(Twine("__ebpfos_data_type_")+global.getName()).str() ||
          !witness.hasInitializer() || witness.getInitializer()->stripPointerCasts()!=&global)continue;
      SmallVector<DIGlobalVariableExpression *,1> info;witness.getDebugInfo(info);
      if(info.size()!=1 || info[0]->getExpression()->getNumElements() ||
          !info[0]->getVariable()->getAnnotations().empty())continue;
      auto *pointer=dyn_cast<DIDerivedType>(info[0]->getVariable()->getType());
      if(pointer && pointer->getTag()==dwarf::DW_TAG_pointer_type &&
          pointer->getSizeInBits()==types.layout.getPointerSizeInBits() &&
          !pointer->getDWARFAddressSpace() && pointer->getAnnotations().empty())
        declarations.push_back(pointer->getBaseType());
    }
    if(declarations.empty())continue;
    if(array) {
      std::vector<SourceArrayStorage> arrays;
      for(auto *declaration:declarations) {
        auto complete=sourceArrayStorage(physical,declaration,allocation->bytes,types.layout,debug);
        if(!complete || (!arrays.empty() && complete->shape!=arrays[0].shape)) {arrays.clear();break;}
        arrays.push_back(std::move(*complete));
      }
      if(arrays.empty())continue;
      unsigned selected=0;bool ambiguous=false;
      for(unsigned id=1;id<btf__type_cnt(types.image.data);++id) {
        bool matches=true;
        for(auto &complete:arrays) {
          std::set<std::pair<unsigned,DIType *>> seen;
          if(!storageMatches(types,complete.elementStorage,id) ||
              !types.describes(id,complete.elementDescription,seen,false,true)) {matches=false;break;}
        }
        if(!matches)continue;
        if(selected && !types.equivalent(selected,id)) {ambiguous=true;break;}
        if(!selected)selected=id;
      }
      if(selected && !ambiguous)result.push_back({*allocation,selected,true,false,
          BTF_VAR_GLOBAL_ALLOCATED,arrays[0].shape});
      continue;
    }
    auto matches=[&](unsigned id) {
      for(auto *declaration:declarations) {
        SmallPtrSet<DIType *,8> seenTypes;
        DIType *leaf=declaration;
        while(auto *derived=dyn_cast_or_null<DIDerivedType>(leaf)) {
          unsigned tag=derived->getTag();
          if(!seenTypes.insert(leaf).second || !derived->getAnnotations().empty() ||
              (tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
               tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type))return false;
          leaf=derived->getBaseType();
        }
        if(!isa_and_nonnull<DIBasicType>(leaf))return false;
        std::set<std::pair<unsigned,DIType *>> seen;
        if(!types.describes(id,declaration,seen,false,true))return false;
      }
      return true;
    };
    unsigned selected=0;bool ambiguous=false;
    for(unsigned id=1;id<btf__type_cnt(types.image.data);++id) {
      auto *leaf=types.image.type(types.image.strip(id));
      if(!leaf || !btf_is_int(leaf) || leaf->size!=bytes ||
          btf_int_bits(leaf)!=bytes*8 || btf_int_offset(leaf))continue;
      bool contract=false;
      for(unsigned next=id;next;) {
        auto *type=types.image.type(next);contract|=types.declarationTags.count(next)!=0;
        if(btf_is_typedef(type) || btf_is_const(type) || btf_is_volatile(type) || btf_is_restrict(type))
          next=type->type;
        else break;
      }
      if(contract || !matches(id))continue;
      if(selected && !types.equivalent(selected,id)){ambiguous=true;break;}
      if(!selected)selected=id;
    }
    if(selected && !ambiguous)result.push_back({*allocation,selected,true,false,localDefinition?BTF_VAR_STATIC:BTF_VAR_GLOBAL_ALLOCATED});
  }
  debug.finalize();return result;
}
} // namespace ebpfos::native_set
