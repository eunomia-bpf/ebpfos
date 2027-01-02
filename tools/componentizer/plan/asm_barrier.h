// SPDX-License-Identifier: GPL-2.0-only OR MIT
#pragma once
#include "llvm/ADT/StringRef.h"
#include <string>

namespace ebpfos {
// An empty source template emits no machine instruction. Operand flow,
// clobbers, branches and the consumer's proof domain remain separate facts.
inline bool emptyAssemblyTemplate(llvm::StringRef text) {
 return text.trim().empty();
}
// LLVM spells these clobbers in braces; Clang's source AST does not.
inline bool asmPseudoClobber(llvm::StringRef name) {
 if(name.starts_with("{") && name.ends_with("}"))name=name.drop_front().drop_back();
 return name=="memory" || name=="flags" || name=="cc" ||
        name=="dirflag" || name=="fpsr";
}

struct AssemblyShape {
 bool sideEffects=false, branch=false, x86=false, x86_64=false;
 bool pseudoClobbers=true, directOperands=true, integerOutput=false;
 unsigned inputs=0, outputs=0, outputBits=0;
 std::string outputConstraint;
};
inline bool irqStateShape(const AssemblyShape &s) {
 return s.sideEffects && !s.branch && s.x86 && s.pseudoClobbers &&
        s.directOperands && !s.inputs && !s.outputs;
}
inline bool flagsSnapshotShape(const AssemblyShape &s) {
 return s.sideEffects && !s.branch && s.x86_64 && s.pseudoClobbers &&
        s.directOperands && !s.inputs && s.outputs==1 && s.integerOutput &&
        s.outputBits==64 && (s.outputConstraint=="r" || s.outputConstraint=="q" ||
                            s.outputConstraint=="er");
}
}
