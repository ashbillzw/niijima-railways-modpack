"""Independent static contact and coplanarity check for the SS001 study meshes.

Examples from src/
    python -B contact.py
    python -B contact.py 03 --parts body costume
    python -B contact.py 03 --ignore-face-thickness 0 --large-area .015
    python -B contact.py --self-test

This operates on the authored boxes, including actual pivots and rotations. Areas
are square model units. Joints that merely touch are connected. This is an OBB
diagnostic, not an animation collision test or a measurement of UV alpha masks.
"""
import argparse
import json
import math
import re
from collections import Counter, defaultdict

import core

UNIT = ((1, 0, 0), (0, 1, 0), (0, 0, 1))
SIDES = (('west', 'east'), ('down', 'up'), ('north', 'south'))
PAINT = r'(?i)(^head$|face|eye|expression|pupil|brow|iris|lash|mouth|lip|nose|cheek|smile|blush|paint)'
E = 1e-11


def dot(a, b):
    return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]


def delta(a, b):
    return a[0]-b[0], a[1]-b[1], a[2]-b[2]


def cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])


def advance(c, v, t):
    return c[0]+t*v[0], c[1]+t*v[1], c[2]+t*v[2]


def magnitude(a):
    return math.sqrt(dot(a, a))


class Solid:
    """World-space support axes of one authored cuboid."""

    def __init__(self, idx, raw, alpha):
        self.i, self.bone, self.tex = idx, raw['bone'], raw['f']
        self.c = core.world(raw['c'], raw['p'], raw['r'])
        self.a = tuple(core.rotate(u, raw['r']) for u in UNIT)
        self.h = tuple(.5*d for d in raw['s'])
        ext = tuple(self.radius(u) for u in UNIT)
        self.low = tuple(c-s for c, s in zip(self.c, ext))
        self.high = tuple(c+s for c, s in zip(self.c, ext))
        self.opaque = all(alpha[k][0] == 255 for k in self.tex.values())

    def radius(self, u):
        return sum(s*abs(dot(v, u)) for s, v in zip(self.h, self.a))

    def contains(self, p, margin=2e-5):
        if any(p[k] <= self.low[k]+margin or p[k] >= self.high[k]-margin for k in range(3)):
            return False
        d = delta(p, self.c)
        return all(abs(dot(v, d)) < h-margin for v, h in zip(self.a, self.h))


def separating_gap(a, b):
    """Signed separating-axis gap. A positive result means disjoint boxes.
    For separated boxes it is a lower bound, not Euclidean clearance.
    """
    d = delta(b.c, a.c)
    candidates = [*a.a, *b.a]
    for av in a.a:
        for bv in b.a:
            t = cross(av, bv)
            mag = magnitude(t)
            if mag > E:
                candidates.append(tuple(k/mag for k in t))
    return max(abs(dot(d, t))-a.radius(t)-b.radius(t) for t in candidates)


def same_solid(a, b, eps=1e-5):
    if magnitude(delta(a.c, b.c)) > eps:
        return False
    return all(any(abs(1-abs(dot(av, bv))) < 1e-10 and abs(ah-bh) < eps
                   for bv, bh in zip(b.a, b.h)) for av, ah in zip(a.a, a.h))


def broad_phase(shapes, eps):
    """Sweep the vertical axis and reject nonoverlapping projected boxes."""
    live = []
    for current in sorted(shapes, key=lambda s: s.low[1]):
        live = [a for a in live if a.high[1]+eps >= current.low[1]]
        for a in live:
            if (a.high[0]+eps < current.low[0] or current.high[0]+eps < a.low[0] or
                    a.high[2]+eps < current.low[2] or current.high[2]+eps < a.low[2]):
                continue
            yield (a, current) if a.i < current.i else (current, a)
        live.append(current)


def clip(poly, axis, hi, sign):
    """Clip a convex 2D polygon against sign * component <= hi."""
    if not poly:
        return []
    out = []
    p = poly[-1]
    f = sign*p[axis]-hi
    for q in poly:
        g = sign*q[axis]-hi
        if (f <= 0) != (g <= 0):
            t = f/(f-g)
            out.append((p[0]+t*(q[0]-p[0]), p[1]+t*(q[1]-p[1])))
        if g <= 0:
            out.append(q)
        p, f = q, g
    return out


