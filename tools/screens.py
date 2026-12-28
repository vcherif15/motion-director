from PIL import Image,ImageDraw,ImageFont,ImageFilter
import numpy as np,glob,random
F='/Users/rentamac/.agent-space/computer/machine/folders/scn_zor6l6z7fbx5gte6/motion-director/templates/ribbon/fonts/HostGrotesk-500.ttf'
F=glob.glob(F.replace('HostGrotesk-500','*500'))[0]
f=lambda z:ImageFont.truetype(F,z)
w,h=670,1450
a=np.zeros((h,w,3)); y=np.linspace(0,1,h)[:,None,None]
a=np.array([214,96,130])*(1-y)+np.array([150,14,34])*y+0; a=np.broadcast_to(a,(h,w,3)).astype(np.uint8)
im=Image.fromarray(a.copy()); d=ImageDraw.Draw(im); 
for x,yy,r,c in((150,1050,420,(200,30,60)),(560,1200,380,(235,80,60)),(330,700,260,(226,70,110))): d.ellipse([x-r,yy-r,x+r,yy+r],fill=c)
im=im.filter(ImageFilter.GaussianBlur(70)); d=ImageDraw.Draw(im); d.text((w/2,250),'9:41',font=f(200),fill=(255,226,232),anchor='mm'); d.text((w/2,120),'Tuesday 14 April',font=f(40),fill=(255,226,232),anchor='mm'); d.rounded_rectangle([w/2-95,28,w/2+95,78],25,fill=(20,4,10)); im.save('/tmp/p/screen.png')
# sketch sheet
random.seed(4); im=Image.new('RGB',(1100,1360),(246,241,234)); d=ImageDraw.Draw(im)
def wob(p,c,wd):
    q=[]; 
    for (x0,y0),(x1,y1) in zip(p,p[1:]):
        for i in range(12): t=i/12; q.append((x0+(x1-x0)*t+random.uniform(-2,2),y0+(y1-y0)*t+random.uniform(-2,2)))
    d.line(q+[p[-1]],fill=c,width=wd)
ink=(96,84,140)
for r in range(3):
    for c in range(2):
        x,y=110+c*470,170+r*370; wob([(x,y),(x+400,y),(x+400,y+230),(x,y+230),(x,y)],ink,5)
        if (r+c)%2: wob([(x+50,y+190),(x+150,y+80),(x+230,y+150),(x+340,y+50)],ink,5)
        else: d.ellipse([x+140,y+50,x+260,y+170],outline=ink,width=5)
        for k in range(2): wob([(x,y+262+k*30),(x+300-k*90,y+262+k*30)],(150,140,170),4)
wob([(110,100),(560,92)],ink,7); im.save('/tmp/p/sheet.png')
# laptop screen
im=Image.new('RGB',(1470,900),(250,243,240)); d=ImageDraw.Draw(im); d.rectangle([0,0,300,900],fill=(243,231,232))
for i in range(6): d.rounded_rectangle([40,150+i*70,240-(i%3)*30,172+i*70],11,fill=(214,190,205))
d.ellipse([40,50,90,100],fill=(239,21,118)); d.text((885,330),'Everything,',font=f(130),fill=(52,16,107),anchor='mm'); d.text((885,470),'in one place',font=f(130),fill=(239,21,118),anchor='mm')
for i,c in enumerate(((125,77,240),(231,101,207),(255,127,80))): d.rounded_rectangle([470+i*285,610,730+i*285,790],24,fill=c)
im.save('/tmp/p/laptop.png')
