#!/usr/bin/env bash
# Public build context needs traversable checkout directories for the
# non-root image user. Keep the caller's private umask for env and receipts.
set -euo pipefail

[[ $# == 3 ]]
repository=$1
tag=$2
destination=$3

umask 022
git -c advice.detachedHead=false clone --depth 1 --branch "$tag" \
  "$repository" "$destination" >/dev/null 2>&1