def plane_overlaps(a, b, eps):
    """Find equal-facing coplanar rectangles and intersect in the first plane."""
    for j, u in enumerate(a.a):
        p, q = (j+1)%3, (j+2)%3
        for k, v in enumerate(b.a):
            nv = dot(u, v)
            if abs(nv) < 1-1e-10:
                continue
            for sign in (-1, 1):
                reverse = -sign if nv < 0 else sign
                c = advance(a.c, u, sign*a.h[j])
                d = delta(advance(b.c, v, reverse*b.h[k]), c)
                plane_delta = abs(dot(d, u))
                if plane_delta > eps:
                    continue
                quad = []
                for su, sv in ((-1,-1), (1,-1), (1,1), (-1,1)):
                    offset = d
                    for dim, s in (((k+1)%3, su), ((k+2)%3, sv)):
                        offset = advance(offset, b.a[dim], s*b.h[dim])
                    if abs(dot(offset, u)) > eps:
                        break
                    quad.append((dot(offset, a.a[p]), dot(offset, a.a[q])))
                if len(quad) < 4:
                    continue
                for dim, half in ((0, a.h[p]), (1, a.h[q])):
                    for side in (-1, 1):
                        quad = clip(quad, dim, half, side)
                if len(quad) < 3:
                    continue
                area = .5*abs(sum(s[0]*t[1]-s[1]*t[0] for s, t in zip(quad, quad[1:]+quad[:1])))
                if area <= 1e-6:
                    continue
                points = [advance(advance(c, a.a[p], x), a.a[q], y) for x, y in quad]
                norm = tuple(sign*e for e in u)
                yield (SIDES[j][int(sign>0)], SIDES[k][int(reverse>0)], area,
                       points, norm, plane_delta)


def sample_cover(shapes, pair, points, normal):
    """Heuristic only. Never mark alpha-bearing occluders as definitely solid."""
    c = tuple(sum(p[k] for p in points)/len(points) for k in range(3))
    samples = [c]+[advance(c, delta(p, c), .82) for p in points]
    samples = [advance(p, normal, .00035) for p in samples]
    bounds = [(min(p[k] for p in samples), max(p[k] for p in samples)) for k in range(3)]
    remaining = samples[:]
    for s in shapes:
        if not remaining:
            break
        if s.i in pair or not s.opaque:
            continue
        if any(s.high[k] < lo or s.low[k] > hi for k, (lo, hi) in enumerate(bounds)):
            continue
        remaining = [p for p in remaining if not s.contains(p)]
    return len(remaining), len(samples)


def groups(active, edges, shapes):
    adjacent = defaultdict(set)
    for i, j in edges:
        if i in active and j in active:
            adjacent[i].add(j)
            adjacent[j].add(i)
    todo, result = set(active), []
    while todo:
        first = min(todo)
        todo.remove(first)
        group, stack = {first}, [first]
        while stack:
            current = stack.pop()
            add = adjacent[current].intersection(todo)
            stack.extend(add)
            group.update(add)
            todo.difference_update(add)
        result.append({'count': len(group), 'indices': sorted(group),
                       'bones': dict(Counter(shapes[i].bone for i in sorted(group))),
                       'sample_center': shapes[first].c})
    return sorted(result, key=lambda g: -g['count'])


def inspect(model, ignore_face_thickness=.03, face_pattern=PAINT, contact_eps=.00001,
            plane_eps=.00010, large_area=.02):
    """Return machine-readable findings. All indexes are zero-based build order."""
    alpha = {k:(min(t[2][3::4]), max(t[2][3::4])) for k, t in model.tiles.items()}
    shapes = [Solid(i, b, alpha) for i, b in enumerate(model.boxes)]
    paint = re.compile(face_pattern)
    def is_head(item):
        name = item.bone
        while name:
            if name == 'Head':
                return True
            name = model.bones[name]['parent']
        return False
    ignored = [s.i for s in shapes
               if min(s.h)*2 <= ignore_face_thickness+E and is_head(s) and paint.search(s.bone)]
    all_ids = set(range(len(shapes)))
    eps = max(contact_eps, plane_eps)
    edges, duplicates, planes = [], [], []
    pair_count = 0
    for a, b in broad_phase(shapes, eps):
        pair_count += 1
        gap = separating_gap(a, b)
        if gap > eps:
            continue
        if gap <= contact_eps:
            edges.append((a.i, b.i))
        if same_solid(a, b):
            duplicates.append({'indices':(a.i,b.i), 'bones':(a.bone,b.bone),
                               'same_texture': a.tex == b.tex, 'center':a.c})
        for fa, fb, area, points, normal, distance in plane_overlaps(a, b, plane_eps):
            ua, ub = a.tex[fa], b.tex[fb]
            empty = alpha[ua][1] == 0 or alpha[ub][1] == 0
            differing = model.tiles[ua] != model.tiles[ub]
            visible, total = sample_cover(shapes, (a.i,b.i), points, normal)
            planes.append({'indices':(a.i,b.i), 'bones':(a.bone,b.bone), 'faces':(fa,fb),
                           'area':round(area, 7), 'large':area >= large_area,
                           'plane_delta':round(distance, 8), 'tiles':(ua,ub),
                           'different_tiles':differing, 'empty_face':empty,
                           'uncovered_samples': visible, 'samples':total,
                           'candidate':not empty and visible > 0})
    planes.sort(key=lambda p:(not p['candidate'], not p['large'], not p['different_tiles'], -p['area']))
    components = groups(all_ids.difference(ignored), edges, shapes)
    all_components = groups(all_ids, edges, shapes)
    return {
        'version':model.v, 'count':len(shapes), 'broad_phase_pairs':pair_count,
        'touching_pairs':len(edges), 'contact_tolerance':contact_eps,
        'plane_tolerance':plane_eps, 'large_area':large_area,
        'ignored_face_max_thickness':ignore_face_thickness, 'ignored_for_connectivity':ignored,
        'component_count_including_paint':len(all_components),
        'islands_including_paint':all_components[1:],
        'components':components, 'duplicates':duplicates, 'coplanar':planes,
        'large_candidates':sum(p['large'] and p['candidate'] for p in planes),
        'interpretation':('Connectivity is geometric only. Paint exclusions apply only to connectivity. '
                          'Coplanar areas are unmasked upper bounds. Coverage samples are heuristic. '
                          'Transparent textures, occlusion and matching tiles can hide a candidate.')
    }


