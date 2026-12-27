#!/bin/bash
cd "$(dirname "${BASH_SOURCE[0]}")/.."; for s in 3 2; do for v in base new; do venv/bin/python bench/srvbench.py run/sb$s-$v bench/final-$v-$s.json > bench/final-$v-$s.log 2>&1; echo "$v $s $?"; done; done
