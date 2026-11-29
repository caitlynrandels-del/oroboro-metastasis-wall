#!/usr/bin/env python3
"""Writes ../viewer/index.html: a dependency-free rotating 3D view (plain JS canvas) of the bio-scaled organ ellipsoids and a sample of
settled cells (dormant/overt) from the C_OFF arm. Served with `oro serve`. Speculative modeling only."""
import os, json, pickle
import numpy as np
import eco
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "..", "viewer"); os.makedirs(OUT, exist_ok=True)
pk = os.path.join(HERE, "..", "data", "runs", "C_OFF.pkl"); pts = []
if os.path.exists(pk):
    A = pickle.load(open(pk, "rb")); rs = np.random.default_rng(3)
    for c in A["cells"][:400]:
        for p, o, s in zip(c["pos"], c["org"], c["st"]): pts.append([round(float(p[0]), 3), round(float(p[1]), 3), round(float(p[2]), 3), int(o), int(s == eco.OVERT)])
    if len(pts) > 6000: pts = [pts[i] for i in sorted(rs.choice(len(pts), 6000, replace=False))]
G = {o: dict(c=list(eco.GEOM[o][0]), r=list(eco.GEOM[o][1])) for o in eco.ORG}
html = """<!doctype html><html><head><meta charset="utf-8"><title>Oroboro bio-grounded ecosystem - 3D tank</title>
<style>body{margin:0;background:#111;color:#ddd;font:13px sans-serif}#info{position:absolute;left:10px;top:8px}</style></head><body>
<div id="info"><b>Bio-grounded 3D tank</b> (speculative model, not clinical). Organ ellipsoids scaled from ICRP 89 masses; dots = settled cells from C_OFF (bright = overt). Drag to rotate.</div>
<canvas id="c"></canvas><script>
const G=__G__, P=__P__, ORG=__ORG__;
const col=["#e6c84a","#5ab4ff","#c0563a","#9b6be0","#f0f0f0","#e89ac0","#57c279"];
const cv=document.getElementById('c'),cx=cv.getContext('2d');let W,H;function rs(){W=cv.width=innerWidth;H=cv.height=innerHeight}rs();onresize=rs;
let ay=0.6,ax=-0.35,drag=null;cv.onmousedown=e=>drag=[e.clientX,e.clientY,ay,ax];onmouseup=()=>drag=null;
onmousemove=e=>{if(drag){ay=drag[2]+(e.clientX-drag[0])*0.01;ax=drag[3]+(e.clientY-drag[1])*0.01}};
function pr(x,y,z){x-=.5;y-=.5;z-=.5;let X=x*Math.cos(ay)-y*Math.sin(ay),Y=x*Math.sin(ay)+y*Math.cos(ay);let Z=z*Math.cos(ax)-Y*Math.sin(ax),D=z*Math.sin(ax)+Y*Math.cos(ax);
const s=Math.min(W,H)*0.9/(1.6+D);return [W/2+X*s,H/2-Z*s,D]}
function frame(){if(!drag)ay+=0.003;cx.fillStyle="#111";cx.fillRect(0,0,W,H);
ORG.forEach((o,i)=>{const g=G[o];cx.strokeStyle=col[i];cx.globalAlpha=.35;for(let k=0;k<6;k++){cx.beginPath();for(let t=0;t<=40;t++){const a=t/40*2*Math.PI,b=k/6*Math.PI;
const q=pr(g.c[0]+g.r[0]*Math.cos(a)*Math.sin(b+.01),g.c[1]+g.r[1]*Math.sin(a)*Math.sin(b+.01),g.c[2]+g.r[2]*Math.cos(b+.01));t?cx.lineTo(q[0],q[1]):cx.moveTo(q[0],q[1])}cx.stroke()}
cx.globalAlpha=1;const q=pr(...g.c);cx.fillStyle=col[i];cx.fillText(o,q[0]+4,q[1])});
P.forEach(p=>{const q=pr(p[0],p[1],p[2]);cx.globalAlpha=p[4]?0.95:0.35;cx.fillStyle=col[p[3]];cx.fillRect(q[0],q[1],p[4]?2.5:1.5,p[4]?2.5:1.5)});cx.globalAlpha=1;requestAnimationFrame(frame)}frame();
</script></body></html>"""
html = html.replace("__G__", json.dumps(G)).replace("__P__", json.dumps(pts)).replace("__ORG__", json.dumps(eco.ORG))
open(os.path.join(OUT, "index.html"), "w").write(html); print("viewer written", len(pts), "cells")
