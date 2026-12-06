import math
def gear(cx,cy,r,teeth,depth,rot=0):
    pts=[]
    for i in range(teeth*4):
        a=rot+2*math.pi*i/(teeth*4)
        rr=r+depth if i%4 in (1,2) else r
        pts.append((cx+rr*math.cos(a),cy+rr*math.sin(a)))
    return "M"+" L".join(f"{x:.1f} {y:.1f}" for x,y in pts)+" Z"
def impeller(cx,cy,R,n,col):
    s=""; w=R*0.16
    for layer,(c,sw) in enumerate([("#2A2723",w+10),(col,w)]):
        for k in range(n):
            a=2*math.pi*k/n
            def p(r,t):
                return f"{cx+r*math.cos(a+t):.1f} {cy+r*math.sin(a+t):.1f}"
            s+=f'<path d="M{p(R*.3,0)} C{p(R*.65,-.2)} {p(R*.85,-.45)} {p(R*.95,-.8)}" fill="none" stroke="{c}" stroke-width="{sw:.1f}" stroke-linecap="round"/>'
    return s
INK="#1A1A1A"
# big teacher gear, small student gear meshing
bx,by,br=320,470,150; sx,sy,sr=545,540,82
big=gear(bx,by,br,16,26)
# student teeth: offset so they mesh visually
small=gear(sx,sy,sr,9,24,rot=math.pi/9*0.5)
svg=f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 800" width="800" height="800">
<rect width="800" height="800" rx="150" fill="#E8ECEE"/>
<!-- teacher curve (solid) and student curve (dashed) following it -->
<path d="M150 275 C230 120 370 95 450 120 C540 150 600 210 650 300" fill="none" stroke="{INK}" stroke-width="22" stroke-linecap="round"/>
<path d="M150 275 C230 120 370 95 450 120 C540 150 600 210 650 300" fill="none" stroke="#1A1A1A" stroke-width="10" stroke-linecap="round"/>
<path d="M170 300 C250 160 380 140 455 162 C535 188 590 240 630 320" fill="none" stroke="#5B5B5B" stroke-width="10" stroke-dasharray="2 20" stroke-linecap="round"/>
<circle cx="405" cy="108" r="22" fill="#C0143C" stroke="{INK}" stroke-width="10"/>
<circle cx="398" cy="101" r="6" fill="#fff" fill-opacity=".7"/>
<!-- gears -->
<path d="{big}" fill="#C0143C" stroke="{INK}" stroke-width="12" stroke-linejoin="round"/>
<circle cx="{bx}" cy="{by}" r="{br-38}" fill="#FFFFFF" stroke="{INK}" stroke-width="10"/>
{impeller(bx,by,br-50,6,"#4A4A4A")}
<circle cx="{bx}" cy="{by}" r="22" fill="#C0143C" stroke="{INK}" stroke-width="8"/>
<path d="{small}" fill="#C4CACE" stroke="{INK}" stroke-width="12" stroke-linejoin="round"/>
<circle cx="{sx}" cy="{sy}" r="{sr-28}" fill="#FFFFFF" stroke="{INK}" stroke-width="9"/>
{impeller(sx,sy,sr-34,5,"#8A8A8A")}
<circle cx="{sx}" cy="{sy}" r="14" fill="#C4CACE" stroke="{INK}" stroke-width="7"/>
</svg>'''
open("logo.svg","w").write(svg)
