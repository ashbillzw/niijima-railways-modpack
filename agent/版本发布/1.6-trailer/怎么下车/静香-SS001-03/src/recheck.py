"""Read SS001 GLBs independently and recover renderer scenes, with optional source checks.

    python src/recheck.py 3 --compare --out check/glbproof
    python src/recheck.py --expect check/glbproof/report.json

No exporter imports or model generation. Validation is intentionally limited to
static SS001 meshes (translated nodes, indexed triangle pairs, one masked atlas).
All output is optional. A mismatch exits nonzero without changing model files.
"""
import argparse
import hashlib
import json
import math
import struct
import sys
import zlib
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UNIT = .7 / 16
INSET = .002
F32, USHORT = 5126, 5123
CHUNK = struct.Struct("<I4s")


class Invalid(ValueError):
    pass


def require(ok, why):
    if not ok:
        raise Invalid(why)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def delta(a, b):
    require(len(a) == len(b), "vector length mismatch")
    return max(abs(x - y) for x, y in zip(a, b))


def sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def length(a):
    return math.sqrt(dot(a, a))


def cross(a, b):
    x, y, z = a
    u, v, w = b
    return y*w - z*v, z*u - x*w, x*v - y*u


def item(seq, i, label):
    require(type(i) is int and 0 <= i < len(seq), f"{label} index {i!r} out of bounds")
    return seq[i]


def parse_glb(blob):
    magic, version, total = struct.unpack_from("<4sII", blob)
    require(magic == b"glTF" and version == 2 and total == len(blob), "bad GLB header")
    chunks = []
    offset = 12
    for expected in (b"JSON", b"BIN\0"):
        size, kind = CHUNK.unpack_from(blob, offset)
        offset += CHUNK.size
        require(kind == expected and size % 4 == 0 and offset + size <= total,
                f"invalid {expected!r} chunk")
        chunks.append(blob[offset:offset+size])
        offset += size
    require(offset == total, "unexpected data following BIN")
    obj = json.loads(chunks[0])
    require(obj["asset"]["version"] == "2.0", "expected glTF 2.0")
    require(not any(obj.get(key) for key in ("animations", "skins", "extensionsRequired")),
            "unexpected animated, skinned or extended file")
    require(len(obj["buffers"]) == 1 and "uri" not in obj["buffers"][0], "expected one BIN")
    size = obj["buffers"][0]["byteLength"]
    buf = chunks[1]
    require(0 <= len(buf) - size <= 3 and not any(buf[size:]), "bad BIN length or padding")
    return obj, memoryview(buf)[:size]


