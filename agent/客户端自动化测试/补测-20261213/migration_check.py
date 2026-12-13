"""Read-only checks for M07. Compare copies before either instance enters a game."""
import argparse
import hashlib
from pathlib import Path

MAP = "local/ftbchunks/data"
BLUEPRINTS = "schematics"


def files(root, folder):
    base = root / folder
    return {p.relative_to(base).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in base.rglob("*") if p.is_file()}


def options(file):
    values = {}
    for line in file.read_text(encoding="utf-8-sig").splitlines():
        name, sep, value = line.partition(":")
        if sep and name:
            values[name] = value
    return values


def compare(label, expected, actual):
    errors = [f"{label}/{key}" for key in sorted(expected.keys() | actual.keys())
              if expected.get(key) != actual.get(key)]
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("unchanged", "schematics", "all"))
    for name in ("source", "before", "after"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--defaults", type=Path, help="options default file for the source version")
    args = parser.parse_args()
    roots = [args.source, args.before, args.after]
    if len({p.resolve() for p in roots}) != 3 or not all(p.is_dir() for p in roots):
        parser.error("Use separate game directories for source, untouched baseline and target")
    old, base, current = [files(p, BLUEPRINTS) for p in roots]
    if args.mode != "unchanged":
        if not (old.keys() - base.keys() and base.keys() - old.keys()
                and any(old[k] != base[k] for k in old.keys() & base.keys())
                and any("/" in k for k in old)):
            parser.error("Need distinct overlapping, source-only, target-only and nested schematics")
    expected = base if args.mode == "unchanged" else base | old
    errors = compare(BLUEPRINTS, expected, current)

    target_options = args.after / "options.txt"
    baseline_options = args.before / "options.txt"
    if args.mode == "all":
        if args.defaults is None:
            parser.error("Supply --defaults for the source version")
        default = options(args.defaults)
        source = options(args.source / "options.txt")
        expected = options(baseline_options)
        shared = (source.keys() & default.keys() & expected.keys()) - {"version"}
        changed = {k for k in shared if source[k] != default[k] and source[k] != expected[k]}
        if not changed or not any(source[k] == default[k] != expected[k] for k in shared):
            parser.error("Need both a changed setting and a default changed by the new pack")
        expected.update({k: source[k] for k in changed})
        errors += compare("options.txt", expected, options(target_options))
    elif baseline_options.read_bytes() != target_options.read_bytes():
        errors.append("options.txt")

    old_map, base_map, current_map = [files(p, MAP) for p in roots]
    if args.mode == "all":
        pins = {k for k in old_map if k.endswith("/waypoints.json")}
        regions = {k for k in old_map if k.endswith(".zip")}
        if not any(k in base_map and old_map[k] != base_map[k] for k in pins):
            parser.error("Need conflicting waypoints for the same world and dimension")
        if not (regions & base_map.keys() and regions - base_map.keys()):
            parser.error("Need overlapping and remote source-only regions")
        for key in pins:
            if current_map.get(key) != old_map[key]:
                errors.append(f"{MAP}/{key}")
        for key in (regions | {k for k in base_map if k.endswith(".zip")}) - current_map.keys():
            errors.append(f"missing region {key}")
    else:
        errors += compare(MAP, base_map, current_map)
    if errors:
        raise SystemExit("\n".join(errors))
    print("File checks passed. Confirm map cells, waypoints, menus and blueprint placement in game.")


if __name__ == "__main__":
    main()
