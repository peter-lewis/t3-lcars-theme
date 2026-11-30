# usage: python3 tools/warp.py [theme.json ...]   (default: themes/lcars.json)
# Builds the warp starfield, the stars that stream past while a thread works, and writes it into the
# theme as an animated SVG data URL. Run tools/redalert.py and tools/compact.py afterwards.
#
# Every star is its own SVG element with its own direction, speed and starting point, so the flow never
# beats or repeats the way one zooming layer does. A star flies out along a ray from the vanishing point
# with perspective: its distance is r0 / (1 - A*z) as z runs 0 -> 1, so it leaves the centre slowly and
# accelerates as it passes the ship. Its streak is the ground it covered over the last BLUR of its flight,
# so it lengthens as it speeds up. Keeping this in one SVG image costs a fraction of the same stars as CSS
# background layers, which Chrome would re-parse every frame.
import json, math, random, re, sys
from urllib.parse import quote

A = .985            # a star ends 1/(1-A) = 66x as far out as it starts
BLUR = .06          # streak length, as a span of z
STOPS = (0, .3, .55, .72, .84, .91, .955, .98, 1)   # keyframes in z, dense where r(z) bends
N, SEED = 60, 7
R0 = (2.2, 26)      # starting distance from the vanishing point; 100 is the edge of the image
DUR = (2.6, 7)      # seconds per flight


def keyframes():
    out = []
    for z in STOPS:
        u = 1 / (1 - A * z)
        tail = 1 / (1 - A * max(0, z - BLUR))
        out.append(f'{z * 100:g}%{{transform:rotate(var(--a)) scale(var(--r)) translate({u:.2f}px) scale({u - tail + .02:.2f},1);'
                   f'opacity:{min(1, z / .12):.2g}}}')
    return '@keyframes f{' + ''.join(out) + '}'


def svg():
    rnd = random.Random(SEED)
    slots = list(range(N)); rnd.shuffle(slots)   # spread directions evenly, in random order
    stars = []
    for slot in slots:
        a = (slot + rnd.random()) / N * 360
        r0 = R0[0] + (R0[1] - R0[0]) * rnd.random() ** 1.2
        d = DUR[0] + (DUR[1] - DUR[0]) * rnd.random()
        stars.append(f'<line x1="-1" class="{rnd.choice("aabbc")}" style="--a:{a:.0f}deg;--r:{r0:.1f};'
                     f'animation:f {d:.1f}s -{rnd.random() * d:.1f}s linear infinite"/>')
    style = ('line{transform-origin:0 0;vector-effect:non-scaling-stroke;stroke-width:1.3px;stroke-linecap:round}'
             '.a{stroke:#fff}.b{stroke:#fff;stroke-opacity:.55}.c{stroke:#cce4ff;stroke-opacity:.8}' + keyframes())
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="-100 -100 200 200">'
            f'<style>{style}</style>' + ''.join(stars) + '</svg>')


def data_url():
    return 'url("data:image/svg+xml,' + quote(svg().replace('"', "'"), safe=" /:=;,.()-+*'{}@!_") + '")'


URL = re.compile(r'url\("data:image/svg\+xml,[^"]*"\)')

if __name__ == '__main__':
    for p in sys.argv[1:] or ['themes/lcars.json']:
        t = json.load(open(p))
        if len(URL.findall(t['css'])) != 1:
            sys.exit(f'{p}: expected exactly one SVG data URL (the warp starfield)')
        t['css'] = URL.sub(lambda m: data_url(), t['css'])
        json.dump(t, open(p, 'w'), indent=2)
        print(p, len(data_url()), 'characters of warp')
