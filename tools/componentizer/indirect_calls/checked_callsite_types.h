// SPDX-License-Identifier: GPL-2.0-only
#pragma once
// Optional frontend facts for calls whose declared type was erased by LTO.
// Only the original source checksum/location and a complete BTF prototype
// identify a call. These facts grant no target, pointer or memory permission.
struct CheckedCallsiteTypes {
  Analysis &source;
  CheckedPrototypeValues &values;
  struct Site {std::string file,checksum,function;unsigned line,column,prototype;};
  SmallVector<Site,8> sites;
  CheckedCallsiteTypes(Analysis &source,CheckedPrototypeValues &values):source(source),values(values) {
    const char *path=std::getenv("EBPFOS_CHECKED_CALLSITE_TYPES");if(!path)return;
    auto input=MemoryBuffer::getFile(path);if(!input)report_fatal_error("cannot read source call types");
    auto parsed=json::parse((*input)->getBuffer());
    if(!parsed || !parsed->getAsObject())report_fatal_error("invalid source call types");
    auto *object=parsed->getAsObject();auto *calls=object->getArray("calls");
    __u32 size=0;auto *data=btf__raw_data(source.btf.data,&size);
    auto digest=toHex(SHA256::hash(ArrayRef(static_cast<const uint8_t *>(data),size)),true);
    if(!calls || object->getString("source_btf_sha256")!=digest)
      report_fatal_error("source call types and source BTF differ");
    for(auto &entry:*calls) {
      auto *row=entry.getAsObject();if(!row)report_fatal_error("invalid source call type row");
      auto file=row->getString("file"),checksum=row->getString("source_md5"),function=row->getString("function");
      auto line=row->getInteger("line"),column=row->getInteger("column"),prototype=row->getInteger("prototype");
      if(!file || !checksum || !function || !line || !column || !prototype || file->empty() || function->empty() ||
         checksum->size()!=32 || *line<=0 || uint64_t(*line)>UINT32_MAX || *column<0 || uint64_t(*column)>UINT32_MAX ||
         *prototype<0 || uint64_t(*prototype)>UINT32_MAX ||
         (*prototype && (!source.btf.type(*prototype) || !btf_is_func_proto(source.btf.type(*prototype)))))
        report_fatal_error("invalid source call type row");
      sites.push_back({file->str(),checksum->str(),function->str(),unsigned(*line),unsigned(*column),unsigned(*prototype)});
    }
  }
  unsigned get(CallBase *call) {
    auto *location=call->getDebugLoc().get();
    auto *file=location ? location->getFile() : nullptr;
    auto *scope=location ? location->getScope()->getSubprogram() : nullptr;
    auto checksum=file ? file->getChecksum() : std::nullopt;
    if(!location || !scope || !checksum || checksum->Kind!=DIFile::CSK_MD5 ||
       call->hasOperandBundles() || call->isInlineAsm() || call->getCallingConv()!=CallingConv::C ||
       call->getFunctionType()->isVarArg())return 0;
    unsigned selected=0;
    for(auto &site:sites)if(site.file==file->getFilename() && site.function==scope->getName() &&
       site.line==location->getLine() && (!location->getColumn() || site.column==location->getColumn())) {
      if(site.checksum!=checksum->Value || !site.prototype || !values.callABI(call,site.prototype) ||
         (selected && !values.samePrototype(selected,site.prototype)))return 0;
      selected=site.prototype;
    }
    if(!selected)return 0;
    bool complete=values.completeSignatures,stored=values.storedSignatures;
    values.completeSignatures=true;values.storedSignatures=true;values.described.clear();
    auto leave=make_scope_exit([&]{values.completeSignatures=complete;values.storedSignatures=stored;values.described.clear();});
    std::set<unsigned> candidates,preferred;
    if(!values.local(call->getCalledOperand(),call,candidates,preferred))return 0;
    for(unsigned candidate:candidates)if(!values.samePrototype(selected,candidate))return 0;
    return selected;
  }
};
