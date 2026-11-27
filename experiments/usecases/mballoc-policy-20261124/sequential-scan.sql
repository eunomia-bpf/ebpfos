\timing on
SELECT pg_relation_size('pgbench_accounts') AS heap_bytes,
       pg_total_relation_size('pgbench_accounts') AS total_relation_bytes;
EXPLAIN (ANALYZE, BUFFERS, TIMING OFF)
SELECT count(*), sum(aid::bigint), sum(abalance::bigint), sum(length(filler))
FROM pgbench_accounts;
