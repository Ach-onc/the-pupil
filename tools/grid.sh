#!/bin/sh
# tools/grid.sh out cols a b c ... : lay pictures out side by side
cd "$(dirname "$0")/../shots"; o=$1; c=$2; shift 2; n=0; in=""; f=""; for p in "$@"; do in="$in -i $p.png"; f="$f[$n]scale=1000:-1[s$n];"; n=$((n+1)); done
l=""; i=0; r=0; while [ $i -lt $n ]; do j=0; row=""; while [ $j -lt $c ]; do row="$row[s$((i+j))]"; j=$((j+1)); done; f="$f${row}hstack=$c[r$r];"; l="$l[r$r]"; r=$((r+1)); i=$((i+c)); done
[ $r -gt 1 ] && f="$f${l}vstack=$r" || f="${f}[r0]null"; ffmpeg -y -loglevel error $in -filter_complex "$f" $o.png
