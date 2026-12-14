#!/usr/bin/env bash
set -euo pipefail

RELEASE="${RELEASE:-webapp}"
NAMESPACE="${NAMESPACE:-ibxds0}"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
CHART_DIR="${SCRIPT_DIR}/helm/webapp"

if ! command -v helm >/dev/null 2>&1; then
  echo "ERROR: helm is not installed or not in PATH." >&2
  exit 1
fi

if helm status "$RELEASE" -n "$NAMESPACE" >/dev/null 2>&1; then
  echo "Release '$RELEASE' exists in namespace '$NAMESPACE' -> upgrading"
  helm upgrade "$RELEASE" "$CHART_DIR" --namespace "$NAMESPACE" "$@"
else
  echo "Release '$RELEASE' not found in namespace '$NAMESPACE' -> installing"
  helm install "$RELEASE" "$CHART_DIR" --namespace "$NAMESPACE" --create-namespace "$@"
fi

echo
helm status "$RELEASE" -n "$NAMESPACE"
