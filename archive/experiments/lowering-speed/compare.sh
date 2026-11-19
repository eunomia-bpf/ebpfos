#!/bin/sh
# Compare two run_sample.py output folders: every stage's bitcode and its
# stdout and stderr must be byte-identical (cmp). Prints each difference and a count.
# usage: compare.sh OUT_A OUT_B
a=$1
b=$2
same=0
differ=0
for file in "$a"/*.bc "$a"/*.out "$a"/*.err; do
  name=$(basename "$file")
  if cmp -s "$file" "$b/$name"; then
    same=$((same+1))
  else
    differ=$((differ+1))
    echo "differs: $name"
  fi
done
echo "identical=$same different=$differ"
