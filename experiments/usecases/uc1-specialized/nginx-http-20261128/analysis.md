# nginx receive-side static GET

Native protocol observation 2152 completed successfully. Existing wrk sends exactly 40 bytes for GET / with Host 127.0.0.1:8080. nginx 1.27.0 sends 4336 bytes: 240 header bytes and the exact 4096-byte zero file; date value offset 45. Full raw bytes and retained five-second warmup are in protocol-2152. No timed pair or nginx speedup result exists yet.

The HTTP template is captured afresh from each arm's own nginx, retaining its Last-Modified and ETag. Date must be generated for each reply. The immutable-file and exact-request boundary is in plan.md. Redis's earlier result and fixed request/value limitations are separate in redis-tcp-20261127/scope.md.
