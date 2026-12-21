#!/usr/bin/env bash
# Clone Blueprint's upstream engines into thirdparty/ at pinned commits.
# thirdparty/ is gitignored: this script is how the code gets there.
# To upgrade, change a commit below, rerun, and re-check the gates.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$ROOT/thirdparty"

fetch() {
  local name="$1" url="$2" commit="$3"
  local dir="$ROOT/thirdparty/$name"
  if [ -d "$dir/.git" ]; then
    echo "== $name: updating to $commit"
  else
    echo "== $name: cloning $url"
    git init -q "$dir"
    git -C "$dir" remote add origin "$url"
  fi
  git -C "$dir" fetch -q --depth 1 origin "$commit"
  git -C "$dir" checkout -q --detach FETCH_HEAD
  echo "   at $(git -C "$dir" log -1 --format='%h %cd' --date=short)"
}

# name               url                                                  pinned commit
fetch text-to-cad      https://github.com/earthtojake/text-to-cad.git      505e299a1bfe506a31c20a655f677c1bed951533
fetch KiCAD-MCP-Server https://github.com/mixelpixx/KiCAD-MCP-Server.git   e3370b65f233532133409895766da9b1e7cdeb71

echo "Done. Next: integrations/text-to-cad/README.md and integrations/kicad-mcp/README.md"
