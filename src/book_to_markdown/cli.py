from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .converter import build_zip_archive, convert_bytes, unique_markdown_names


def _collect_inputs(paths: list[str]) -> list[Path]:
    found: list[Path] = []
    for raw in paths:
        p = Path(raw)
        if p.is_dir():
            for child in sorted(p.iterdir()):
                if child.is_file() and child.suffix.lower() in {".pdf", ".epub"}:
                    found.append(child)
        elif p.is_file():
            found.append(p)
        else:
            raise FileNotFoundError(f"Input not found: {raw}")
    return found


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Convert PDF and EPUB books to Markdown")
    parser.add_argument("inputs", nargs="+", help="PDF/EPUB files or directories containing them")
    parser.add_argument("-o", "--output", default="output_md", help="Output directory (default: output_md)")
    parser.add_argument("--zip", dest="zip_path", default=None, help="Optional path to write a combined .zip archive")
    args = parser.parse_args(argv)

    files = _collect_inputs(args.inputs)
    if not files:
        print("No .pdf or .epub files found.", file=sys.stderr)
        return 1

    out_dir = Path(args.output)
    out_dir.mkdir(parents=True, exist_ok=True)
    name_map = unique_markdown_names([f.name for f in files])
    converted: dict[str, str] = {}

    for src in files:
        result = convert_bytes(src.name, src.read_bytes())
        converted[src.name] = result.markdown
        dest = out_dir / name_map[src.name]
        dest.write_text(result.markdown, encoding="utf-8")
        print(f"OK: {src.name} -> {dest} ({result.section_count} section(s))")
        for warn in result.warnings:
            print(f"  WARN: {warn}", file=sys.stderr)

    if args.zip_path:
        zip_dest = Path(args.zip_path)
        zip_dest.parent.mkdir(parents=True, exist_ok=True)
        zip_dest.write_bytes(build_zip_archive(converted))
        print(f"ZIP: {zip_dest}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