def self_test():
    m = core.Model(2)
    m.box('Body',(0,0,0),(2,2,2),'#cc1000')
    m.box('Body',(0,0,0),(2,2,2),'#cc1000',rot=(0,90,0))
    m.box('Body',(2,0,0),(2,2,2),'#222222')  # edge contact, not a shared outward plane
    m.box('Body',(5,0,0),(2,2,2),'#222222')
    m.box('Body',(5,0,0),(2,2,2),'#333333',rot=(0,0,45))
    m.bone('EyePaint','Head',(0,0,0))
    m.box('EyePaint',(0,0,9),(2,2,.03),'#ffffff')
    report = inspect(m)
    assert len(report['duplicates']) == 1
    assert [g['count'] for g in report['components']] == [3,2]
    assert report['component_count_including_paint'] == 3
    assert report['ignored_for_connectivity'] == [5]
    assert len(report['coplanar']) == 8
    assert sum(p['different_tiles'] for p in report['coplanar']) == 2
    assert abs(sum(p['area'] for p in report['coplanar'] if p['different_tiles']) -
               16*(math.sqrt(2)-1)) < 1e-6
    r = inspect(m,ignore_face_thickness=0)
    assert len(r['components']) == 3 and r['ignored_for_connectivity'] == []
    u = core.Model(2)
    u.box('Body',(0,0,0),(1,1,1),'#ffffff')
    u.box('Body',(0,3,0),(1,1,1),'#222222',pivot=(0,1.5,0),rot=(180,0,0))
    assert len(inspect(u)['duplicates']) == 1
    print('Contact self-test passed.')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('versions', nargs='*', type=int, default=None)
    p.add_argument('--parts', nargs='+', choices=['body', 'costume', 'head'], default=None)
    p.add_argument('--ignore-face-thickness', type=float, default=.03,
                   help='maximum thickness excluded from connectivity; 0 disables')
    p.add_argument('--face-pattern', default=PAINT, help='regex applied to the names of Head descendants')
    p.add_argument('--contact-eps', type=float, default=.00001)
    p.add_argument('--plane-eps', type=float, default=.00010)
    p.add_argument('--large-area', type=float, default=.02)
    p.add_argument('--limit', type=int, default=12, help='console limit only')
    p.add_argument('--self-test', action='store_true')
    args = p.parse_args()
    if args.self_test:
        self_test()
        return
    if not all(v == 3 for v in args.versions):
        p.error('only 03 is available')
    for threshold in (args.ignore_face_thickness,args.contact_eps,args.plane_eps,args.large_area):
        if threshold < 0 or not math.isfinite(threshold):
            p.error('thresholds must be finite and nonnegative')
    check = core.ROOT/'check'
    check.mkdir(parents=True,exist_ok=True)
    for version in args.versions or [3]:
        model = core.build(version,args.parts) if args.parts else core.build(version)
        r = inspect(model, args.ignore_face_thickness, args.face_pattern,
                    args.contact_eps, args.plane_eps, args.large_area)
        suffix = ('-'+ '-'.join(args.parts)) if args.parts else ''
        path = check/f'contact{version:02}{suffix}.json'
        path.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print(f"SS001-{version:02} | {r['count']} boxes | {len(r['components'])} components "
              f"[{len(r['ignored_for_connectivity'])} face sheets excluded] | "
              f"{len(r['duplicates'])} duplicates | {len(r['coplanar'])} shared planes, "
              f"{r['large_candidates']} large exposed candidates")
        for g in r['components'][1:args.limit+1]:
            print('  ISLAND',g['count'],g['bones'],'IDs',g['indices'][:8],'near',g['sample_center'])
        for d in r['duplicates'][:args.limit]:
            print('  DUPLICATE', d['indices'], d['bones'], d['center'])
        for item in [s for s in r['coplanar'] if s['candidate']][:args.limit]:
            print('  PLANES',item['indices'],item['bones'],item['faces'],
                  'area',item['area'],'different' if item['different_tiles'] else 'matching')
        print('  Report:',path)


if __name__ == '__main__':
    main()
