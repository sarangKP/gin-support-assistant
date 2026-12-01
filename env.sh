#!/usr/bin/env bash
# Source this before any uv/go command: `source env.sh`
# Keeps all caches, tool installs and temp files inside this project folder,
# off the nearly-full root partition (see PRD "Storage rules").

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

export UV_CACHE_DIR="$PROJECT_DIR/.cache/uv"
export UV_PYTHON_CACHE_DIR="$PROJECT_DIR/.cache/uv-python"
export UV_PYTHON_INSTALL_DIR="$PROJECT_DIR/.tools/uv-python"
export UV_TOOL_DIR="$PROJECT_DIR/.tools/uv-tools"

export GOPATH="$PROJECT_DIR/.cache/go"
export GOMODCACHE="$PROJECT_DIR/.cache/go/pkg/mod"
export GOCACHE="$PROJECT_DIR/.cache/go-build"

export npm_config_cache="$PROJECT_DIR/.cache/npm"
export XDG_CACHE_HOME="$PROJECT_DIR/.cache"
export TMPDIR="$PROJECT_DIR/.tmp"

mkdir -p \
  "$UV_CACHE_DIR" "$UV_PYTHON_CACHE_DIR" "$UV_PYTHON_INSTALL_DIR" "$UV_TOOL_DIR" \
  "$GOPATH" "$GOMODCACHE" "$GOCACHE" \
  "$npm_config_cache" "$XDG_CACHE_HOME" "$TMPDIR"
