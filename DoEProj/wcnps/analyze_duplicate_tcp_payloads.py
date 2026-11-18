#!/usr/bin/env python3

import argparse
import csv
import hashlib
import shutil
import subprocess
import sys
from collections import defaultdict
from collections import Counter
from pathlib import Path


def find_pcaps(directory):
    return sorted(
        path
        for path in directory.rglob("*")
        if path.is_file() and path.suffix.lower() in {".pcap", ".pcapng"}
    )


def analyze_pcap(pcap_path, tshark):
    command = [
        tshark,
        "-n",
        "-r",
        str(pcap_path),
        "-Y",
        "tcp.len > 10",
        "-T",
        "fields",
        "-E",
        "separator=\t",
        "-E",
        "occurrence=f",
        "-e",
        "frame.number",
        "-e",
        "tcp.stream",
        "-e",
        "tcp.srcport",
        "-e",
        "tcp.dstport",
        "-e",
        "tcp.seq",
        "-e",
        "tcp.len",
        "-e",
        "tcp.payload",
    ]

    result = subprocess.run(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "tshark failed")

    payloads = {}
    occurrences = defaultdict(list)
    varying_payloads = {}
    varying_occurrences = defaultdict(list)
    qualifying_frame_count = 0
    varying_frame_count = 0

    for line in result.stdout.splitlines():
        fields = line.split("\t")
        if len(fields) != 7 or not fields[6]:
            continue

        frame_number, stream, source_port, destination_port, sequence, length, hex_payload = fields
        payload = bytes.fromhex(hex_payload)
        payload_hash = hashlib.sha256(payload).digest()
        qualifying_frame_count += 1

        payloads.setdefault(payload_hash, payload)
        occurrences[payload_hash].append(
            {
                "frame": int(frame_number),
                "stream": int(stream) if stream else None,
                "source_port": int(source_port) if source_port else None,
                "destination_port": int(destination_port) if destination_port else None,
                "sequence": sequence,
                "tcp_length": int(length),
            }
        )

        if len(set(payload)) > 1:
            varying_frame_count += 1
            varying_payloads.setdefault(payload_hash, payload)
            varying_occurrences[payload_hash].append(
                {
                    "frame": int(frame_number),
                    "stream": int(stream) if stream else None,
                    "source_port": int(source_port) if source_port else None,
                    "destination_port": int(destination_port) if destination_port else None,
                    "sequence": sequence,
                    "tcp_length": int(length),
                }
            )

    duplicate_groups = []
    for payload_hash, occurrences_list in occurrences.items():
        if len(occurrences_list) > 1:
            duplicate_groups.append((payloads[payload_hash], occurrences_list))

    duplicate_groups.sort(key=lambda group: len(group[1]), reverse=True)

    varying_duplicate_groups = []
    for payload_hash, occurrences_list in varying_occurrences.items():
        if len(occurrences_list) > 1:
            varying_duplicate_groups.append(
                (varying_payloads[payload_hash], occurrences_list)
            )

    varying_duplicate_groups.sort(
        key=lambda group: len(group[1]),
        reverse=True,
    )
    return (
        duplicate_groups,
        varying_duplicate_groups,
        qualifying_frame_count,
        varying_frame_count,
    )


def print_report(
    pcap_path,
    duplicate_groups,
    varying_duplicate_groups,
    qualifying_frame_count,
    varying_frame_count,
):
    print(f"\n{pcap_path}")
    print("-" * len(str(pcap_path)))

    if not duplicate_groups:
        print("  No duplicate TCP payloads found.")
        print(
            f"  Frames with tcp.len > 10: {qualifying_frame_count}; "
            "frames with duplicate payloads: 0 (0.00%)"
        )
        return

    duplicate_frame_count = sum(len(occurrences) for _, occurrences in duplicate_groups)
    duplicate_rate = (
        duplicate_frame_count / qualifying_frame_count * 100
        if qualifying_frame_count
        else 0.0
    )
    occurrence_histogram = Counter(
        len(occurrences) for _, occurrences in duplicate_groups
    )

    print(f"  Qualifying frames (tcp.len > 10): {qualifying_frame_count}")
    print(
        f"  Frames with duplicate payloads: {duplicate_frame_count} "
        f"({duplicate_rate:.2f}%)"
    )
    print(f"  Duplicate payload groups: {len(duplicate_groups)}")
    print("  Occurrences-per-duplicate-group histogram:")
    for occurrence_count in sorted(occurrence_histogram):
        print(
            f"    {occurrence_count} occurrences: "
            f"{occurrence_histogram[occurrence_count]} group(s)"
        )

    varying_duplicate_frame_count = sum(
        len(occurrences) for _, occurrences in varying_duplicate_groups
    )
    varying_duplicate_rate = (
        varying_duplicate_frame_count / varying_frame_count * 100
        if varying_frame_count
        else 0.0
    )
    varying_occurrence_histogram = Counter(
        len(occurrences) for _, occurrences in varying_duplicate_groups
    )

    print("\n  Excluding constant-byte payloads")
    print(
        f"    Qualifying varying-byte frames: {varying_frame_count}"
    )
    print(
        f"    Frames with duplicate varying payloads: "
        f"{varying_duplicate_frame_count} "
        f"({varying_duplicate_rate:.2f}% of varying-byte frames)"
    )
    print(
        f"    Duplicate varying payload groups: "
        f"{len(varying_duplicate_groups)}"
    )
    print("    Occurrences-per-duplicate-group histogram:")
    if varying_occurrence_histogram:
        for occurrence_count in sorted(varying_occurrence_histogram):
            print(
                f"      {occurrence_count} occurrences: "
                f"{varying_occurrence_histogram[occurrence_count]} group(s)"
            )
    else:
        print("      No duplicate varying-byte payload groups")


