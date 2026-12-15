from lipsync import BASE,generate_viseme,V,demo_seq
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
# Mouth reference sheet
selected=[1,11,53]
W=160;H=225
img=Image.new('RGB',(W*10,H*3),'#1a2632')
d=ImageDraw.Draw(img)
for row,p in enumerate(selected):
 for j,v in enumerate(V):
    x=j*W;y=row*H
    pose=generate_viseme(p,v); pose.thumbnail((145,197))
    box=Image.new('RGBA',pose.size,'#243647');box.alpha_composite(pose)
    img.paste(box.convert('RGB'),(x+(W-pose.width)//2,y))
    d.text((x+10,y+199),f'POSE {p:03} / {v}',fill='white')
img.save(BASE/'previews'/'mouth_shapes_contact.jpg',quality=90)
# Transparent GIFs for quick editing
for p in [1,3,11,20,43,53,65,79,90,96]:
 frames=[]
 for v in demo_seq(18):
    im=generate_viseme(p,v)
    im.thumbnail((320,433))
    # quantize including transparency; reserve palette slot 0
    canvas=Image.new('RGBA',im.size,(0,0,0,0));canvas.alpha_composite(im)
    white=Image.new('RGB',im.size,(1,1,1))
    opaque=Image.new('RGB',im.size,'#ffffff');opaque.paste(canvas.convert('RGB'),mask=canvas.getchannel('A'))
    palette=opaque.quantize(colors=255,method=Image.Quantize.MEDIANCUT)
    pal=list(palette.getpalette())
    pal[0:3]=[0,0,0]
    idx=Image.new('P',im.size,0);idx.putpalette(pal)
    mask=canvas.getchannel('A').point(lambda x: 255 if x>140 else 0)
    idx.paste(palette,(0,0),mask)
    idx.info['transparency']=0
    frames.append(idx)
 path=BASE/'animations'/f'pose_{p:03d}_talking.gif'
 frames[0].save(path,save_all=True,append_images=frames[1:],duration=90,loop=0,disposal=2,optimize=False,transparency=0)
print('Built mouth-sheet and GIFs')
