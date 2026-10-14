# V build retirement

Removed 12 published or canonical-derived V build trees, 7.57 GiB. [CSV](v-build-retirement-20261014.csv) records paths, sizes and retained compressed evidence. Each execution report and its CSV were checked byte-for-byte against `origin/main` before removal. Raw evidence remains compressed. P’s [composed ABI image](../../experiments/p-asm-files/native-adapter-compose-20261014.md) supersedes the old V image handoffs. Canonical IR/BTF/images were not copied or removed.

Two trees remain for the current native-pointee work and its load toolkit: `.build/v-native-pointees-20261014/` and `.build/v-typed-global-inputs-20261014/`. No compiler or KVM run was performed; no admission delta is claimed.
