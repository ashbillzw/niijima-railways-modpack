"""Read a single yukiperf batch. Optional offline BlueMap 5.3 top-down overlay for create-cn."""
import argparse
import base64
import csv
import gzip
import json
from collections import defaultdict
from pathlib import Path
from urllib.request import urlopen


def read(path):
    with gzip.open(path, "rt", encoding="utf-8") as f:
        data = json.load(f)
    if data.get("schema") != 1:
        raise ValueError(f"unsupported schema in {path}")
    return data


def table(path, rows):
    if not rows:
        return
    keys = dict.fromkeys(k for row in rows for k in row)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        out = csv.DictWriter(f, fieldnames=keys)
        out.writeheader()
        for row in rows:
            out.writerow({k: json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else
                          "'" + v if isinstance(v, str) and v.startswith(("=", "+", "-", "@")) else v
                          for k, v in row.items()})


def analyze(folder, out):
    files = sorted(folder.glob("round-*.json.gz"), key=lambda p: int(p.name.split("-")[1].split(".")[0]))
    if not files:
        files = [folder / "history.json.gz"]
    history, detail, locations = {}, defaultdict(list), defaultdict(list)
    seen = set()
    rounds = None
    for path in files:
        data = read(path)
        for w in data["history"]:
            history[tuple(w.items())] = w
        if not data["rounds"]:
            continue
        snap = data["snapshot"]
        report, r = snap["report"], data["round"]
        if rounds is None:
            rounds = data["rounds"]
        if (rounds != data["rounds"] or report["reportId"] in seen or not 1 <= r <= rounds
                or path.name != f"round-{r}.json.gz"):
            raise ValueError(f"inconsistent batch: {path}")
        seen.add(report["reportId"])
        head = {"round": r, "reportId": report["reportId"], "generatedAtEpochMillis": report["generatedAtEpochMillis"]}
        detail["rounds"].append({**head, "requestedRounds": rounds, "requestedSeconds": data["requestedSeconds"],
                                 "sourceVersion": data["sourceVersion"], **report["sampling"],
                                 **{k: v for k, v in report.items() if not isinstance(v, (list, dict))}})
        for kind in ("chunks", "tickables", "owners", "loaderSources"):
            for item in report[kind]:
                row = {**head, **item}
                row.update(row.pop("metric", {}))
                detail[kind].append(row)
                if kind == "chunks":
                    locations[item["dimension"], item["chunkX"], item["chunkZ"]].append(row)
        index = snap["hotspots"]
        for entry in index["entries"]:
            ticks = max(1, index["tickCount"] - entry["measurementStartTick"] + 1) if index["tickCount"] else 0
            detail["hotspots"].append({**head, **entry, "chunkX": entry["x"] // 16, "chunkZ": entry["z"] // 16,
                                       "measuredTicks": ticks,
                                       "estimatedMspt": entry["samples"] * index["nanosPerSample"] / (1e6*ticks) if ticks else None,
                                       "tickCount": index["tickCount"], "nanosPerSample": index["nanosPerSample"]})
    if rounds and len(files) != rounds:
        print(f"Partial batch: {len(files)}/{rounds} rounds available")
    summary = []
    for (dim, x, z), rows in locations.items():
        summary.append(dict(dimension=dim, chunkX=x, chunkZ=z, blockX=x*16+8, blockZ=z*16+8,
                            hits=len(rows), available=len(files), observedRounds=[v["round"] for v in rows],
                            meanWhenListed=sum(v["mspt"] for v in rows)/len(rows),
                            peak=max(v["max"] for v in rows), samples=sum(v["samples"] for v in rows)))
    summary.sort(key=lambda x: (-x["hits"], -x["meanWhenListed"]))
    out.mkdir(exist_ok=True, parents=True)
    for name, rows in detail.items():
        table(out / (name + ".csv"), rows)
    table(out / "summary.csv", summary)
    table(out / "history.csv", sorted(history.values(), key=lambda w: w["endMillis"]))
    return summary

def draw(rows, out, cache, fetch):
    rows = [v for v in rows if v["dimension"] == "minecraft:overworld"]
    if not rows:
        return
    # BlueMap 5.3 LOD 2: 500x500 colour texels, an extra seam, then the height plane.
    span = 2500
    xs = [v["blockX"] // span for v in rows]
    zs = [v["blockZ"] // span for v in rows]
    left, top = min(-2, min(xs)), min(-2, min(zs))
    right, bottom = max(1, max(xs)), max(1, max(zs))
    w, h = span*(right-left+1), span*(bottom-top+1)
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{left*span} {top*span} {w} {h}">',
             f'<rect x="{left*span}" y="{top*span}" width="{w}" height="{h}" fill="#111e2c"/>']
    tiles = {(x, z) for x in range(-2, 2) for z in range(-2, 2)} | set(zip(xs, zs))
    for x, z in sorted(tiles):
        tile = cache / f"tile2_{x}_{z}.png"
        if not tile.exists() and fetch:
            cache.mkdir(exist_ok=True, parents=True)
            def coord(n):
                return ("-" if n < 0 else "") + "/".join(str(abs(n)))
            url = "https://mc1.ashbill.com:25572/bluemap/web/maps/create_cn_world/tiles/2/"
            with urlopen(url + f"x{coord(x)}/z{coord(z)}.png", timeout=20) as response:
                tile.write_bytes(response.read())
        png = tile.read_bytes()
        if png[:8] != b"\x89PNG\r\n\x1a\n" or png[16:24] != b"\x00\x00\x01\xf5\x00\x00\x03\xea":
            raise ValueError(f"unexpected BlueMap tile: {tile}")
        uri = base64.b64encode(png).decode()
        parts.append(f'<svg x="{x*span}" y="{z*span}" width="{span}" height="{span}" overflow="hidden">'
                     f'<image width="2505" height="5010" href="data:image/png;base64,{uri}"/></svg>')
    pins = []
    for v in reversed(rows):
        x, z = v["blockX"], v["blockZ"]
        c = "#e73138" if v["hits"] == v["available"] else "#ffb12b" if v["hits"] > 1 else "#3988ce"
        title = (f'[{v["chunkX"]}, {v["chunkZ"]}] · {v["hits"]}/{v["available"]} · '
                 f'{v["meanWhenListed"]:.3f} ms/t · {v["samples"]}')
        parts.append(f'<circle cx="{x}" cy="{z}" r="38" fill="{c}" opacity=".30" pointer-events="none"/>')
        pins.append(f'<rect x="{v["blockX"]-8}" y="{v["blockZ"]-8}" width="16" height="16" '
                     f'fill="{c}" stroke="white" stroke-width="1"><title>{title}</title></rect>')
    (out / "bluemap.svg").write_text("\n".join(parts + pins + ["</svg>"]), encoding="utf-8")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("batch", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--tiles", type=Path, help="create-cn BlueMap tile cache for SVG")
    p.add_argument("--fetch", action="store_true", help="fetch missing create-cn tiles")
    args = p.parse_args()
    if args.fetch and not args.tiles:
        p.error("--fetch needs --tiles")
    summary = analyze(args.batch, args.output)
    if args.tiles:
        draw(summary, args.output, args.tiles, args.fetch)
