#!/usr/bin/env python3
"""Convert the uv CycloneDX export on stdin into a GitHub dependency snapshot."""

import argparse
import json
import sys
from datetime import datetime, timezone


def main() -> None:
    """Read the locked graph and write the snapshot to stdout."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sha")
    parser.add_argument("ref")
    parser.add_argument("job_id")
    parser.add_argument("uv_version")
    args = parser.parse_args()

    sbom = json.load(sys.stdin)
    package_urls = {
        package["bom-ref"]: package["purl"] for package in sbom["components"]
    }
    if not package_urls or len(set(package_urls.values())) != len(package_urls):
        parser.error("Expected a nonempty set of unique package URLs")
    graph = {row["ref"]: row.get("dependsOn", []) for row in sbom["dependencies"]}
    root = sbom["metadata"]["component"]["bom-ref"]
    direct = set(graph[root])
    resolved = {
        url: {
            "package_url": url,
            "relationship": "direct" if ref in direct else "indirect",
            "dependencies": [package_urls[dep] for dep in graph[ref]],
        }
        for ref, url in package_urls.items()
    }
    json.dump(
        {
            "version": 0,
            "sha": args.sha,
            "ref": args.ref,
            "job": {"correlator": "uv-lock", "id": args.job_id},
            "detector": {
                "name": "uv CycloneDX export",
                "version": args.uv_version,
                "url": "https://docs.astral.sh/uv/reference/cli/#uv-export",
            },
            "scanned": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "manifests": {
                "uv.lock": {
                    "name": "uv.lock",
                    "file": {"source_location": "uv.lock"},
                    "resolved": resolved,
                }
            },
        },
        sys.stdout,
    )


if __name__ == "__main__":
    main()
