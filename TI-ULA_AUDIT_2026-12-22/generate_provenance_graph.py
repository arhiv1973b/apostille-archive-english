import argparse
import hashlib
import json
import sys
from datetime import datetime

try:
    from datetime import UTC
except ImportError:
    from datetime import timezone

    UTC = timezone.utc
from pathlib import Path


def compute_sha256(file_path: Path) -> str:
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        for byte_block in iter(lambda: f.read(65536), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()


def main():
    parser = argparse.ArgumentParser(description="Generate or verify provenance graph")
    parser.add_argument(
        "--root",
        type=str,
        default=str(Path(__file__).resolve().parent.parent),
        help="Root directory",
    )
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Verify provenance graph integrity without rewriting",
    )
    args = parser.parse_args()

    ROOT = Path(args.root).resolve()
    AUDIT_DIR = ROOT / "TI-ULA_AUDIT_2026-12-22"
    out_path = AUDIT_DIR / "PROVENANCE_GRAPH.json"

    edges = [
        {
            "source": "case-3-3192-2026/portfolio-case-macheret-3-3192-2026-v4-ro.html",
            "target": "case-3-3192-2026/Dosar_3-3192-2026_Complet_Holban_Pruteanu_RO_RU_v4.pdf",
            "relation": "references_master_pdf",
        },
        {
            "source": "case-3-3192-2026/portfolio-case-macheret-3-3192-2026-v4-ro.html",
            "target": "case-3-3192-2026/manifest-3-3192-2026.json",
            "relation": "references_manifest",
        },
        {
            "source": "case-3-3192-2026/manifest-3-3192-2026.json",
            "target": "case-3-3192-2026/Dosar_3-3192-2026_Complet_Holban_Pruteanu_RO_RU_v4.pdf",
            "relation": "contains_hash",
        },
    ]

    key_files = [
        ROOT
        / "case-3-3192-2026"
        / "Dosar_3-3192-2026_Complet_Holban_Pruteanu_RO_RU_v4.pdf",
        ROOT / "case-3-3192-2026" / "manifest-3-3192-2026.json",
        ROOT / "case-3-3192-2026" / "portfolio-case-macheret-3-3192-2026-v4-ro.html",
        ROOT / "case-3-3192-2026" / "traducere-integrala-STI-MAI-8-6-1-M-562-26-RO.md",
        ROOT / "apostille_7H2Q3790FZEI5_2013073926618.pdf",
    ]

    if args.verify:
        if not out_path.exists():
            print(f"Error: {out_path} does not exist.")
            sys.exit(1)
        with open(out_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        # Verify schema keys
        for key in ["timestamp", "protocol", "nodes", "edges"]:
            if key not in data:
                print(f"Error: Missing key '{key}' in PROVENANCE_GRAPH.json")
                sys.exit(1)

        node_paths = {node["path"] for node in data["nodes"]}

        # Verify nodes and files
        for node in data["nodes"]:
            rel_path = node["path"]
            fpath = ROOT / rel_path
            if not fpath.exists():
                print(f"Error: File missing for node {rel_path}")
                sys.exit(1)
            if node.get("status") != "VERIFIED":
                print(
                    f"Error: Node {rel_path} status is not VERIFIED ({node.get('status')})"
                )
                sys.exit(1)
            current_sha = compute_sha256(fpath)
            if current_sha != node.get("sha256"):
                print(f"Error: SHA-256 mismatch for {rel_path}")
                sys.exit(1)
            current_size = fpath.stat().st_size
            if current_size != node.get("size_bytes"):
                print(f"Error: Size mismatch for {rel_path}")
                sys.exit(1)

        # Verify edges integrity
        for edge in data["edges"]:
            src = edge.get("source")
            tgt = edge.get("target")
            if src not in node_paths:
                print(f"Error: Edge source '{src}' not found in nodes")
                sys.exit(1)
            if tgt not in node_paths:
                print(f"Error: Edge target '{tgt}' not found in nodes")
                sys.exit(1)

        print("PROVENANCE_GRAPH verification passed successfully.")
        sys.exit(0)

    # Generation mode
    nodes = []
    missing_found = False

    for fpath in key_files:
        rel_path = fpath.relative_to(ROOT).as_posix()
        if fpath.exists():
            h = compute_sha256(fpath)
            nodes.append(
                {
                    "path": rel_path,
                    "sha256": h,
                    "size_bytes": fpath.stat().st_size,
                    "status": "VERIFIED",
                }
            )
        else:
            missing_found = True
            nodes.append(
                {"path": rel_path, "sha256": None, "size_bytes": 0, "status": "MISSING"}
            )

    node_paths = {node["path"] for node in nodes}
    for edge in edges:
        if edge["source"] not in node_paths or edge["target"] not in node_paths:
            print(f"Error: Edge references missing node: {edge}")
            sys.exit(1)

    graph = {
        "timestamp": datetime.now(UTC).isoformat(),
        "protocol": "TI-ULA Universal Agent v5.1",
        "nodes": nodes,
        "edges": edges,
    }

    with open(out_path, "w", encoding="utf-8", newline="\n") as out:
        json.dump(graph, out, indent=2, ensure_ascii=False)
        out.write("\n")

    print(f"Provenance graph successfully generated at {out_path}")
    if missing_found:
        print("Warning: Some key files were missing.")
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()
