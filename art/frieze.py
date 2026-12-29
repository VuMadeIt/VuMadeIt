"""The bird band from a Đông Sơn drum, unrolled: Lạc birds flying in an endless loop. python frieze.py ../assets"""
import sys
W, T, C = 1200, 150, '#b5782a'                  # tile width divides W, so the loop has no seam
P = lambda *p: 'M'+'L'.join(f'{x*1.24:.4g} {26+y*.62:.4g}' for x, y in p)+'z'
# mirrored so they fly the way they face: bill, crest, near wing, far wing, tail
bird = (P((2,43),(27,34),(33,37),(27,44))+P((26,36),(33,28),(47,12),(41,32),(38,45),(30,45))+P((33,38),(47,45),(68,49),(70,62),(50,64),(38,54))
        +P((45,46),(52,10),(56,7),(55,46))+P((58,46),(59,6),(66,3),(64,30),(68,48))+P((47,64),(50,98),(56,95),(57,65))+P((60,65),(59,93),(64,90),(67,63))
        +P((70,50),(97,37),(99,45),(71,54))+P((71,56),(99,48),(99,57),(71,59))+P((70,61),(98,60),(96,69),(69,63)))
band = ''.join(f'<circle cx="{x}" cy="{y}" r="5.5"/><path d="M{x+6} {y+(-5 if y<50 else 5)}L{x+19} {y+(5 if y<50 else -5)}"/>' for y in (11, 101) for x in range(12, T, 25))
n = W//T+1
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} 112" role="img" aria-label="A band of Lac birds in flight, after the Dong Son bronze drums"><style>g.f{{animation:f 9s linear infinite}}@keyframes f{{to{{transform:translateX(-{T}px)}}}}@media(prefers-reduced-motion:reduce){{g.f{{animation:none}}}}</style><defs><g id="b"><path fill="{C}" d="{bird}"/><circle cx="37" cy="50" r="1.6" fill="#fff"/></g><g id="r" fill="none" stroke="{C}" stroke-width="2.2">{band}</g></defs><path stroke="{C}" stroke-width="2.2" d="M0 1.2H{W}M0 21H{W}M0 91H{W}M0 110.8H{W}"/><g class="f">'''+''.join(f'<use href="#b" x="{i*T+8}"/><use href="#r" x="{i*T}"/>' for i in range(n))+'</g></svg>'
open(sys.argv[1]+'/frieze.svg', 'w').write(svg)
