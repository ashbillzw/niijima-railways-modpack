"""Stage outfit for SS001 03 (static boxes, +Y up, front -Z).

The dress top, cuffs and shoes use separate, locally editable ornaments.  Heights
are given in model units before the exporter's final uniform scale transform.
"""
from math import asin, atan2, cos, degrees, hypot, radians, sin


def build(m, v):
    """Add the clothed silhouette, lacing, bracelets, tights and footwear."""
    if v != 3:
        raise ValueError("Expected SS001 study 03.")
    shoulder, waist, glove_tip, hand_x = 30.249, 23.45, 17.435, 6.173
    chin, shoulder_w, shoulder_d = 31.55, 4.5000, 3.125
    band_y, leg_x, elbow_t = 11.775, 2.026, .485

    skin = '#ffe1ce'
    lace, ink, navy = '#12122c', '#0e0e25', '#1b1b3b'
    seam, edge, pearl = '#303058', '#454671', '#fff9f4'
    pearlshade, blue, azure = '#c3bbbd', '#283391', '#13d0ed'
    white, white2 = '#fffaff', '#f4f0f7'
    tag = 'ss0%d_' % v
    axis = ('north', 'south', 'east', 'west')
    directions = (('Right', -1), ('Left', 1))

    def align(name, pt):
        """Keep the ribcage, sleeve centres and their pivots in the same pose."""
        x, y, z = pt
        if name in ('StageBodice', 'StageLaces'):
            x += .642
            z -= .068
        elif name == 'StageCollar':
            x += .312
        elif name.endswith(('Arm', 'Hand', 'HandLocator', 'Cuff')):
            x += .397
        elif name.endswith(('Foot', 'AnkleMotif')):
            x -= .152
        return x, y, z

    def bone(name, parent, pt):
        m.bone(name, parent, align(name, pt))
        return name

    def box(b, xyz, size, color, rot=(0, 0, 0), faces=None):
        # Slightly staggered footing. Only the actual shoe turns, about a
        # vertical axis through its heel. The two soles stay exactly at y=0.
        if b.endswith(('Foot', 'Leg', 'AnkleMotif')):
            sign = 1 if b.startswith('Left') else -1
            dz = sign*.107-(.404)
            x, y, z = xyz
            if b.endswith('Foot'):
                yaw = (-11.60)-sign*(1.036)
                ca, sa = cos(radians(yaw)), sin(radians(yaw))
                local = x-sign*leg_x
                x, z = sign*(leg_x+(.051))+local*ca+z*sa, -local*sa+z*ca
                # The Mary Jane sole and uppers only tilt about X before yaw.
                assert abs(rot[2]) < 1e-9
                rot = (rot[0], rot[1]+yaw, 0)
            xyz = (x, y, z+dz)
        m.box(b, align(b, xyz), tuple(size), color, rot=tuple(rot), faces=faces)

    def braid(b, a, d, z, width, thickness, color):
        """Rectangular strand between two points in a front or rear plane."""
        dx, dy = d[0]-a[0], d[1]-a[1]
        angle = degrees(atan2(dy, dx))
        if angle > 90:
            angle -= 180
        elif angle < -90:
            angle += 180
        box(b, ((a[0]+d[0])/2, (a[1]+d[1])/2, z),
            (hypot(dx, dy), width, thickness), color, (0, 0, angle))

    def tex(key, w, h, fn):
        return m.tex(tag+key, w, h, fn)

    def all_vertical(key):
        return {side: key for side in axis}

    def edging(base, key, mode='band'):
        """Small repeated picots. Top and bottom use an opaque backing, so a
        two-sided edge will never leave the model with gaps in the outline."""
        period, height = (8, 22)
        def pixel(x, y):
            t = x % period
            edge_y = min(y, height-1-y)
            c = base
            border = (5, 3, 2, 1, 1, 2, 3, 5)[t]
            if edge_y < border:
                return c
            if edge_y in (3, 4) and t in (3, 4):
                return c
            if edge_y <= 6:
                return ink if edge_y < 5 else lace
            if y == 7:
                return edge if mode != 'lace' else seam
            if 8 <= y <= 12:
                return '#262647' if mode == 'band' else navy
            return lace
        return tex(key, (4)*period, height, pixel)

    def pearl_pixel(x, y):
        if y == 0:
            return '#ede8de'
        if y == 4 or x == 4:
            return pearlshade
        if x == 1 and y == 1:
            return '#ffffff'
        return pearl

    bead = tex('ivory', 5, 5, pearl_pixel)
    def button(b, p, unit, angle=0, pitch=0):
        box(b, p, (unit, unit, .73*unit), pearl,
            (pitch, 0, angle), {'north': bead, 'south': bead})

    # ------------------------------------------------------------------ top
    shirt = bone('StageBodice', 'UpperBody', (0, waist, 0))
    tie = bone('StageLaces', shirt, (0, shoulder-1.75, -shoulder_d/2))
    collar = bone('StageCollar', 'UpperBody', (0, shoulder, 0))
    collar_y = shoulder + (.557)
    neckw, neckd = (1.785, 1.583)
    f = -shoulder_d/2
    y0, yt = waist-.25, shoulder-(1.954)
    # A full cloth back and a light mesh yoke sit under the crossed ribbons.
    topw, topd = shoulder_w, shoulder_d
    box(collar, (0, (shoulder+chin)/2+.10, 0),
        (neckw, chin-shoulder+.40, neckd), '#f6cfbb')
    box(collar, (0, collar_y, 0),
        (neckw+.115, .625, neckd+.105), navy,
        faces=all_vertical(edging(skin, 'choker', 'lace')))
    box(collar, (0, collar_y-.032, 0),
        (neckw+.158, .15625, neckd+.15), navy)
    for s in (-1, 1):
        box(collar, (s*.165, collar_y-.032, -neckd/2-.105+s*.006),
            (.32, .20, .119), '#2f3155', (0, 0, -8*s))
    button(collar, (0, collar_y-.051, -neckd/2-.178), .146, 45)
    yoke_depth = topd-.046875
    yoke_width = (topw+.5)
    box(shirt, (0, (yt+shoulder)/2, 0), (yoke_width, shoulder-yt+.023, yoke_depth), skin)
    # Colour folds are built in UV space rather than offsetting an entire
    # second front surface. All fasteners and ribbon edges are actual solids.
    at_top, at_hem = (.847, .498)
    hw, hh = (72, 85)

    def half_tape(y):
        return at_hem+(at_top-at_hem)*(y-y0)/(yt-y0)

    def cloth_pixel(x, y):
        t, s = (y+.5)/hh, (x+.5)/hw
        wx = abs(s-.5)*topw
        boundary = at_top+(at_hem-at_top)*t
        if wx < boundary:
            if wx > boundary-.086:
                return '#dad8e8'
            if t > .79:
                return '#e6e4f1'
            if wx < .29:
                return '#fffaff'
            return '#f4f3fc'
        off = wx-boundary
        if off < .088:
            return '#111335'
        if off < .216:
            return '#1d2054'
        if .205 < off < .44:
            # Narrow filet lattice immediately outside the bound placket.
            xcell = int((off-.205)*23)
            ycell = int(t*70) % 11
            if xcell in (0, 4, 5) or ycell in (0,1,9,10):
                return '#101335'
            if ycell in (2,8):
                return '#182160'
            return '#37449c'
        if off < .29 and int(23*t)%3 != 0:
            return '#101335'
        if wx > topw/2-.125:
            return '#182164'
        if wx > topw/2-.43+(.14*t):
            return '#212b7e'
        if t > .85:
            return '#1d236a'
        if t > .71:
            return '#242c82'
        if t < .12 and wx > 1.75:
            return '#1e226a'
        if 1.24 < wx+.18*t < 1.62 and .155 < t < .71:
            return '#313eaa'
        return blue

    def back_pixel(x, y):
        i, u = abs(x+.5-ww/2), (y+.5)/hh
        if i < 1:
            return '#171d56'
        if i < 2 and (y % (12)) == 1:
            return '#676a96'
        n = i/ww
        if n > .445 or u < .075:
            return '#191f64'
        if n > .40:
            return '#202878'
        if .27-.05*u < n < .30-.05*u:
            return '#222c80'
        return '#222977' if u > .8 else '#293291'

    def side_pixel(x, y):
        u = abs(x+.5-ww/2)/ww
        if u < .035:
            return '#242784'
        if u > .445 or y/hh > .82:
            return '#212880'
        return '#2c3497' if u < .31 else '#242d8c'

    ww = hw//2
    side = tex('sapphire_side', ww, hh, side_pixel)
    box(shirt, (0, (yt+y0)/2, 0), (topw, yt-y0, topd), blue,
        faces={'north': tex('sapphire_laced', hw, hh, cloth_pixel),
               'east': side, 'west': side, 'south': tex('sapphire_back', ww, hh, back_pixel)})
    # Oblique side facets narrow to meet the belt, while the middle
    # brocade stays flush to give all three lacings a common foundation.
    lower, upper = waist+.532, yt-.026
    for s in (-1, 1):
        box(shirt, (s*2.173, .5*(lower+upper), 0),
            (.504, upper-lower, topd+.039), '#1f2779', (0, 0, s*-3.93))
        for u in (-1, 1):
            braid(shirt, (s*1.762, lower), (s*2.056, upper-.145),
                u*(topd/2+.012), .087, .058, '#33419e')
    # Chest-edge trim, crossed yoke ribbons and neckline.
    box(shirt, (0, yt-.032, 0), (topw+(.434), .294, topd+.066), lace)
    upper_eye = yt-(.534)
    lower_eye = waist+(1.543)
    n_cross = 3
    for s in (-1, 1):
        # Double strap, anchored at both edges of the top and down the back.
        top = (s*(1.649), shoulder-.01)
        outside = (s*(1.812), yt+.04)
        braid(tie, top, outside, f-.048, .175, .11, navy)
        # The crossing spans the open shoulder line and meets the outer bands.
        strap = 1.334
        start, end = shoulder-(.131), yt+(.731)
        rail_x = top[0] + (outside[0]-top[0])*(top[1]-end)/(top[1]-outside[1])
        braid(tie, (s*strap, start), (-rail_x, end),
              f-(.093 if s > 0 else .036), .177, .098, navy)
        # The halter is attached to the front of the choker at the top
        # and runs diagonally down to the outside of the crossed lacing.
        r0 = (s*(.711) - (.241),
              collar_y-.161, -neckd/2-.043+.068)
        r1 = (s*(1.125) - (.171), shoulder+.046,
              f-.155)
        dx, dy, dz = [b-a for a,b in zip(r0,r1)]
        ln = hypot(dx,dy,dz)
        ax, az = degrees(asin(-dz/ln)), degrees(atan2(dx,-dy))
        box(tie, tuple((a+b)*.5 for a,b in zip(r0,r1)),
            (.217, ln+.071, .130), navy, (ax,0,az))
        braid(tie, (r1[0],r1[1]+.041), (rail_x, end-.036),
              f-.156,.233,.135,navy)
        box(tie, (s*.824, shoulder-.071, .286),
            (.139, .114, topd-.336), lace)
        box(tie, (s*1.81, yt+.058, f-.050), (.218, .153, .167), lace)
        box(tie, (top[0], shoulder+.034, 0),
            (.179, .085, topd+.091), navy)
        braid(tie, top, (s*1.80, yt+.023), -f+.048,
              .165, .094, navy)
        braid(tie, (s*.824, shoulder-.061), (-s*1.50, yt+.014),
              -f+(.092 if s < 0 else .041), .139, .082, lace)
        # Thin raised piping on the two edges of the ivory insert.
        braid(tie, (s*at_hem, y0+.295), (s*at_top, yt-.075),
              f-.06875, .256, .154, navy)
        braid(tie, (s*(at_hem+.055), y0+.31), (s*(at_top+.055), yt-.117),
              f-.149, .052, .041, '#4750a1')
        braid(tie, (s*1.722, yt+.708), (s*.762, yt-.044),
              f-.179, .209, .174, navy)
        for j in range(3):
            # Petal stitches on both ends of the neckline.
            px = s*(1.262+.277*j)
            py = yt+.211-.281*(j % 2)
            box(tie, (px, py, f-.119-.009*j), (.347, .631, .237), lace, (0, 0, 36*s))
            box(tie, (px, py, f-.244-.009*j), (.179, .223, .081),
                '#3f4bab', (0, 0, 36*s))
        first = upper_eye+(.224)
        last = lower_eye+(.592)
        for j in range(n_cross):
            a = first-j*(first-last)/n_cross
            b = first-(j+1)*(first-last)/n_cross
            braid(tie, (s*(half_tape(a)-.017), a), (-s*(half_tape(b)-.022), b),
                  f-(.072 if (s > 0) == (j % 2 == 0) else .038)-j*.007,
                  .181, .083, lace)
        for j in range(4):
            y = upper_eye-(upper_eye-lower_eye)*j/3
            button(tie, (s*(half_tape(y)+(.086)), y, f-.148), .190)
    nap = 5
    for i in range(nap):
        k = i-(nap-1)/2
        box(tie, (k*(.311), yt-.037+abs(k)*.025,
                  f-.177+.016*abs(k)), (.338, .458, .297),
            navy if i % 2 == 0 else '#262744', (0, 0, k*3))

    # --------------------------------------------------------------- sleeves
    upper_trim = edging(skin, 'arm_ribbon')
    glove_trim = edging(skin, 'glove_picots', 'lace')
    def glove_shade(x, y):
        if x in (0, 17):
            return '#1f2043'
        if y > 17:
            return navy
        if x < 5:
            return '#36365f'
        return '#2a2b4c'
    glove_face = tex('glove', 18, 22, glove_shade)
    def arms(side, sign):
        aw, ad = (1.548, 1.572)
        x0, ystart = topw*.5+aw*.5-(.013), shoulder-.149
        palm_z = -1.484 if sign < 0 else -.231
        arm_length = hypot(hypot(hand_x-x0, ystart-glove_tip), palm_z)
        theta = atan2(hand_x-x0, ystart-glove_tip)
        pitch = atan2(-palm_z, hypot(hand_x-x0, ystart-glove_tip))
        cp, sp = cos(pitch), sin(pitch)
        sa, ca = sin(theta), cos(theta)
        rot = (degrees(pitch), 0, sign*degrees(theta))
        def point(t, out=0, z=0):
            # t increases downward from the shoulder.
            u = t*cp+z*sp
            return (sign*(x0+u*sa+out*ca), ystart-u*ca+out*sa, z*cp-t*sp)
        elbow, wrist = elbow_t*arm_length, arm_length-(2.002)
        glove_start = arm_length-(3.947)
        arm = bone(side+'Arm', 'UpperBody', point(0))
        fore = bone(side+'ForeArm', arm, point(elbow))
        hand = bone(side+'Hand', fore, point(wrist))
        bone(side+'HandLocator', hand, point((wrist+arm_length)*.5, 0, -.31))
        detail = bone(side+'Cuff', fore, point(glove_start))

        def sleeve(b, t1, t2, w, d, c, out=0, z=0, faces=None):
            box(b, point((t1+t2)/2, out, z), (w, t2-t1, d), c, rot, faces)
        sleeve(arm, 0, elbow+.006, aw, ad, skin)
        # Close the wedge formed where the relaxed upper arm meets the
        # horizontal yoke. Its inner end is seated inside the yoke volume.
        box(arm, (sign*(x0-.116), shoulder-.358, 0), (aw+.116, .680, ad-.019),
            skin, (0, 0, sign*(-.625)))
        gt = 2.658
        sleeve(arm, gt-.663, gt+.663, aw+.054, ad+.047, navy,
               faces=all_vertical(upper_trim))
        sleeve(arm, gt-.326, gt+.261, aw+.113, ad+.098, navy)
        sleeve(arm, gt-.223, gt+.176, aw+.127, ad+.118, '#272844')
        ew, ed = (aw-.066, ad-.083)
        sleeve(fore, elbow-.032, glove_start+.172, ew, ed, skin)
        gw, gd = (ew+.014,ed+.01)
        sleeve(fore, glove_start+.023, wrist+.041, gw, gd, navy,
               faces=all_vertical(glove_face))
        # Alternating hearts and square picots sit on top of the sleeve.
        def glove_edge(i,j):
            repeat = 32
            u=abs((i%repeat+.5)/repeat-.5)*2
            v=(j+.5)/32
            line=.053+.401*u**1.58
            if v<line:return skin
            if u*u+((v-.341)/.302)**2<.113:return '#535880'
            if v<line+.164:return ink
            return '#2d3056' if v<.816 else '#252745'
        ekey=tex('gauntlet_'+side,64,32,glove_edge)
        sleeve(detail, glove_start-.377, glove_start+.436, gw+.035, gd+.033, navy,
               faces=all_vertical(ekey))
        # Beaded cuff on her right only.
        if sign < 0:
            for row in (0, 1):
                t = wrist-.176-row*.385
                sleeve(detail, t-.055, t+.054, gw+.094, gd+.085, pearlshade)
                for j in range(4):
                    u = (j-1.5)*(gw-.247)/3
                    d = (j-1.5)*(gd-.242)/3
                    # A closed strand connects the sculpted pearls on visible faces.
                    button(detail, point(t, u, -gd/2-.036), .276, rot[2]+j*1.45, rot[0]+8)
                    button(detail, point(t, gw/2+.012, d), .271, rot[2]-j*1.24, rot[0]+11)
                    button(detail, point(t, u, gd/2+.036), .276, rot[2]+j*1.45, rot[0]+8)
                    button(detail, point(t,-gw/2-.012, d), .271, rot[2]-j*1.24, rot[0]+11)

        hwidth, hdepth = (gw+.041, gd+.039)
        def knuckle(t, across, z, w, h, d, color, angle):
            # Compose the local bend with the arm's slope and small depth
            # tilt. The cuboids share the arm plane even in side view.
            a = radians(angle)*sign
            euler = (degrees(atan2(sp*cos(a), cp)),
                     -degrees(asin(sp*sin(a))),
                     rot[2]+degrees(atan2(cp*sin(a), cos(a))))
            box(hand, point(t, across, z), (w,h,d), color, euler)
        # Interlocked diamonds carve away both bottom corners.
        sleeve(hand, wrist-.046, wrist+.378, hwidth-.129, hdepth-.112, '#232546')
        sleeve(hand, wrist+.163, arm_length-.367, hwidth, hdepth, '#282947',
               faces=all_vertical(glove_face))
        sleeve(hand, arm_length-.441, arm_length, hwidth-.681, hdepth-.071, '#232344')
        for u in (-1,1):
            knuckle(arm_length-.372, u*(hwidth*.5-.371), -.008,
                     .528, .528, hdepth-.036, '#242545', 45*u)
            knuckle(wrist+.291, u*(hwidth*.5-.284), .007,
                     .399, .399, hdepth-.089, '#2e2e51', 45*u)
        knuckle(wrist+.738, -.546, -hdepth*.5+.159, .352, .856, .323,
                 '#262746', 6.25)

    for side, sign in directions:
        arms(side, sign)

    # -------------------------------------------------------------- legs and shoes
    sock_trim = edging(white2, 'stocking_lace', 'lace')
    def weave(x, y):
        if x in (0, 19):
            return '#f6f2f8'
        if x in (1, 2, 16, 17, 18):
            return '#faf6fd'
        if y > 28:
            return '#f6f2f9'
        return white
    stocking = tex('opaque_tights', 20, 32, weave)
    enamel = tex('enamel_reverse', 6, 8,
                 lambda x, y: lace if x in (0, 5) or y in (0, 7)
                 else ('#0c91c8' if y < 4 else '#136bac'))
    # The legs meet a narrow navy yoke entirely behind the belt.
    # The thicker leg boxes only start where the skirt has cleared their corners.
    inner_top = waist-2.53125
    yoke = bone('StageInnerYoke', 'DownBody', (0, waist, 0))
    box(yoke, (0, waist-1.371875, 0), (4.125, 2.68000, 2.0625), navy)

    def shoes(side, sign):
        x = sign*leg_x
        origin_y = waist-.103
        knee = band_y-(1.234375)
        ankle = 3.036
        z0 = sign*.107-(.404)
        hip = bone(side+'Leg', 'DownBody', (x, origin_y, z0))
        calf = bone(side+'ForeLeg', hip, (x, knee, z0))
        foot = bone(side+'Foot', calf, (x, ankle, z0))
        charm = bone(side+'AnkleMotif', foot, (x, ankle+.23, z0))
        fw, fd = (1.597, 1.631)
        kw, kd = (2.0078, 1.8125)
        # Let a narrow warm break separate the midnight hem from the sock trim.
        join = band_y-.134
        box(hip, (x, (join+inner_top)/2, 0),
            (kw+.045, inner_top-join, kd+.055), skin)
        box(hip, (x, band_y, 0), (kw+.109, .936, kd+.116),
            navy, faces=all_vertical(sock_trim))
        box(hip, (x, band_y-.021, 0),
            (kw+.157, .278, kd+.156), navy)
        box(hip, (x, band_y-.146, 0), (kw+.176, .060, kd+.169), lace)
        # The stocking begins behind its picot ribbon. No seam, shadow or
        # extra panel runs horizontally across the front of the knee.
        dw = kw-fw
        top, low = band_y+.133, ankle-.056
        h, mid = top-low, (top+low)/2
        shift = .152
        # Three cuts, with the knee and calf set back slightly from the ankle.
        # The side gussets follow both contours and overlap by a narrow seam.
        profile=[(top, x, kw-.034), (top-1.703,x-.177,1.766),
                 (top-3.236,x-.283,1.842), (low,x-shift,fw)]
        for idx, ((y1,c1,w1),(y2,c2,w2)) in enumerate(zip(profile,profile[1:])):
            rise=y1-y2
            c=(c1+c2)*.5
            w=min(w1,w2)-.067
            depth=fd+(.011,.012,.010)[idx]
            base=('#f8f3f9','#fef8fc','#fef9fd')[idx]
            box(calf,(c,(y1+y2)*.5,.0),(w,hypot(rise,c2-c1)+.032,depth),base,
                (0,0,degrees(atan2(c2-c1,rise))))
            for u in (-1,1):
                t1,t2=c1+.5*w1*u,c2+.5*w2*u
                angle=degrees(atan2(t2-t1,rise))
                sidewidth=.164+abs(w2-w1)*.42
                box(calf,((t1+t2)*.5-u*sidewidth*.5,(y1+y2)*.5,0),
                    (sidewidth,hypot(rise,t2-t1)+.018,depth-.007),base,(0,0,angle))
        fw, fd = kw-(.256), kd-.191

        # Continuous white foot and the two short navy shoe straps.
        box(foot, (x, (ankle+1.125)/2, 0),
            (fw-.083, ankle-1.125+.038, fd-.086), white)
        box(charm, (x, ankle+.164, 0),
            (fw+.128, .484, fd+.120), navy)
        box(charm, (x, ankle+.258, 0), (fw+.149, .054, fd+.149), seam)
        tw = (2.01875)
        sole_tip, rear = (-2.479, 1.080)
        length = rear-sole_tip
        zmid = .5*(rear+sole_tip)
        # Stepped heel with open arch and a darker, clearly grounded outsole.
        box(foot, (x, .355, rear-.471), (tw-.079, .710, .938), ink)
        box(foot, (x, .247, sole_tip+.912), (tw-.009, .494, 1.826), lace)
        box(foot, (x, .662, zmid), (tw, .443, length), navy)
        box(foot, (x, .893, zmid+.008), (tw-.012, .070, length-.031), '#242342')
        box(foot, (x, 1.088, sole_tip+.612), (tw-.019, .554, 1.229), '#222241')
        box(foot, (x, 1.391, rear-.607), (tw-.044, 1.597, 1.293), navy)
        box(foot, (x, 1.185, -.462), (tw-.237, .711, 2.097), white2)
        slope = -39.86
        box(foot, (x, 1.883, -1.057),
            (tw-.218, .739, 2.437), white, (slope, 0, 0))
        box(foot, (x, 2.195, -1.521),
            (tw-.087, .215, .461), navy, (slope, 0, 0))
        # Side panels of the Mary Jane upper and strap attachments.
        for u in (-1, 1):
            p = x+u*(tw/2-.114)
            box(foot, (p, 1.297, -.317), (.149, 1.151, 2.762),
                '#232443', (-10.75, 0, 0))
            box(foot, (p, 1.831, -1.206), (.207, 1.137, .409),
                navy, (slope, 0, 0))
        # Faceted cap and a tiny blue glint on the outside of the fastening.
        box(foot, (x, 1.335, sole_tip+.449), (tw-.068, .179, .906),
            '#2e3051', (-5, 0, 0))
        box(foot, (x+.5*tw*sign, 1.779, -1.265),
            (.133, .221, .258), edge, (slope, 0, 0))
        box(foot, (x+.535*tw*sign, 1.779, -1.265),
            (.069, .128, .148), '#a5def5', (slope, 0, 0))

        # Front-facing turquoise butterfly clasp, its outside wing raised.
        # Independent cheek plates give it a legible silhouette in profile.
        bx, by, bz = x+sign*(fw*.5+.258), ankle+.365, -1.006
        # Upper and lower wings meet at the strap, with the outer wing
        # rising higher. Each face has its own mirrored enamel inlay.
        clear = '#00000000'
        for u in (-1,1):
            outer = u == sign
            px = x+u*(fw*.5-(.058 if outer else .092))
            py = by-.124
            pz = -.942
            for upper in (True,False):
                w = (.947 if outer else .792) if upper else (.636 if outer else .476)
                h = (1.332 if outer else 1.221) if upper else (.776 if outer else .589)
                def shape(i,j,back=False):
                    q, t = (i+.5)/44, (j+.5)/64
                    if (u<0) != back: q = 1-q
                    if not upper:t=1-t
                    # Distances to the converging, dissimilar leading and trailing edges.
                    if upper:
                        edge=min(q-.109+.151*t, .959-.295*t-q,
                                 t-.287+.296*q, 1.194-t-.536*q)
                    else:
                        edge=min(q-.373+.416*t, .971-.213*t-q,
                                 t-.282+.279*q, 1.183-t-.458*q)
                    if edge<0:return clear
                    if edge<(.115 if upper else .157):return ink
                    if upper and abs(t-.742+.208*q)<.048:return '#191833'
                    if back:return '#109ccf'
                    if upper and t<.495:
                        return '#5ceaff' if t<.273 and q>.559 else '#13d9ef'
                    if q>.612:return '#10c5e2'
                    return '#0e94c4' if upper else '#129ad9'
                key = 'wing_%s_%d_%d'%(side,u,upper)
                front=tex(key,44,64,shape)
                rear=tex(key+'_b',44,64,lambda i,j:shape(i,j,True))
                z = pz - (.043 if upper else .024)
                center = (px+u*(w*.5+(.0 if upper else .026)),py+(1 if upper else -1)*h*.438,z)
                box(charm,center,(w,h,.173 if upper else .169),clear,
                    faces={'north':front,'south':rear})
                # A thin raised rib remains visible in a profile view.
                base=(px+u*.134,py)
                tip=(px+u*(.578 if upper else .420),py+(.726 if upper else -.370))
                braid(charm,base,tip,pz+(.021 if upper else .041),.172 if upper else .157,.201,lace)
            box(charm,(px+.052*u,py-.015,pz-.013),(.238,.254,.213),ink,(0,0,-21*u))
    for side, sign in directions:
        shoes(side, sign)
