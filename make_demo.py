"""Regenerate the self-contained browser exhibit and static preview with Python."""
import json
from pathlib import Path
from llrv import Parameters, simulate

ROOT = Path(__file__).resolve().parent


def dataset(p, duration, stride=20):
    """Save at 10 ms intervals for viewing, keeping the integration grid at 0.5 ms."""
    return [[round(s.time_s, 3), round(s.attitude if p.pilot else s.rate, 7),
             round(s.rate, 7), s.thruster]
            for i,s in enumerate(simulate(p, duration=duration)) if i % stride == 0]


def cover(rows):
    curve = ' '.join(f'{50 + t*70:.1f},{322 - y*200:.2f}' for t,y,_,_ in rows if t<=10)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 426">
    <title>Simulated normalized LLRV attitude over the first ten seconds</title>
    <defs><pattern id="grid" x="50" y="22" width="35" height="25" patternUnits="userSpaceOnUse">
    <path d="M35 0H0V25" fill="none" stroke="#416174" stroke-width="1.5"/></pattern></defs>
    <rect fill="#112d3e" width="800" height="426"/><rect fill="url(#grid)" x="50" y="72" width="700" height="250"/>
    <path d="M50 322h70V122H750" stroke="#ffc879" stroke-width="4" stroke-dasharray="11 9" fill="none"/>
    <polyline points="{curve}" stroke="#80eed0" fill="none" stroke-width="5"/>
    <g font-family="Consolas,monospace" fill="#fffaf0" font-size="26">
    <text x="50" y="50">LLRV  /  ATTITUDE</text><text x="750" y="50" fill="#ffc879" text-anchor="end">MIT · 2005</text>
    <text x="50" y="370">0 s</text><text x="750" y="370" text-anchor="end">10 s</text>
    <text x="395" y="370" text-anchor="middle">5 s</text><text x="22" y="130">1</text><text x="22" y="328">0</text></g></svg>"""


if __name__ == '__main__':
    pilot = dataset(Parameters(),100)
    traces = [pilot, dataset(Parameters(pilot=False),10), pilot[9000:],
              dataset(Parameters(pilot_gain=6, velocity_gain=.5),15)]
    template = (ROOT/'viewer.html.in').read_text(encoding='utf8')
    content = template.replace('DATA_HERE',json.dumps(traces,separators=(',',':')))
    (ROOT/'demo.html').write_text(content, encoding='utf8')
    (ROOT/'attitude.svg').write_text(cover(pilot), encoding='utf8')
