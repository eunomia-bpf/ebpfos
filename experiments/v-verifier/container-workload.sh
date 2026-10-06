#!/bin/sh
set -eu
/bin/busybox echo hello | /bin/busybox cat
/bin/v-container-workload