def main():
    parser = argparse.ArgumentParser(
        description="Find duplicate TCP payloads in frames whose tcp.len is greater than 10."
    )
    parser.add_argument("directory", type=Path, help="Directory to scan recursively")
    parser.add_argument(
        "--csv",
        type=Path,
        help="Write duplicate payload details to this CSV file",
    )
    args = parser.parse_args()

    directory = args.directory.expanduser().resolve()
    if not directory.is_dir():
        parser.error(f"Not a directory: {directory}")

    tshark = shutil.which("tshark")
    if tshark is None:
        parser.error("tshark is required but was not found in PATH")

    pcaps = find_pcaps(directory)
    if not pcaps:
        print(f"No .pcap or .pcapng files found in {directory}")
        return 0

    csv_files = []
    total_qualifying_frames = 0
    total_duplicate_frames = 0
    total_varying_frames = 0
    total_varying_duplicate_frames = 0
    for pcap_path in pcaps:
        try:
            (
                duplicate_groups,
                varying_duplicate_groups,
                qualifying_frame_count,
                varying_frame_count,
            ) = analyze_pcap(pcap_path, tshark)
            duplicate_frame_count = sum(
                len(occurrences) for _, occurrences in duplicate_groups
            )
            varying_duplicate_frame_count = sum(
                len(occurrences) for _, occurrences in varying_duplicate_groups
            )
            total_qualifying_frames += qualifying_frame_count
            total_duplicate_frames += duplicate_frame_count
            total_varying_frames += varying_frame_count
            total_varying_duplicate_frames += varying_duplicate_frame_count
            print_report(
                pcap_path,
                duplicate_groups,
                varying_duplicate_groups,
                qualifying_frame_count,
                varying_frame_count,
            )
            if args.csv:
                csv_files.append((pcap_path, duplicate_groups))
        except (RuntimeError, ValueError) as error:
            print(f"\n{pcap_path}: ERROR: {error}", file=sys.stderr)

    if len(pcaps) > 1:
        overall_duplicate_rate = (
            total_duplicate_frames / total_qualifying_frames * 100
            if total_qualifying_frames
            else 0.0
        )
        overall_varying_duplicate_rate = (
            total_varying_duplicate_frames / total_varying_frames * 100
            if total_varying_frames
            else 0.0
        )
        print("\nOverall summary")
        print("---------------")
        print(f"  PCAP files analyzed: {len(pcaps)}")
        print(f"  Qualifying frames (tcp.len > 10): {total_qualifying_frames}")
        print(
            f"  Frames with duplicate payloads: {total_duplicate_frames} "
            f"({overall_duplicate_rate:.2f}%)"
        )
        print(
            f"  Varying-byte frames: {total_varying_frames}"
        )
        print(
            f"  Frames with duplicate varying payloads: "
            f"{total_varying_duplicate_frames} "
            f"({overall_varying_duplicate_rate:.2f}% of varying-byte frames)"
        )

    if args.csv:
        output_path = args.csv.expanduser().resolve()
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with output_path.open("w", newline="", encoding="utf-8") as csv_file:
            writer = csv.writer(csv_file)
            writer.writerow(
                [
                    "pcap",
                    "payload_length",
                    "occurrences",
                    "payload_sha256",
                    "frame",
                    "tcp_stream",
                    "source_port",
                    "destination_port",
                    "tcp_sequence",
                ]
            )
            for pcap_path, duplicate_groups in csv_files:
                for payload, occurrences in duplicate_groups:
                    payload_hash = hashlib.sha256(payload).hexdigest()
                    for occurrence in occurrences:
                        writer.writerow(
                            [
                                str(pcap_path),
                                len(payload),
                                len(occurrences),
                                payload_hash,
                                occurrence["frame"],
                                occurrence["stream"],
                                occurrence["source_port"],
                                occurrence["destination_port"],
                                occurrence["sequence"],
                            ]
                        )
        print(f"\nCSV written to {output_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