def png_size(data):
    """Check the embedded PNG as bytes. Do not re-encode artwork or assume a path."""
    require(data[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG")
    i = 8
    packed = bytearray()
    size = None
    while i < len(data):
        n, name = struct.unpack_from(">I4s", data, i)
        end = i + 8 + n
        require(end + 4 <= len(data), "truncated PNG")
        expected, = struct.unpack_from(">I", data, end)
        require(zlib.crc32(data[i+4:end]) == expected, f"PNG {name!r} CRC mismatch")
        payload = data[i+8:end]
        if name == b"IHDR":
            require(i == 8 and not size, "invalid PNG header placement")
            w, h, bits, mode, compression, filters, interlace = struct.unpack(">IIBBBBB", payload)
            require((bits, mode, compression, filters, interlace) == (8, 6, 0, 0, 0),
                    "expected noninterlaced RGBA8")
            require(0 < w <= 4096 and 0 < h <= 4096, "invalid SS001 atlas extent")
            size = (w, h)
        elif name == b"IDAT":
            packed.extend(payload)
        elif name == b"IEND":
            require(n == 0 and end + 4 == len(data), "invalid PNG terminator")
            break
        i = end + 4
    else:
        raise Invalid("missing IEND")
    require(size is not None, "missing IHDR")
    stride = size[0]*4+1
    count = stride*size[1]
    inflate = zlib.decompressobj()
    raw = inflate.decompress(packed, count+1)
    require(len(raw) == count and inflate.eof and not inflate.unused_data,
            "invalid PNG scanline data")
    require(max(raw[::stride]) <= 4, "unknown PNG filter")
    return size


class Reader:
    def __init__(self, data):
        self.g, self.bin = parse_glb(data)
        self.report = dict(glb_sha256=sha(data), unit=UNIT, quads=0, vertices=0, triangles=0,
                           max_normal_length_error=0., max_winding_error_deg=0.,
                           max_uv_inset_error_px=0., max_closure_error=0.)
        self.visited = set()
        self.meshes = set()
        self.names = set()
        self.quads = []
        self.atlas = self.material()
        self.dims = png_size(self.atlas)
        self.report.update(texture_sha256=sha(self.atlas), texture_size=list(self.dims))

    def view(self, index):
        view = item(self.g["bufferViews"], index, "bufferView")
        start, size = view.get("byteOffset", 0), view["byteLength"]
        require(view["buffer"] == 0 and start >= 0 and size > 0 and start+size <= len(self.bin),
                f"bufferView {index} outside BIN")
        return view, self.bin[start:start+size]

    def material(self):
        g = self.g
        require(all(len(g[key]) == 1 for key in ("materials", "textures", "images", "samplers")),
                "expected one material, texture, image and sampler")
        material = g["materials"][0]
        require(material.get("alphaMode") == "MASK" and material.get("alphaCutoff", .5) == .5
                and not material.get("doubleSided", False), "mask or culling mismatch")
        require(material.get("emissiveFactor",[0]*3) == [0]*3 and not material.get("extensions")
                and not any(k in material for k in ("emissiveTexture","normalTexture","occlusionTexture")),
                "unexpected emission or additional material maps")
        pbr = material["pbrMetallicRoughness"]
        require("metallicRoughnessTexture" not in pbr and not pbr.get("extensions"),
                "unexpected PBR texture or shader extension")
        tex = pbr["baseColorTexture"]
        require(tex["index"] == 0 and tex.get("texCoord", 0) == 0 and not tex.get("extensions"),
                "invalid base color mapping")
        require(pbr.get("baseColorFactor", [1]*4) == [1]*4 and pbr.get("metallicFactor", 1) == 0
                and abs(pbr.get("roughnessFactor", 1)-.92) < 1.e-6, "unexpected PBR parameters")
        tx = g["textures"][0]
        require(tx.get("sampler") == 0 and tx["source"] == 0, "texture does not point to atlas")
        sampler = g["samplers"][0]
        require(all(sampler.get(k) == 9728 for k in ("magFilter", "minFilter"))
                and all(sampler.get(k) == 33071 for k in ("wrapS", "wrapT")),
                "expected nearest filtering and clamp-to-edge")
        image = g["images"][0]
        require(image["mimeType"] == "image/png" and "uri" not in image, "atlas not embedded")
        meta, raw = self.view(image["bufferView"])
        require("byteStride" not in meta, "interleaved PNG")
        return bytes(raw)

    def unpack(self, index, kind):
        a = item(self.g["accessors"], index, "accessor")
        dim = {"POSITION":3, "NORMAL":3, "TEXCOORD_0":2, "indices":1}[kind]
        t = a["componentType"]
        require(a["type"] == {1:"SCALAR", 2:"VEC2", 3:"VEC3"}[dim]
                and not a.get("normalized") and "sparse" not in a, f"wrong {kind} accessor")
        require(t in (5121, USHORT, 5125) if dim == 1 else t == F32, f"wrong {kind} component")
        value = struct.Struct("<" + str(dim) + {5121:"B", USHORT:"H", 5125:"I", F32:"f"}[t])
        meta, raw = self.view(a["bufferView"])
        start, count = a.get("byteOffset", 0), a["count"]
        stride = meta.get("byteStride", value.size)
        size = value.size//dim
        require((meta.get("byteOffset", 0)+start) % size == 0 and stride % size == 0
                and start >= 0 and count > 0 and value.size <= stride <= 252
                and start + stride*(count-1) + value.size <= len(raw), f"bad {kind} bounds")
        require(meta.get("target", 34963 if dim==1 else 34962) == (34963 if dim==1 else 34962),
                f"bad {kind} target")
        values = [value.unpack_from(raw, start+i*stride) for i in range(count)]
        if dim == 1:
            return [v[0] for v in values]
        require(all(math.isfinite(x) for v in values for x in v), f"non-finite {kind}")
        if kind == "POSITION":
            for key, fn in (("min", min), ("max", max)):
                bounds = [fn(row[j] for row in values) for j in range(3)]
                require(delta(bounds, a[key]) < 1e-7, f"POSITION {key} mismatch")
        return values

    def face(self, ids, pos, ns, uv, tr, bone, box):
        require(len(set(ids)) == 4 and len(set(ids[:3])) == len(set(ids[3:])) == 3,
                "two indexed triangles must have four corners")
        report = self.report
        n = ns[ids[0]]
        norm_err = abs(length(n)-1)
        require(norm_err < 2.e-5 and all(delta(ns[i], n)<2.e-6 for i in ids),
                "invalid, non-flat or unnormalized normals")
        report["max_normal_length_error"] = max(report["max_normal_length_error"], norm_err)
        # glTF is right-handed. Verify both indexed triangles before converting
        # their points and normals to the renderer's opposite Z convention.
        for a, b, c in (ids[:3],ids[3:]):
            normal = cross(sub(pos[b],pos[a]), sub(pos[c],pos[a]))
            area = length(normal)
            require(area > 1e-15, "degenerate triangle")
            cosine = dot(normal,n)/(length(n)*area)
            require(cosine > .99999, f"winding or normal error ({cosine:.7g})")
            angle = math.degrees(math.acos(min(1,cosine)))
            report["max_winding_error_deg"] = max(report["max_winding_error_deg"],angle)
        corners = {}
        for i in set(ids):
            p = tuple(v*scale for v,scale in zip(uv[i],self.dims))
            xy = tuple(round(v) for v in p)
            require(all(0 <= v <= 1 for v in uv[i]) and xy not in corners, "bad UV corner")
            corners[xy] = i
        x,y = min(corners)
        x1,y1 = max(corners)
        order = [(x,y),(x1,y),(x1,y1),(x,y1)]
        require(x1>x and y1>y and set(order)==corners.keys(), "non-rectangular UV")
        indices = [corners[p] for p in order]
        diag = set(ids[:3]) & set(ids[3:])
        require(diag in ({indices[0],indices[2]}, {indices[1],indices[3]}), "not a shared diagonal")
        points = []
        for (s,t),i in zip(order,indices):
            ideal = (s+(INSET if s==x else -INSET),t+(INSET if t==y else -INSET))
            observed = (uv[i][0]*self.dims[0],uv[i][1]*self.dims[1])
            err = delta(ideal,observed)
            require(err <= max(self.dims)*6.e-8+1.e-7, "UV inset or atlas dimensions incorrect")
            report["max_uv_inset_error_px"] = max(report["max_uv_inset_error_px"],err)
            xyz = add(pos[i],tr)
            points.append((xyz[0]/UNIT,xyz[1]/UNIT,-xyz[2]/UNIT))
        mapped = (n[0],n[1],-n[2])
        a,b,c,d = points
        close = delta(add(a,c),add(b,d))
        report["max_closure_error"] = max(report["max_closure_error"],close)
        require(close < 2.e-5, "quadrilateral does not close")
        u,v = sub(b,a),sub(d,a)
        require(abs(dot(u,v)) < .002*length(u)*length(v)
                and dot(cross(u,v),mapped)>0, "nonrectangular or mirrored face")
        self.quads.append(dict(bone=bone,box=box,p=points,uv=order,n=mapped))

    def primitive(self, prim, tr, name):
        require(prim.get("mode",4) == 4 and prim["material"] == 0
                and not prim.get("extensions") and not prim.get("targets"),
                "not the expected indexed static triangle primitive")
        attrs = prim["attributes"]
        require(set(attrs) == {"POSITION","NORMAL","TEXCOORD_0"}, "unexpected attributes")
        pos = self.unpack(attrs["POSITION"], "POSITION")
        normals = self.unpack(attrs["NORMAL"], "NORMAL")
        uv = self.unpack(attrs["TEXCOORD_0"], "TEXCOORD_0")
        ids = self.unpack(prim["indices"], "indices")
        require(len(pos)==len(normals)==len(uv) and len(ids)%36==0 and len(pos)==len(ids)//6*4
                and set(ids)==set(range(len(pos))), "bad vertex count, index range or references")
        self.report["vertices"] += len(pos)
        self.report["triangles"] += len(ids)//3
        for start in range(0, len(ids), 36):
            box = len(self.quads)//6
            for j in range(start, start+36, 6):
                self.face(ids[j:j+6],pos,normals,uv,tr,name,box)
            # In SS001 every six consecutive faces form a separate cuboid.
            # Check orientation relative to the solid, not only its face normals.
            cube = self.quads[-6:]
            points = Counter(v for q in cube for v in q["p"])
            require(len(points)==8 and set(points.values())=={3}, "disconnected cuboid corners")
            center = tuple(sum(x)/8 for x in zip(*points))
            for q in cube:
                require(dot(sub(q["p"][0], center),q["n"])>0, "inward cuboid face")

    def node(self, index, parent):
        n = item(self.g["nodes"],index,"node")
        require(index not in self.visited, "repeated or cyclic node")
        self.visited.add(index)
        name = n["name"]
        require(name and name not in self.names, f"duplicate or empty node name {name!r}")
        self.names.add(name)
        require("matrix" not in n and n.get("scale",[1]*3)==[1]*3
                and n.get("rotation",[0,0,0,1])==[0,0,0,1] and "skin" not in n,
                f"{name} is not translation-only")
        offset = n.get("translation",[0]*3)
        require(len(offset)==3 and all(map(math.isfinite,offset)), "invalid node translation")
        tr = add(parent,offset)
        if "mesh" in n:
            mesh = item(self.g["meshes"],n["mesh"],"mesh")
            require(n["mesh"] not in self.meshes and mesh.get("name")==name and mesh["primitives"],
                    "reused, unnamed or empty mesh")
            self.meshes.add(n["mesh"])
            for prim in mesh["primitives"]:
                try:
                    self.primitive(prim,tr,name)
                except Invalid as e:
                    raise Invalid(f"{name}, near quad {len(self.quads)}: {e}") from e
        for child in n.get("children",[]):
            self.node(child,tr)

    def read(self):
        g = self.g
        scene = item(g["scenes"],g.get("scene",0),"scene")
        for node in scene["nodes"]:
            self.node(node,(0,0,0))
        require(self.quads and len(self.visited)==len(g["nodes"]) and len(self.meshes)==len(g["meshes"]),
                "empty scene or unreachable nodes/meshes")
        n = len(self.quads)
        bounds = [[fn(p[i] for q in self.quads for p in q["p"]) for i in range(3)]
                  for fn in (min,max)]
        self.report.update(nodes=len(self.visited),meshes=len(self.meshes),quads=n,boxes=n//6,
                           bounds=bounds)
        return dict(atlas="texture.png",quads=self.quads)


def groups(scene):
    by_bone = defaultdict(list)
    for q in scene["quads"]:
        by_bone[q["bone"]].append(q)
    return by_bone


def compare(rebuilt, atlas, source, epsilon):
    """Group by bone to accommodate GLB's per-mesh order vs. original global box order."""
    raw = source.read_bytes()
    original = json.loads(raw)
    original_tex = (source.parent/original["atlas"]).read_bytes()
    require(atlas == original_tex, f"atlas differs from {source.parent} ({sha(original_tex)})")
    left,right = groups(rebuilt),groups(original)
    require(left.keys()==right.keys(), f"part names differ: {left.keys() ^ right.keys()}")
    pmax=nmax=uvmax=0.
    for name,qs in left.items():
        qs0 = right[name]
        require(len(qs)==len(qs0), f"{name}: face count {len(qs)} != {len(qs0)}")
        for i,(q,r) in enumerate(zip(qs,qs0)):
            require(len(r["p"])==len(r["uv"])==4, f"reference face {name} {i} malformed")
            p = max(delta(a,b) for a,b in zip(q["p"],r["p"]))
            u = max(delta(a,b) for a,b in zip(q["uv"],r["uv"]))
            n = delta(q["n"],r["n"])
            require(p<=epsilon and n<=epsilon and u==0,
                    f"{name} face {i}: position {p:g}, normal {n:g}, UV {u:g}px")
            pmax,nmax,uvmax = max(pmax,p),max(nmax,n),max(uvmax,u)
    return dict(reference_sha256=sha(raw),max_position_error=pmax,max_normal_error=nmax,
                max_uv_error_px=uvmax,texture_match=True,epsilon=epsilon)


def recover(tag, model_root):
    folder = model_root/tag
    reader = Reader((folder/(tag+".glb")).read_bytes())
    scene = reader.read()
    png = reader.atlas
    require(png == (folder/"ysm"/tag/"textures"/"ss001.png").read_bytes(),
            "GLB embedded image differs from YSM texture")
    data = json.dumps(scene,allow_nan=False,separators=(",",":")).encode()
    reader.report.update(ysm_texture_match=True,scene_sha256=sha(data))
    return scene,data,png,reader.report


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("variant",nargs="*",type=int,help="SS001 variant 3 (default)")
    ap.add_argument("--models",type=Path,default=ROOT/"models",help="folder of tagged GLB and YSM exports")
    ap.add_argument("--compare",action="store_true",help="compare to authored scene/texture")
    ap.add_argument("--reference",type=Path,default=ROOT/"check",help="folder containing the 03/ reference scene")
    ap.add_argument("--epsilon",type=float,default=1.e-5,help="maximum absolute position/normal error")
    ap.add_argument("--out",type=Path,help="write recovered scenes and report here")
    ap.add_argument("--expect",type=Path,help="verify file, texture and reconstructed scene SHA256 against prior report")
    args = ap.parse_args()
    require(math.isfinite(args.epsilon) and args.epsilon>=0, "invalid epsilon")
    variants = list(dict.fromkeys(args.variant or [3]))
    require(set(variants)=={3}, "variant must be 3")
    previous = json.loads(args.expect.read_bytes()) if args.expect else None
    result,outputs = {},{}
    for v in variants:
        code = f"{v:02d}"
        tag = "shizuka_ss001_"+code
        try:
            scene,data,png,stats = recover(tag,args.models)
            if args.compare:
                stats["comparison"] = compare(scene,png,args.reference/code/"scene.json",args.epsilon)
            if previous is not None:
                for key in ("glb_sha256","texture_sha256","scene_sha256"):
                    require(stats[key]==previous[code][key], f"{key} differs from prior report")
                stats["hash_match"] = True
            result[code] = stats
            outputs[code+"/texture.png"] = png
            outputs[code+"/scene.json"] = data
        except Invalid as e:
            raise Invalid(f"{tag}: {e}") from e
    report = json.dumps(result,indent=2,allow_nan=False)
    if args.out:
        outputs["report.json"] = (report+"\n").encode()
        # Never write into the model exports or the live authoring references.
        locked = [args.models,ROOT/"models",args.reference/"03",
                  ROOT/"check"/"03",ROOT/"src"]
        for path in outputs:
            dest = (args.out/path).resolve()
            require(not any(dest.is_relative_to(p.resolve()) for p in locked),
                    f"output would overwrite project inputs: {dest}")
        for path,blob in outputs.items():
            dest = args.out/path
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(blob)
    print(report)


if __name__ == "__main__":
    try:
        main()
    except (Invalid, KeyError, ValueError, TypeError, IndexError, OSError, struct.error, zlib.error) as exc:
        sys.exit(f"RECHECK FAILED: {exc}")
