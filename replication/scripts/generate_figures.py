"""Render the Top-1 replication comparison from the measured display table."""
import csv
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parents[1]
rows = [r for r in csv.DictReader((root/"results/replication.csv").read_text().splitlines()) if r["metric"]=="Top-1"]
im = Image.new("RGB",(1440,440),"white")
d = ImageDraw.Draw(im)
def font(size):
    for family in ["DejaVuSans.ttf","Arial.ttf","/System/Library/Fonts/Supplemental/Arial.ttf"]:
        try:
            return ImageFont.truetype(family,size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)
def x(v):
    return 325+int(35*(v-55))
for v in range(55,86,5):
    d.line((x(v),65,x(v),360),fill="#dce2e7",width=2)
    d.text((x(v),378),str(v),font=font(25),fill="#344758",anchor="mt")
for i,r in enumerate(rows):
    y=106+70*i
    d.text((18,y),r["model"],font=font(27),fill="#152e43",anchor="lm")
    b,a=[float(r[k]) for k in ("our_before","our_after")]
    d.line((x(b),y,x(a),y),fill="#7899ae",width=5)
    for value,color in [(b,"#788591"),(a,"#176487")]:
        d.ellipse((x(value)-10,y-10,x(value)+10,y+10),fill=color)
for label,pos,color in [("Before TypeCare",680,"#788591"),("After TypeCare",1010,"#176487")]:
    d.ellipse((pos,17,pos+18,35),fill=color)
    d.text((pos+30,25),label,font=font(27),anchor="lm",fill="#173c51")
d.text((20,26),"Top-1 exact match (%)",font=font(27),fill="#173c51",anchor="lm")
im.save(root/"results/top1.png")
