from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.transformPen import TransformPen
import sys, json
f=TTFont("besley800.ttf"); gs=f.getGlyphSet(); cmap=f.getBestCmap(); hm=f["hmtx"]
upm=f["head"].unitsPerEm; cap=f["OS/2"].sCapHeight
text="HEARTHWOOD"
track=int(sys.argv[1]) if len(sys.argv)>1 else 40
# manual kerning (font units) on top of tracking
K={("E","A"):-30,("A","R"):-10,("R","T"):-40,("T","H"):-150,("H","W"):-10,("W","O"):-35,("O","O"):-230,("O","D"):0}
x=0; parts=[]; boxes=[]
prev=None
for ch in text:
    gn=cmap[ord(ch)]
    if prev: x+=K.get((prev,ch),0)
    bp=BoundsPen(gs); gs[gn].draw(bp); b=bp.bounds
    pen=SVGPathPen(gs); tp=TransformPen(pen,(1,0,0,-1,x,cap)); gs[gn].draw(tp)
    parts.append(pen.getCommands()); boxes.append((ch,x+b[0],x+b[2],b[1],b[3]))
    x+=hm[gn][0]+track; prev=ch
W=x-track
print(json.dumps({"w":W,"cap":cap,"boxes":boxes}))
open("wm-paths.json","w").write(json.dumps({"w":W,"cap":cap,"paths":parts,"boxes":boxes}))
