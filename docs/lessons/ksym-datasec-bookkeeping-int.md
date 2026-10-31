# Extern DATASEC preparation used a missing integer type

The [October 31 startup integration](../../experiments/aot/a3d/rung1/compiler-snapshot/analysis.md)
emits valid const-void native-address BTF, but its direct source entry needs
no 32-bit integer. Libbpf assumed one existed when rewriting externs into
DATASEC bookkeeping variables and wrote type ID zero. The actual minimal
guest then rejected BTF before trusted JIT export completed. The original
failure is retained in `results/rung1-minimal/pool-startup-export-kvm/`.

The existing libbpf extern preparation now adds its bookkeeping integer when
absent, before borrowing BTF pointers. Original extern types and the separate
address-only scalar role remain intact; the integer grants no memory extent.
Real-object address, typed-variable and function-extern units fail before the
fix and pass afterward. The same startup class then exports, links through
ordinary Kbuild and boots with native workload and console-byte parity. Do
not assign a native tier from a host metadata preparation failure.
