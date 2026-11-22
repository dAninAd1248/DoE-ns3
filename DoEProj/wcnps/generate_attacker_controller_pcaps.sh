#!/usr/bin/env bash

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
SIMULATION="${PROJECT_ROOT}/DoEProj/Attacker_Controller_Test.py"
PCAP_DIR="${PROJECT_ROOT}/DoEProj/pcapFiles/AttackerController"
TEMP_DIR=""

usage()
{
    echo "Usage: ${0##*/} [--dry-run]"
    echo
    echo "Run 10 Attacker Controller simulations and save their PCAP files by"
    echo "attack state and error rate."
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

declare -a SIMULATIONS=(
    "noattack|no-error|False|0.0"
    "noattack|error-1-percent|False|0.01"
    "noattack|error-5-percent|False|0.05"
    "noattack|error-10-percent|False|0.10"
    "noattack|error-20-percent|False|0.20"
    "attack|no-error|True|0.0"
    "attack|error-1-percent|True|0.01"
    "attack|error-5-percent|True|0.05"
    "attack|error-10-percent|True|0.10"
    "attack|error-20-percent|True|0.20"
)

cleanup()
{
    if [[ -n "${TEMP_DIR}" && -d "${TEMP_DIR}" ]]; then
        rm -rf "${TEMP_DIR}"
    fi
}
trap cleanup EXIT

if [[ ! -f "${SIMULATION}" ]]; then
    echo "Simulation not found: ${SIMULATION}" >&2
    exit 1
fi

mkdir -p "${PCAP_DIR}"

for config in "${SIMULATIONS[@]}"; do
    IFS='|' read -r attack_state error_label attack error_rate <<< "${config}"
    mkdir -p "${PCAP_DIR}/${attack_state}/${error_label}"
done

delete_pcaps()
{
    find "${PCAP_DIR}" -maxdepth 1 -type f -name '*.pcap' -delete
}

printf 'Clearing existing top-level PCAP files in %s\n' "${PCAP_DIR}"
if [[ "${DRY_RUN}" == false ]]; then
    delete_pcaps
fi

cd "${PROJECT_ROOT}"
TEMP_DIR="$(mktemp -d "${PROJECT_ROOT}/scratch/attacker-controller-pcaps.XXXXXX")"

for config in "${SIMULATIONS[@]}"; do
    IFS='|' read -r attack_state error_label attack error_rate <<< "${config}"
    destination="${PCAP_DIR}/${attack_state}/${error_label}"
    temp_script="${TEMP_DIR}/${attack_state}-${error_label}.py"

    printf 'Running %s / %s -> %s\n' "${attack_state}" "${error_label}" "${destination}"

    if [[ "${DRY_RUN}" == true ]]; then
        continue
    fi

    sed '/^#mitm 1 has replay$/,$d' "${SIMULATION}" > "${temp_script}"

    if [[ "${error_label}" == "no-error" ]]; then
        printf 'runTest(RunError=False, Attack=%s)\n' "${attack}" >> "${temp_script}"
    else
        printf 'runTest(RunError=True, ErrorRate=%s, Attack=%s)\n' "${error_rate}" "${attack}" >> "${temp_script}"
    fi

    delete_pcaps

    relative_script="${temp_script#"${PROJECT_ROOT}/"}"
    ./ns3 run "${relative_script}"

    generated_count="$(find "${PCAP_DIR}" -maxdepth 1 -type f -name '*.pcap' | wc -l | tr -d ' ')"
    if [[ "${generated_count}" == "0" ]]; then
        echo "No PCAP files generated for ${attack_state} / ${error_label}" >&2
        exit 1
    fi

    find "${PCAP_DIR}" -maxdepth 1 -type f -name '*.pcap' -exec mv {} "${destination}/" \;
done
