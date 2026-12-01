# Direct queueing across services and a neighbour

Placement cohorts3201/3202 and the completed Native/placement/direct-queueing
comparison are in [per-service-table.md](per-service-table.md). The direct
queueing and neighbour results below remain unchanged.

The PostgreSQL-alone gain does not transfer uniformly. In these matched
cohorts, standalone Redis and nginx regress, while selected PostgreSQL with
an unselected nginx neighbour has mixed latency/interference effects.
All values below are Native → Native plus the same scoped
ttwu_queue_wakelist component. Rates are transactions/s for PostgreSQL and
requests/s for Redis/nginx. Exact new-cohort values and raw interrupt
endpoints are in services.csv; PostgreSQL3161 stays unchanged in cohort.csv.

## Application results

| Case | Throughput /s | p50 ms | p99 ms | Completed requests | Errors |
|---|---:|---:|---:|---:|---:|
|3161 PostgreSQL alone|69906.080024 → 80782.934726|0.137 → 0.126|0.739 → 0.581|2096781 → 2419274|0 → 0|
|3184 Redis SET|7710.58 → 6622.78|1.783 → 3.463|21.007 → 23.679|1000000 → 1000000|0 → 0|
|3184 Redis GET|11775.79 → 6706.46|0.927 → 3.039|17.695 → 24.031|1000000 → 1000000|0 → 0|
|3185 nginx alone|18935.14 → 16005.11|1.01 → 1.22|55.85 → 60.83|569433 → 481298|0 → 0|
|3186 selected PostgreSQL|18025.247682 → 19778.202742|0.207 → 0.226|10.483 → 9.039|538314 → 591545|0 → 0|
|3186 unselected nginx|10688.28 → 11834.93|2.43 → 2.11|64.2 → 82.27|321115 → 356229|0 → 0|


## Interrupts

CAL/RES count all four guest CPUs in the operation window. For3186 both
services share one joint counter bracket: the same counts are divided by
each service's own completion count. These are not service-origin counters.

| Case | CAL / request | RES / request | CAL+RES / request |
|---|---:|---:|---:|
|3161 PostgreSQL alone|0.112232989521 → 0.033593135792|1.28768812766e-05 → 1.28137614838e-05|0.112245866402 → 0.0336059495535|
|3184 Redis SET|0.320238 → 0.167067|5e-06 → 0.140673|0.320243 → 0.30774|
|3184 Redis GET|0.255646 → 0.17318|5e-06 → 0.066377|0.255651 → 0.239557|
|3185 nginx alone|0.257203217938 → 0.235319905755|7.02453141985e-06 → 8.31085938441e-05|0.257210242469 → 0.235403014349|
|3186 selected PostgreSQL|0.460404150737 → 0.431296012983|4.08683407825e-05 → 1.85953731331e-05|0.460445019078 → 0.431314608356|
|3186 unselected nginx|0.771816950314 → 0.716199411053|6.85112810052e-05 → 3.0879013219e-05|0.771885461595 → 0.716230290066|

Rates in the tables are rounded to12significant digits; CSV retains full precision.

## Interpretation

- PostgreSQL alone3161 retains its measured TPS+15.559240%,p50−8.029197%,
  p99−21.380244% and IPI/transaction−70.060412%.
- Redis3184 does not reproduce that gain: SET throughput−14.107888%,
  GET−43.048747%; both p50 and p99 worsen. CAL reductions are substantially
  offset by RES increases (SET5→140673,GET5→66377),leaving total
  IPI/request only−3.904223%/−6.295301%.
- nginx3185 similarly regresses: throughput−15.474034%,p50+20.792079%,
  p99+8.916741%,despite IPI/request−8.478367%.
- With PostgreSQL selected3186,PG throughput+9.724998% and p99−13.774683%,
  but p50+9.178744%. The unselected nginx neighbour has throughput+10.728106%
  and p50−13.168724%,while p99+28.146417%. Code-selection scope does not
  establish timing isolation from shared runqueues and CPU contention.
  Joint guest IPI counts increase247864→255142 (about+2.94%); their
  PG/nginx-normalized ratios decrease6.326577%/7.210289% as request counts
  rise. Neither total IPI reduction nor service-origin attribution follows.

The observed policy benefit is workload/run dependent. Redis and nginx
are valid negative transfer results,not missing outcomes; the neighbour
comparison is mixed. These runs bound a universal-gain claim while retaining
the positive PostgreSQL-alone evidence. No run was repeated or discarded.

## Actual load, scope and rollback

All three queue receipts,guest launches and benchmarks return0.
Each loads program5 targeting ttwu_queue_wakelist,16JIT bytes,
0verified/1trusted; published/restored1/1 with load,target-binding,
publication and restoration errors0. Source-accounting labels saying
verified1 do not describe execution: the logs say safety proof skipped.
Trusted compat provides isolation,not verification. The receipt records
code-selection restoration; no post-rollback performance window or per-body
instruction-hit count is available.

| Job | Publish ms | Detach ms | Host load1 max | Aggregate vCPU wait ms | Observation s |
|---|---:|---:|---:|---:|---:|
|3161 PG reference|70.924539|0.043301|4.76|50.248650|73.150061460|
|3184 Redis|17.114354|5.263285|33.29|759704.370444|558.998844458|
|3185 nginx|22.948394|0.039591|26.81|116238.631441|70.978255028|
|3186 PG + nginx|54.013691|0.183334|27.37|88370.910711|71.883634735|

All use the same retained Native image5006336bytes/mtime1795538530625405583,
four vCPUs,pinned host0–3,2048MiB,loopback/tmpfs. Clients are recorded in
root cgroup; selected service records match /redis-wakeup,/nginx-wakeup,
or /postgres-point-read. In3186 nginx is separately in /nginx-wakeup and
unselected. The selector is current/waker context,not wakee ownership.
Redis FLUSHDB returns exact OK before both identical seeded warmups;
all four measured operations process1000000requests with failed/rejected0.
nginx reports socket and HTTP errors0; PG failures/malformed log rows0.
Captured kernel,serial,controller and client logs have no corresponding
error headers. The3185 startup cgroup snapshot contains3processes and
3186's nginx snapshot5; neither is claimed to enumerate every timed worker
(the shared configuration requests4workers).

Each case is one Native→component cohort with fixed order and shared
server/allocator state. Host contention is high and differs substantially
from3161; it cannot by itself identify the cause of the observed changes.
Use each cohort's own Native comparator; do not rank services/policies by
cross-run absolute rates or claim statistical/causal isolation. Redis timed
windows are129.72/84.93s and151.04/149.19s (SET/GET); nginx30.10/30.08s;
the joint windows30.06/30.13s. Rates remain official client rates rather
than counts divided by rounded uptime brackets.

Raw results remain at /workspaces/store/trees/edit-loop-native/raw/pg-point-read/
under redis-wakeup,nginx-wakeup and postgres-nginx-neighbour.
Queue receipts: /workspaces/store/queue/job-3184/trials/1796093058788134702/,
job-3185/trials/1796093061039353085/,job-3186/trials/1796093063751365225/.
