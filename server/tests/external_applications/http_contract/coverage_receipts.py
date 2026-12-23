"""Verify passing HTTP workflow evidence against both mounted application inventories."""

import argparse
import json
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path


def receipts(
    path: Path, mount: str
) -> tuple[dict[str, list[str]], dict[str, set[str]]]:
    # Only a green workflow certifies its authorization, payload and persistence assertions.
    evidence: dict[str, set[str]] = defaultdict(set)
    inventories = []
    mounts = []
    for case in ET.parse(path).iter("testcase"):
        if any(case.find(tag) is not None for tag in ("failure", "error", "skipped")):
            raise ValueError(f"{path.name}: nonpassing {case.get('name')}")
        for item in case.findall("./properties/property"):
            value = item.attrib["value"]
            match item.attrib["name"]:
                case "application_inventory":
                    inventories.append(json.loads(value))
                case "application_mount":
                    mounts.append(value)
                case "application_operation":
                    operation, status, _elapsed = value.split(" | ")
                    evidence[operation].add(status)
                case "application_denial" | "application_response":
                    evidence[value].add(item.attrib["name"])
    if mounts != [mount] or len(inventories) != 1 or not inventories[0]:
        raise ValueError(f"{path.name}: expected one live inventory for {mount}")
    inventory = inventories[0]
    if inventory.keys() != evidence.keys():
        raise ValueError(
            f"{path.name}: unmatched operations {sorted(inventory.keys() ^ evidence.keys())}"
        )
    for operation, checks in evidence.items():
        required = {"application_denial", "application_response"}
        if not required <= checks or not any(
            code.isdigit() and 200 <= int(code) < 300 for code in checks
        ):
            raise ValueError(
                f"{path.name}: incomplete checks for {operation}: {sorted(checks)}"
            )
    return inventory, evidence


def matrix(direct: Path, proxy: Path) -> str:
    # The proxy must enforce the same grants and return the same successful status codes.
    inventory, first = receipts(direct, "/")
    mounted, second = receipts(proxy, "/api")
    if inventory != mounted or first != second:
        raise ValueError("The canonical and /api application contracts differ")
    lines = [
        "# External application HTTP coverage",
        "",
        "| Operation | Required grants | Success on both mounts | Authorization denials | Response validation | Status |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for operation, grants in sorted(inventory.items()):
        codes = ", ".join(sorted(code for code in first[operation] if code.isdigit()))
        lines.append(
            f"| {operation} | {', '.join(grants)} | {codes} | PASS | PASS | PASS |"
        )
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    # Write a matrix only after both independently collected suites have reconciled.
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("direct", type=Path)
    parser.add_argument("proxy", type=Path)
    args = parser.parse_args()
    print(matrix(args.direct, args.proxy), end="")
