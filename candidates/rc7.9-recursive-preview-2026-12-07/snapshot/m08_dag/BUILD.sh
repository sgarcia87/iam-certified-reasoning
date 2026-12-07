#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build
"${CXX:-g++}" -O3 -std=c++17 src/gmp_dag.cpp -lgmpxx -lgmp -o build/gmp_dag.tmp
mv build/gmp_dag.tmp build/gmp_dag
"${CXX:-g++}" -O3 -std=c++17 src/search.cpp -lgmpxx -lgmp -o build/search.tmp
mv build/search.tmp build/search
