# Linker retention is not a table-address observation

With LLVM opaque pointers, a table retained by `llvm.used` or
`llvm.compiler.used` has a `ConstantArray` initializer as its immediate user.
Looking only for the global variable misclassified that array as an address
escape and refused otherwise eligible operations tables.

The shared table reader recognizes an array as linker metadata only when all
its users are those LLVM retention globals. An ordinary array or another
consumer keeps the escape refusal. This preserves the pointer-identity check
without adding work to method calls.

The regression is
`OperationsTables.test_linker_retention_does_not_observe_the_table_address`;
execution evidence is in [L4](../../experiments/v-linking/l4/analysis.md).
