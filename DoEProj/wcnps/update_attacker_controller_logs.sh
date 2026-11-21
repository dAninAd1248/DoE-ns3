#!/usr/bin/env bash

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
SIMULATION="DoEProj/Attacker_Controller_Test.py"
LOG_DIR="${PROJECT_ROOT}/DoEProj/logFiles"
LEVEL="level_info"

usage()
{
    echo "Usage: ${0##*/} [--dry-run]"
    echo
    echo "Run the Attacker Controller simulation once per NS_LOG component"
    echo "and refresh the matching files in DoEProj/logFiles."
}

if [[ "${1:-}" == "-h" || "${1:-}" == "--help" ]]; then
    usage
    exit 0
fi

if [[ $# -gt 1 || ( $# == 1 && "${1}" != "--dry-run" ) ]]; then
    usage >&2
    exit 2
fi

DRY_RUN=false
if [[ "${1:-}" == "--dry-run" ]]; then
    DRY_RUN=true
fi

mkdir -p "${LOG_DIR}"

declare -a LOG_CONFIGS=(
    "LoggingBulkSendApplication.txt|LoggingBulkSendApplication=${LEVEL}"
    "ControllerAttackerApplication.txt|ControllerAttackerApplication=${LEVEL}"
    "MitmByteFillApplication.txt|MitmByteFillApplication=${LEVEL}"
    "ReplayMitMApplication.txt|ReplayMitMApplication=${LEVEL}"
    "MitmTcpRelayApplication.txt|MitmTcpRelayApplication=${LEVEL}"
    "LoggingPacketSink.txt|LoggingPacketSink=${LEVEL}"
)

cd "${PROJECT_ROOT}"

for config in "${LOG_CONFIGS[@]}"; do
    output_name="${config%%|*}"
    ns_log="${config#*|}"
    output_path="${LOG_DIR}/${output_name}"

    printf 'Updating %s with NS_LOG=%s\n' "${output_path}" "${ns_log}"

    if [[ "${DRY_RUN}" == true ]]; then
        continue
    fi

    NS_LOG="${ns_log}" ./ns3 run "${SIMULATION}" > "${output_path}" 2>&1
done
