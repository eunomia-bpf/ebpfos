// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "debug_linkage.h"
#include "clang/Basic/CodeGenOptions.h"
#include "clang/Frontend/CompilerInstance.h"
#include "llvm/ADT/STLExtras.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/Path.h"

namespace ebpfos {
inline llvm::json::Object sourceIdentity(clang::CompilerInstance &compiler,
 clang::SourceLocation location,llvm::StringRef name,bool column=false) {
 auto &sm=compiler.getSourceManager();location=sm.getExpansionLoc(location);
 llvm::SmallString<256> actual(sm.getFilename(location));
 // Configured commands run in their build directory. A relative header name
 // must not later be resolved in the linker's unrelated working directory.
 if(!actual.empty())llvm::sys::fs::make_absolute(actual);
 actual=ebpfos::sourceFilePath("",actual);auto debug=actual;
 for(auto &mapping:llvm::reverse(compiler.getCodeGenOpts().DebugPrefixMap))
  if(llvm::sys::path::replace_path_prefix(debug,mapping.first,mapping.second))break;
 llvm::json::Object result{{"name",name.str()},{"file",actual.str().str()},
  {"debug_file",debug.str().str()},{"line",sm.getSpellingLineNumber(location)}};
 if(column)result["column"]=sm.getSpellingColumnNumber(location);
 return result;
}
}
