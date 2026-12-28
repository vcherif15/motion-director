"""Draws the frames of a project that sim.js captured, the way After Effects would composite them.
Good enough to judge layout, timing, easing and overlap. Not a substitute for the final render."""
import json, math, os, subprocess, sys, tempfile
import numpy as np, skia
try: import uharfbuzz as hb
except ImportError: hb=None
IM=skia.ImageFilters; SO=skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
BM={5212:'kSrcOver',5216:'kMultiply',5220:'kPlus',5222:'kScreen',5226:'kOverlay',5227:'kSoftLight',5228:'kHardLight',5215:'kDarken',5221:'kLighten',5233:'kDifference',5223:'kColorDodge',5241:'kLuminosity'}
BLK={'ADBE Drop Shadow','ADBE Ramp'}
def col(c,a=1.0): return skia.Color4f(float(c[0]),float(c[1]),float(c[2]),float(max(0,min(1,a))))
def T4(x,y,z=0): m=np.eye(4); m[:3,3]=[x,y,z]; return m
def R4(ax,d):
    a=math.radians(d); c,s=math.cos(a),math.sin(a); m=np.eye(4); i,j={'x':(1,2),'y':(2,0),'z':(0,1)}[ax]; m[i,i]=c; m[j,j]=c; m[i,j]=-s; m[j,i]=s; return m
def bez(u,x1,y1,x2,y2):
    lo,hi=0.,1.
    for _ in range(22):
        s=(lo+hi)/2; c=1-s
        if 3*c*c*s*x1+3*c*s*s*x2+s**3<u: lo=s
        else: hi=s
    c=1-s; return 3*c*c*s*y1+3*c*s*s*y2+s**3

def nearclip(cv,P):
    """an outline that reaches behind the lens is cut to the view first: skia loses its holes otherwise"""
    m=cv.getTotalMatrix()
    if not m.hasPerspective() or P.isEmpty(): return P
    M=np.array([m.get(i) for i in range(9)],float).reshape(3,3); b=P.getBounds(); w=[M[2]@(x,y,1) for x in (b.left(),b.right()) for y in (b.top(),b.bottom())]; e=.03*max(abs(x) for x in w)
    if min(w)>=e: return P
    s=cv.getBaseLayerSize(); W,H=s.width(),s.height(); out=skia.Path(); out.setFillType(P.getFillType()); pm=skia.PathMeasure(P,False)
    while True:
        L=pm.getLength(); n=max(8,min(400,int(L/12)))
        if L>0:
            o=[]
            for i in range(n):
                q=pm.getPosTan(L*i/n)[0]; o.append((q.x(),q.y()))
            for a_,b_,c_ in (M[2]-np.array([0,0,e]),M[2]*W*2+M[0],M[2]*W*3-M[0],M[2]*H*2+M[1],M[2]*H*3-M[1]):
                q=o; o=[]; d=[a_*x+b_*y+c_ for x,y in q]
                for i in range(len(q)):
                    j=(i+1)%len(q)
                    if d[i]>=0: o.append(q[i])
                    if (d[i]>=0)!=(d[j]>=0): u=d[i]/(d[i]-d[j]); o.append((q[i][0]+(q[j][0]-q[i][0])*u,q[i][1]+(q[j][1]-q[i][1])*u))
            if len(o)>2: out.addPoly([skia.Point(*x) for x in o],True)
        if not pm.nextContour(): break
    return out
class Renderer:
    def __init__(R, J, fonts, scale=0.5, samples=6):
        R.J=J; R.C=J['comps']; R.F=J['footage']; R.fonts=fonts; R.k=scale; R.ns=samples; R.img={}; R.tf={}; R.hb={}; R.vid={}; R.tcache={}
    # ---- values
    def v(R,p,t):
        if p is None: return None
        if 'v' in p: return p['v']
        if 'k' in p:
            r=p['k'][0][1]
            for a,b in p['k']:
                if a<=t+1e-4: r=b
            return r
        i=(t-p['a'])*p['f']; s=p['s']; n=len(s)-1
        if i<=0: return s[0]
        if i>=n: return s[n]
        a=int(i+1e-6); f=i-a
        if f<1e-3 or p['hold']: return s[a]
        A,B=s[a],s[a+1]
        if isinstance(A,dict):
            if len(A['vertices'])!=len(B['vertices']): return A
            m=lambda k:(np.array(A[k])*(1-f)+np.array(B[k])*f).tolist(); return dict(vertices=m('vertices'),inTangents=m('inTangents'),outTangents=m('outTangents'),closed=A['closed'])
        if isinstance(A,list): return [x+(y-x)*f for x,y in zip(A,B)]
        return A+(B-A)*f
    def tr(R,L,k,t): return R.v(L['p']['ADBE Transform Group']['kids'][k],t)
    def local(R,L,t):
        a=R.tr(L,'ADBE Anchor Point',t); p=R.tr(L,'ADBE Position',t); s=R.tr(L,'ADBE Scale',t); rz=R.tr(L,'ADBE Rotate Z',t)
        if L['orient']==4213:
            q0=np.array(R.tr(L,'ADBE Position',t-.02)); q1=np.array(R.tr(L,'ADBE Position',t+.02)); d=q1-q0
            if abs(d[0])+abs(d[1])>1e-3: L['_ang']=math.degrees(math.atan2(d[1],d[0]))
            rz+=L.get('_ang',0)
        if L['kind']=='camera' and L['orient']==4214:
            z=np.array(a,float)-np.array(p,float); z/=np.linalg.norm(z)+1e-9; x=np.cross([0,1.,0],z); x/=np.linalg.norm(x)+1e-9; y=np.cross(z,x); m=np.eye(4); m[:3,0]=x; m[:3,1]=y; m[:3,2]=z; m[:3,3]=p; return m@R4('x',R.tr(L,'ADBE Rotate X',t))@R4('y',R.tr(L,'ADBE Rotate Y',t))@R4('z',rz)
        if L['three'] or L['kind']=='camera':
            m=T4(*p)@R4('x',R.tr(L,'ADBE Rotate X',t))@R4('y',R.tr(L,'ADBE Rotate Y',t))@R4('z',rz)
        else: m=T4(p[0],p[1])@R4('z',rz)
        return m@np.diag([s[0]/100,s[1]/100,(s[2] if len(s)>2 else 100)/100,1])@T4(-a[0],-a[1],-(a[2] if len(a)>2 else 0))
    def world(R,C,L,t):
        m=R.local(L,t); p=L['par']
        while p is not None: q=C['layers'][p]; m=R.local(q,t)@m; p=q['par']
        return m
    def cam(R,C,t):
        for L in C['layers']:
            if L['kind']=='camera' and L['on'] and L['in']<=t+1e-6<L['out']:
                o=L['p']['ADBE Camera Options Group']['kids']; z=R.v(o['ADBE Camera Zoom'],t); w=R.world(C,L,t); dof=None
                if R.v(o['ADBE Camera Depth of Field'],t): dof=(R.v(o['ADBE Camera Focus Distance'],t),R.v(o['ADBE Camera Aperture'],t)*R.v(o['ADBE Camera Blur Level'],t)/100)
                return z,np.linalg.inv(w),dof
        z=C['w']*1.3889; return z,np.linalg.inv(T4(C['w']/2,C['h']/2,-z)),None
    def screen(R,C,L,t,cam=None):
        """3x3 matrix layer space -> comp space, and depth"""
        w=R.world(C,L,t)
        if not L['three']: return w[np.ix_([0,1,3],[0,1,3])],None
        z,V,_=cam or R.cam(C,t); P=np.array([[z,0,C['w']/2,0],[0,z,C['h']/2,0],[0,0,1,0]],float)
        M=P@(V@w); return M[:,[0,1,3]], (V@w)
    # ---- fonts and text
    def face(R,ps):
        if ps not in R.tf:
            f=R.fonts.get(ps); R.tf[ps]=skia.Typeface.MakeFromFile(f) if f else skia.Typeface.MakeDefault()
            if hb and f: R.hb[ps]=hb.Face(hb.Blob.from_file_path(f))
        return R.tf[ps]
    def shape(R,ps,s):
        """-> [(glyph, x, y, adv, cluster)] in units of 1 em"""
        key=(ps,s)
        if key in R.tcache: return R.tcache[key]
        R.face(ps); out=[]
        if ps in R.hb:
            face=R.hb[ps]; font=hb.Font(face); u=face.upem; runs=[]
            ar=lambda c:'\u0590'<=c<='\u08ff' or '\ufb1d'<=c<='\ufefc'
            if any(map(ar,s)):  # visual order for simple mixed lines, base direction right to left
                i=0
                while i<len(s):
                    j=i; k=ar(s[i])
                    while j<len(s) and (ar(s[j])==k or not s[j].strip() and j+1<len(s) and ar(s[j+1])==k): j+=1
                    if not s[i].strip() and not k:
                        j=i+1
                    runs.insert(0,(i,s[i:j])); i=j
            else: runs=[(0,s)]
            x=0
            for off,r in runs:
                b=hb.Buffer(); b.add_str(r); b.guess_segment_properties(); hb.shape(font,b,{'kern':True,'liga':False} )
                for g,p in zip(b.glyph_infos,b.glyph_positions): out.append((g.codepoint,(x+p.x_offset)/u,-p.y_offset/u,p.x_advance/u,off+g.cluster)); x+=p.x_advance
        else:
            f=skia.Font(R.face(ps),1000); x=0
            for i,g in enumerate(f.textToGlyphs(s)): w=f.getWidths([g])[0]/1000; out.append((g,x,0,w,i)); x+=w
        R.tcache[key]=out; return out
    def animators(R,L,t):
        A=[]
        for a in L['p']['ADBE Text Properties']['kids']['ADBE Text Animators']['list']:
            K=a['kids']; S=[]
            for s in K['ADBE Text Selectors']['list']:
                q=s['kids']; ad=q['ADBE Text Range Advanced']['kids']; g=lambda n:R.v(ad[n],t); idx=g('ADBE Text Range Units')==2; n='Index' if idx else 'Percent'
                S.append(dict(idx=idx,s=R.v(q[f'ADBE Text {n} Start'],t),e=R.v(q[f'ADBE Text {n} End'],t),o=R.v(q[f'ADBE Text {n} Offset'],t),by=g('ADBE Text Range Type2'),amt=g('ADBE Text Selector Max Amount')/100,shape=g('ADBE Text Range Shape'),smooth=g('ADBE Text Selector Smoothness'),hi=g('ADBE Text Levels Max Ease'),lo=g('ADBE Text Levels Min Ease'),rnd=g('ADBE Text Randomize Order'),seed=g('ADBE Text Random Seed')))
            A.append((S,{p['mn']:R.v(p['p'],t) for p in K['ADBE Text Animator Properties']['list']}))
        return A
    @staticmethod
    def amount(S,i,n):
        if S['rnd'] and n>1: i=int(np.random.RandomState(int(S['seed'])+n).permutation(n)[i])
        if S['idx']: s,e=S['s']+S['o'],S['e']+S['o']
        else: s,e=(S['s']+S['o'])/100*n,(S['e']+S['o'])/100*n
        if s>e: s,e=e,s
        sh=S['shape']
        if sh==1:
            c=max(0,min(i+1,e)-max(i,s)); return (c if S['smooth']>50 else float(c>=.5))*S['amt']
        if e-s<1e-6: u=1. if i>=e else 0.
        else: u=max(0,min(1,(i+.5-s)/(e-s)))
        if sh==3: u=1-u
        elif sh==4: u=max(0,1-abs(2*u-1))
        elif sh in(5,6): u=math.sin(max(0,min(1,u))*math.pi)
        x1,y1,x2,y2=0,0,1,1
        if S['lo']>0: x1=S['lo']/100
        else: y1=-S['lo']/100
        if S['hi']>0: x2=1-S['hi']/100
        else: y2=1+S['hi']/100
        return (bez(u,x1,y1,x2,y2) if (x1,y1,x2,y2)!=(0,0,1,1) else u)*S['amt']
    def text(R,cv,L,t,alpha):
        d=R.v(L['p']['ADBE Text Properties']['kids']['ADBE Text Document'],t); z=d['fontSize']; f=skia.Font(R.face(d['font']),z); f.setSubpixel(True); f.setEdging(skia.Font.Edging.kAntiAlias); f.setHinting(skia.FontHinting.kNone)
        A=R.animators(L,t); lines=d['text'].replace('\x03','\r').replace('\n','\r').split('\r'); lead=z*1.2 if d['autoLeading'] else d['leading']; tk=d['tracking']/1000*z
        full='\r'.join(lines); cnt={1:len(full.replace('\r','')),2:len(full.replace('\r','').replace(' ','')),3:len(full.replace('\r',' ').split()),4:len(lines)}
        c1=c2=c3=0; tps=L['p']['ADBE Text Properties']['kids']['ADBE Text Path Options']['kids']; mi=R.v(tps['ADBE Text Path'],t); pm=None
        if mi:
            pth=R.path(R.v(L['p']['ADBE Mask Parade']['list'][mi-1]['kids']['ADBE Mask Shape'],t)); pm=skia.PathMeasure(pth,False); mg=R.v(tps['ADBE Text First Margin'],t)
        for li,s in enumerate(lines):
            if d.get('allCaps'): s=s.upper()
            G=R.shape(d['font'],s); w=(G[-1][1]+G[-1][3])*z if G else 0
            idx=[]; wi=-1; prev=' '; k2=0
            for ch in s:
                if ch!=' ' and prev==' ': wi+=1
                idx.append((c1+len(idx),c2+k2,c3+max(0,wi),li)); k2+=ch!=' '; prev=ch
            # per glyph selector amounts, extra tracking first
            gl=[]; xt=0
            for g,x,y,adv,cl in G:
                q=idx[min(cl,len(idx)-1)]; am=[]
                for S,pr in A:
                    m=0.
                    for sel in S: m+=Renderer.amount(sel,q[sel['by']-1],cnt[sel['by']])
                    am.append(max(-1,min(1,m)) if S else 1.)
                et=sum(a*pr.get('ADBE Text Tracking Amount',0) for a,(S,pr) in zip(am,A))/1000*z; gl.append((g,x*z+xt,y*z,adv*z,am)); xt+=tk+et
            W=w+xt-(tk if G else 0); x0={7413:0,7414:-W,7415:-W/2}[d['justification']]
            if pm:
                Lp=pm.getLength(); x0=mg+{7413:0,7414:Lp-W,7415:(Lp-W)/2}[d['justification']]
            for g,x,y,adv,am in gl:
                op=1.; px=py=pz=rx=ry=0.; sx=sy=1.; ro=0.; bl=0.; c=d['fillColor'] if d['applyFill'] else d['strokeColor']; ax=ay=0
                for a,(S,pr) in zip(am,A):
                    if not a: continue
                    for k,v in pr.items():
                        if k=='ADBE Text Opacity': op*=1+a*(v/100-1)
                        elif k=='ADBE Text Position 3D': px+=a*v[0]; py+=a*v[1]; pz+=a*(v[2] if len(v)>2 else 0)
                        elif k=='ADBE Text Rotation X': rx+=a*v
                        elif k=='ADBE Text Rotation Y': ry+=a*v
                        elif k=='ADBE Text Scale 3D': sx*=1+a*(v[0]/100-1); sy*=1+a*(v[1]/100-1)
                        elif k=='ADBE Text Rotation': ro+=a*v
                        elif k=='ADBE Text Blur': bl+=a*max(v)
                        elif k=='ADBE Text Fill Color': c=[p+(q-p)*a for p,q in zip(c[:3],v[:3])]
                        elif k=='ADBE Text Anchor Point 3D': ax+=a*v[0]; ay+=a*v[1]
                op*=alpha
                if op<=.003 or abs(sx)<1e-3: continue
                if L.get('_tint') is not None: c=[min(1,a*b) for a,b in zip(c,L['_tint'])]
                pa=skia.Paint(AntiAlias=True,Color4f=col(c,op))
                if not d['applyFill']: pa.setStyle(skia.Paint.kStroke_Style); pa.setStrokeWidth(d['strokeWidth'])
                if bl>.4: pa.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,max(.1,bl*.3)))
                cv.save()
                if pm:
                    r=pm.getPosTan(x0+x+adv/2)
                    if not r or not (0<=x0+x+adv/2<=pm.getLength()): cv.restore(); continue
                    P,Tn=r; cv.translate(P.x(),P.y()); cv.rotate(math.degrees(math.atan2(Tn.y(),Tn.x()))); cv.translate(px,py)
                elif L.get('perChar') and L.get('_m34') is not None and (pz or rx or ry):
                    m34=L['_m34']; q=T4(x0+x+adv/2+px,li*lead+y+py,pz)@R4('x',rx)@R4('y',ry)@R4('z',ro); m=np.linalg.inv(m34[:,[0,1,3]])@m34@q[:,[0,1,3]]; m=m/max(1e-9,np.abs(m).max()); a3=skia.Matrix(); a3.setAll(*[float(v) for v in m.flatten()]); cv.concat(a3); ro=0
                else: cv.translate(x0+x+adv/2+px,li*lead+y+py)
                if ro: cv.rotate(ro)
                if sx!=1 or sy!=1: cv.scale(sx,sy)
                b=skia.TextBlobBuilder(); b.allocRunPos(f,[g],[skia.Point(-adv/2-ax,-ay)]); cv.drawTextBlob(b.make(),0,0,pa); cv.restore()
            c1+=len(s); c2+=len(s.replace(' ','')); c3+=len(s.split())
    # ---- shapes
    @staticmethod
    def path(s):
        p=skia.Path(); V,I,O=s['vertices'],s['inTangents'],s['outTangents']; n=len(V)
        if not n: return p
        p.moveTo(*V[0])
        for i in range(1,n+(1 if s['closed'] else 0)):
            a,b=(i-1)%n,i%n; p.cubicTo(V[a][0]+O[a][0],V[a][1]+O[a][1],V[b][0]+I[b][0],V[b][1]+I[b][1],V[b][0],V[b][1])
        if s['closed']: p.close()
        return p
    @staticmethod
    def trim(paths,s,e,o):
        if s>e: s,e=e,s
        s,e=s/100+o/360,e/100+o/360
        if e-s>=.99999: return paths
        out=[]
        for p in paths:
            q=skia.Path(); pm=skia.PathMeasure(p,False)
            while True:
                L=pm.getLength()
                if L>0 and e-s>1e-6:
                    a=s%1; b=a+(e-s); 
                    if b<=1: pm.getSegment(a*L,b*L,q,True)
                    else: pm.getSegment(a*L,L,q,True); pm.getSegment(0,(b-1)*L,q,True)
                if not pm.nextContour(): break
            out.append(q)
        return out
    def shapes(R,cv,g,t,alpha):
        paths=[]; paints=[]
        for it in g['list']:
            k=it['kids']; m=it['mn']; q=lambda n:R.v(k[n],t)
            if not it.get('on',True): continue
            if m=='ADBE Vector Group':
                T=k['ADBE Vector Transform Group']['kids']; h=lambda n:R.v(T[n],t); a,p,s,r,o=h('ADBE Vector Anchor'),h('ADBE Vector Position'),h('ADBE Vector Scale'),h('ADBE Vector Rotation'),h('ADBE Vector Group Opacity')
                def grp(a=a,p=p,s=s,r=r,o=o,k=k):
                    cv.save(); cv.translate(*p); cv.rotate(r); cv.scale(s[0]/100,s[1]/100); cv.translate(-a[0],-a[1])
                    lay=o<99.9 and sum(x['mn'].startswith('ADBE Vector Graphic') for x in k['ADBE Vectors Group']['list'])>1
                    if lay: cv.saveLayer(None,skia.Paint(Alphaf=o/100*alpha)); R.shapes(cv,k['ADBE Vectors Group'],t,1); cv.restore()
                    else: R.shapes(cv,k['ADBE Vectors Group'],t,alpha*o/100)
                    cv.restore()
                if s[0] and s[1] and o>0: paints.append(grp)
            elif m=='ADBE Vector Shape - Rect':
                s,p,r=q('ADBE Vector Rect Size'),q('ADBE Vector Rect Position'),q('ADBE Vector Rect Roundness'); r=min(r,s[0]/2,s[1]/2); P=skia.Path(); w,h=max(0,s[0]),max(0,s[1]); P.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(p[0]-w/2,p[1]-h/2,w,h),r,r)); paths.append(P)
            elif m=='ADBE Vector Shape - Ellipse':
                s,p=q('ADBE Vector Ellipse Size'),q('ADBE Vector Ellipse Position'); P=skia.Path(); P.addOval(skia.Rect.MakeXYWH(p[0]-s[0]/2,p[1]-s[1]/2,s[0],s[1])); paths.append(P)
            elif m=='ADBE Vector Shape - Group': paths.append(R.path(q('ADBE Vector Shape')))
            elif m=='ADBE Vector Shape - Star':
                n=int(q('ADBE Vector Star Points')); ro,ri=q('ADBE Vector Star Outer Radius'),q('ADBE Vector Star Inner Radius'); po,pi=q('ADBE Vector Star Outer Roundess')/100,q('ADBE Vector Star Inner Roundess')/100; rot=math.radians(q('ADBE Vector Star Rotation')); V=[];I=[];O=[]; kk=math.pi/n
                for i in range(2*n):
                    a=-math.pi/2+rot+i*kk; r=ri if i%2 else ro; c=(pi if i%2 else po)*r*kk*.55*1.6; V.append([math.cos(a)*r,math.sin(a)*r]); I.append([math.sin(a)*c,-math.cos(a)*c]); O.append([-math.sin(a)*c,math.cos(a)*c])
                paths.append(R.path(dict(vertices=V,inTangents=I,outTangents=O,closed=True)))
            elif m=='ADBE Vector Filter - Trim': paths[:]=R.trim(paths,q('ADBE Vector Trim Start'),q('ADBE Vector Trim End'),q('ADBE Vector Trim Offset'))
            elif m=='ADBE Vector Graphic - Fill':
                pa=skia.Paint(AntiAlias=True,Color4f=col(q('ADBE Vector Fill Color'),q('ADBE Vector Fill Opacity')/100*alpha)); eo=q('ADBE Vector Fill Rule')==2; P=skia.Path(); [P.addPath(x) for x in paths]; P.setFillType(skia.PathFillType.kEvenOdd if eo else skia.PathFillType.kWinding); paints.append(lambda P=P,pa=pa:cv.drawPath(nearclip(cv,P),pa))
            elif m=='ADBE Vector Graphic - Stroke':
                w=q('ADBE Vector Stroke Width')
                if w<=0: continue
                pa=skia.Paint(AntiAlias=True,Style=skia.Paint.kStroke_Style,StrokeWidth=w,Color4f=col(q('ADBE Vector Stroke Color'),q('ADBE Vector Stroke Opacity')/100*alpha)); pa.setStrokeCap([skia.Paint.kButt_Cap,skia.Paint.kRound_Cap,skia.Paint.kSquare_Cap][int(q('ADBE Vector Stroke Line Cap'))-1]); pa.setStrokeJoin([skia.Paint.kMiter_Join,skia.Paint.kRound_Join,skia.Paint.kBevel_Join][int(q('ADBE Vector Stroke Line Join'))-1])
                D=k['ADBE Vector Stroke Dashes']['list']; ds=[max(.1,R.v(x['p'],t)) for x in D if 'Dash' in x['mn'] or 'Gap' in x['mn']]
                if len(ds)==2: pa.setPathEffect(skia.DashPathEffect.Make(ds,0))
                P=skia.Path(); [P.addPath(x) for x in paths]; paints.append(lambda P=P,pa=pa:cv.drawPath(P,pa))
        for f in reversed(paints): f()
    # ---- effects
    def filt(R,L,t,k,box):
        f=None; fl=lambda s:max(0.,s*.3*k)
        for e in L['p'].get('ADBE Effect Parade',{}).get('list',[]):
            q=[R.v(x,t) for x in e['kids'].values()]; m=e['mn']
            if m=='ADBE Gaussian Blur 2':
                s=fl(q[0]); 
                if s>.05: f=IM.Blur(s if q[1]!=3 else 0,s if q[1]!=2 else 0,skia.TileMode.kClamp if q[2] else skia.TileMode.kDecal,f)
            elif m=='ADBE Camera Lens Blur':
                s=max(0.,q[0]*.5*k)
                if s>.05: f=IM.Blur(s,s,skia.TileMode.kDecal,f)
            elif m=='ADBE Easy Levels2':
                a,b=q[2],q[3]; tb=[int(255*min(1,max(0,(i/255-a)/max(.001,b-a)))**(1/max(.01,q[4]))+.5) for i in range(256)]; idt=list(range(256)); f=IM.ColorFilter(skia.TableColorFilter.MakeARGB(idt,tb,tb,tb),f)
            elif m=='ADBE Motion Blur':
                s=q[1]*.45*k; 
                if s>.05:
                    a=q[0]-90; r=skia.Matrix(); r.setRotate(a); ri=skia.Matrix(); ri.setRotate(-a); f=IM.MatrixTransform(r,SO,IM.Blur(s,.01,skia.TileMode.kDecal,IM.MatrixTransform(ri,SO,f))) if abs(a%180)>1 else IM.Blur(s,.01,skia.TileMode.kDecal,f)
            elif m=='ADBE Drop Shadow':
                a=math.radians(q[2]); c=skia.Color4f(*q[0][:3],q[1]/255).toColor(); f=(IM.DropShadowOnly if q[5] else IM.DropShadow)(math.sin(a)*q[3]*k,-math.cos(a)*q[3]*k,max(.01,fl(q[4])),max(.01,fl(q[4])),c,f)
            elif m=='ADBE Glo2':
                s=max(.1,q[2]*.35*k); th=q[1]/255; g=1/max(.05,1-th); lm=[.4*g,.4*g,.2*g]; M=[1,0,0,0,0, 0,1,0,0,0, 0,0,1,0,0, 0,0,0,min(3,q[3]),0]; b=IM.Blur(s,s,skia.TileMode.kDecal,IM.ColorFilter(skia.ColorFilters.Matrix(M),f)); f=IM.Xfermode(skia.BlendMode.kPlus,b,f)
            elif m=='ADBE Fill': f=IM.ColorFilter(skia.ColorFilters.Blend(skia.Color4f(*q[2][:3],1).toColor(),skia.BlendMode.kSrcIn),f)
            elif m=='ADBE Tint':
                a,b,x=q[0],q[1],q[2]/100; M=[]
                for i in range(3):
                    d=b[i]-a[i]; M+=[(.299*d)*x+(1-x)*(i==0),(.587*d)*x+(1-x)*(i==1),(.114*d)*x+(1-x)*(i==2),0,a[i]*x]
                f=IM.ColorFilter(skia.ColorFilters.Matrix(M+[0,0,0,1,0]),f)
            elif m=='ADBE Simple Choker': g=14; f=IM.ColorFilter(skia.ColorFilters.Matrix([1,0,0,0,0,0,1,0,0,0,0,0,1,0,0,0,0,0,g,-(.5+q[1]/100*.6)*g+.5]),f)
            elif m in('ADBE Turbulent Displace','ADBE Roughen Edges'):
                sz,am=(max(4,q[2]),q[1]) if m[5]=='T' else (12,q[2]*1.6); ev=q[5]/360 if m[5]=='T' else 0
                n=skia.PerlinNoiseShader.MakeFractalNoise(1/(sz*k*1.6),1/(sz*k*1.6),2,3+int(ev*7)); rec=skia.PictureRecorder(); c=rec.beginRecording(skia.Rect.MakeLTRB(*box)); c.drawPaint(skia.Paint(Shader=n)); f=IM.DisplacementMap(skia.ColorChannel.kR,skia.ColorChannel.kG,am*k*1.4,IM.Picture(rec.finishRecordingAsPicture()),f)
        return f
    # ---- content of one layer in its own space
    def content(R,cv,L,t,alpha,ctm):
        k=L['kind']
        if k=='text': R.text(cv,L,t,alpha)
        elif k=='shape': R.shapes(cv,L['p']['ADBE Root Vectors Group'],t,alpha)
        elif k=='solid':
            pa=skia.Paint(AntiAlias=True,Color4f=col(L['src']['solid'],alpha))
            for e in L['p']['ADBE Effect Parade']['list']:
                if e['mn']=='ADBE Ramp':
                    q=[R.v(x,t) for x in e['kids'].values()]; cs=[skia.Color4f(*q[1][:3],1).toColor(),skia.Color4f(*q[3][:3],1).toColor()]; A,B=skia.Point(*q[0]),skia.Point(*q[2])
                    pa.setShader(skia.GradientShader.MakeLinear([A,B],cs) if q[4]==1 else skia.GradientShader.MakeRadial(A,max(1,skia.Point.Distance(A,B)),cs)); pa.setDither(True); pa.setAlphaf(alpha)
            cl=L.get('_clip')
            if cl is None: cv.drawRect(skia.Rect.MakeWH(L['w'],L['h']),pa)
            else:  # cut away what lies behind the lens
                o=[(0,0),(L['w'],0),(L['w'],L['h']),(0,L['h'])]
                for a_,b_,c_ in (cl[0]-np.array([0,0,20]),*cl[1:]):
                    q=o; o=[]; d=[a_*x+b_*y+c_ for x,y in q]
                    for i in range(len(q)):
                        j=(i+1)%len(q)
                        if d[i]>=0: o.append(q[i])
                        if (d[i]>=0)!=(d[j]>=0): u=d[i]/(d[i]-d[j]); o.append((q[i][0]+(q[j][0]-q[i][0])*u,q[i][1]+(q[j][1]-q[i][1])*u))
                if len(o)>2: g=skia.Path(); g.addPoly([skia.Point(*x) for x in o],True); cv.drawPath(g,pa)
        elif k=='footage':
            im=R.image(L,t)
            if im: cv.drawImageRect(im,skia.Rect.MakeWH(L['w'],L['h']),SO,skia.Paint(AntiAlias=True,Alphaf=alpha))
        elif k=='comp':
            C=R.C[str(L['src']['comp'])]; tt=t-L['start']; wrap=alpha<.999
            if L['collapse']:
                if wrap: cv.saveLayer(None,skia.Paint(Alphaf=alpha))
                R.draw(cv,C,tt); 
                if wrap: cv.restore()
            else:
                # raster size follows the size on screen so nested scenes stay sharp
                j=min(2.,max(.05,ctm)); w,h=max(1,round(C['w']*j)),max(1,round(C['h']*j)); s=skia.Surface(w,h); c=s.getCanvas(); c.scale(w/C['w'],h/C['h']); R.draw(c,C,tt,s,(w/C['w'])); cv.drawImageRect(s.makeImageSnapshot(),skia.Rect.MakeWH(C['w'],C['h']),SO,skia.Paint(AntiAlias=True,Alphaf=alpha))
    def image(R,L,t):
        F=R.F[str(L['src']['foot'])]; p=F['file']
        if F['seq']: n=len(F['seq']); i=max(0,int((t-L['start'])*F['fps']+1e-3))%n; p=os.path.join(os.path.dirname(p),F['seq'][i])
        elif p.lower().endswith(('.mp4','.mov')):
            if p not in R.vid:
                d=tempfile.mkdtemp(prefix='mgv'); subprocess.run([ffmpeg(),'-v','error','-i',p,'-vf','scale=960:-2',d+'/%05d.jpg']); R.vid[p]=sorted(os.path.join(d,x) for x in os.listdir(d))
            fr=R.vid[p]; p=fr[min(len(fr)-1,max(0,int((t-L['start'])*F['fps'])))]
        if p not in R.img:
            if len(R.img)>60: R.img.pop(next(iter(R.img)))
            im=skia.Image.open(p); m=max(im.width(),im.height()); lim=2400*R.k+300
            if m>lim: im=im.resize(int(im.width()*lim/m),int(im.height()*lim/m),SO)
            R.img[p]=im.withDefaultMipmaps() if hasattr(im,'withDefaultMipmaps') else im
        return R.img[p]
    def masks(R,cv,L,t,k):
        ms=[m for m in L['p'].get('ADBE Mask Parade',{}).get('list',[]) if m['mode']!=6812]; 
        if not ms: return False
        return ms
    def one(R,cv,C,L,t,cam,k,asmatte=False):
        """draw one layer completely (transform, masks, effects, opacity) into cv, which is in comp space"""
        op=R.tr(L,'ADBE Opacity',t)/100
        if op<=.002 or L['kind'] in('null','camera','audio','light'): return
        n=1
        if L['mb'] and C['mb'] and R.ns>1:
            sh=C['sa']/360/C['fps']; p=C['sp']/360/C['fps']; M0,_=R.screen(C,L,t+p); M1,_=R.screen(C,L,t+p+sh); w,h=(L['w'],L['h']) if L['kind'] not in('text','shape') else (200,200)
            def pr(M):
                q=(M@np.array([[0,w,w,0],[0,0,h,h],[1,1,1,1.]])); return q[:2]/np.where(abs(q[2])<1e-6,1e-6,q[2])
            mv=np.abs(pr(M0)-pr(M1)).max()*k
            if mv>1.2: n=min(R.ns*4,max(4,int(mv/2.2)))
        nb=R.bounds(C,L,t,[(t,cam)] if n==1 else [(q,R.cam(C,q)) for q in (t+p,t+p+sh/2,t+p+sh)],k)
        if nb is False: return
        cv.save()
        if nb is not None: cv.clipRect(nb)
        if L['name'].startswith('side '): n=min(n,10); L['_tint']=R.light(C,L,t,None,k,cam,True)
        elif L['three']: L['_lm']=(t,R.light(C,L,t,R.screen(C,L,t,cam)[0],k,cam))
        if n>1:
            cv.saveLayer(None,None)
            for i in range(n):
                cv.saveLayer(None,skia.Paint(BlendMode=skia.BlendMode.kPlus,Alphaf=1/n)); R.body(cv,C,L,t,t+p+sh*(i+.5)/n,R.cam(C,t+p+sh*(i+.5)/n),k,op); cv.restore()
            cv.restore()
        else: R.body(cv,C,L,t,t,cam,k,op)
        cv.restore()
    def bounds(R,C,L,t,ts,k):
        """where the layer can touch the picture: None = anywhere, False = nowhere. Keeps the preview fast"""
        if L['adj'] or L['matte'] and not L['three']: return None
        if L['kind']=='text':
            d=R.v(L['p']['ADBE Text Properties']['kids']['ADBE Text Document'],t); z=d['fontSize']; ls=d['text'].replace('\x03','\r').replace('\n','\r').split('\r')
            if R.v(L['p']['ADBE Text Properties']['kids']['ADBE Text Path Options']['kids']['ADBE Text Path'],t): return None
            w=0
            for x in ls: g=R.shape(d['font'],x.upper() if d.get('allCaps') else x); w=max(w,(g[-1][1]+g[-1][3])*z+abs(d['tracking'])/1000*z*len(x) if g else 0)
            e=z*.25; far=False
            for S,pr in R.animators(L,t):
                on=not S or any(abs(Renderer.amount(q,i,8))>1e-3 for q in S for i in range(8)) or any(abs(q['s'])<100 and abs(q['e']-q['s'])>0 for q in S)
                if on and set(pr)-{'ADBE Text Opacity','ADBE Text Fill Color'}: far=True
            if far: return None
            x0={7413:0,7414:-w,7415:-w/2}[d['justification']]; lead=z*1.2 if d['autoLeading'] else d['leading']; B=(x0-e,-z*1.15,x0+w+e,lead*(len(ls)-1)+z*.4)
        elif L['kind'] in('solid','footage','comp') and L['three']: B=(0,0,L['w'],L['h'])
        else: return None
        if L['p'].get('ADBE Effect Parade',{}).get('list'): return None
        X=[]; pad=6/k
        for q,cam in ts:
            M,dep=R.screen(C,L,q,cam); c=M@np.array([[B[0],B[2],B[2],B[0]],[B[1],B[1],B[3],B[3]],[1,1,1,1.]])
            if L['three']:
                if (c[2]<=20).all(): continue
                if (c[2]<=20).any(): return None
                if cam[2]: pad=max(pad,3.2*max(cam[2][1]*abs(v-cam[2][0])/max(1,v)*.35 for v in c[2])/k+4)
            X.append(c[:2]/c[2])
        if not X: return False
        X=np.concatenate(X,1); a=X.min(1)-pad; b=X.max(1)+pad
        if b[0]<0 or b[1]<0 or a[0]>C['w'] or a[1]>C['h']: return False
        return skia.Rect.MakeLTRB(float(max(-50,a[0])),float(max(-50,a[1])),float(min(C['w']+50,b[0])),float(min(C['h']+50,b[1])))
    # ---- lamps and shadows of 3D layers
    def mat(R,L,n,t,d=0):
        g=L['p'].get('ADBE Material Options Group'); q=g and g['kids'].get(n); return R.v(q,t) if q else d
    def lamps(R,C,t):
        key=(id(C),t)
        if getattr(R,'_lk',None)==key: return R._lv
        A=[]
        for L in C['layers']:
            if L['kind']!='light' or not L['on'] or not (L['in']-1e-6<=t<L['out']-1e-6): continue
            g=L['p']['ADBE Light Options Group']['kids']; v=lambda n: R.v(g['ADBE '+n],t); P=np.eye(4); q=L['par']
            while q is not None: Q=C['layers'][q]; P=R.local(Q,t)@P; q=Q['par']
            I=v('Light Intensity')/100
            A.append(dict(ty=L['ltype'],c=np.array(v('Light Color')[:3])*I,on=I>.002,p=(P@np.array([*R.tr(L,'ADBE Position',t),1.]))[:3],a=(P@np.array([*R.tr(L,'ADBE Anchor Point',t),1.]))[:3],cone=v('Light Cone Angle')/2,fe=v('Light Cone Feather 2')/100,sh=v('Casts Shadows'),dk=v('Light Shadow Darkness')/100,df=v('Light Shadow Diffusion')))
        R._lk=key; R._lv=A; R._cast=[L for L in C['layers'] if L['three'] and L['on'] and L['kind'] not in('null','camera','light') and L['in']-1e-6<=t<L['out']-1e-6 and R.mat(L,'ADBE Casts Shadows',t)] if any(l['sh'] for l in A) else []
        return A
    def light(R,C,L,t,M,k,cam,one=False):
        A=R.lamps(C,t)
        if not A or not R.mat(L,'ADBE Accepts Lights',t,1): return None
        if one: M=np.eye(3)
        W,H=C['w'],C['h']; big=L['kind']=='solid' or R.mat(L,'ADBE Accepts Shadows',t); gw=54 if big else 14; gh=max(4,round(gw*H/W)); X,Y=np.meshgrid((np.arange(gw)+.5)*W/gw,(np.arange(gh)+.5)*H/gh); w=R.world(C,L,t)
        if one: gw=gh=1; X=np.zeros((1,1)); Y=np.zeros((1,1))-60
        try: q=np.linalg.inv(M)@np.stack([X.ravel(),Y.ravel(),np.ones(gw*gh)])
        except np.linalg.LinAlgError: return None
        ok=(M[2]@q)>0; z=np.where(abs(q[2])<1e-9,1e-9,q[2]); G=w[:3]@np.stack([q[0]/z,q[1]/z,np.zeros(gw*gh),np.ones(gw*gh)]); nv=np.cross(w[:3,0],w[:3,1]); nv=nv/(np.linalg.norm(nv)+1e-9); eye=np.linalg.inv(cam[1])[:3,3]
        if nv@(eye-w[:3,3])<0: nv=-nv
        am=R.mat(L,'ADBE Ambient Coefficient',t,100)/100; dc=R.mat(L,'ADBE Diffuse Coefficient',t,50)/100; sp=R.mat(L,'ADBE Specular Coefficient',t,50)/100; shn=2+R.mat(L,'ADBE Shininess Coefficient',t,5)*.6; sw,sh=max(2,int(W*k/2)),max(2,int(H*k/2)); S=skia.Surface(sw,sh) if not one else None; c=S.getCanvas() if S else None; S and c.clear(skia.ColorBLACK); full=skia.Rect.MakeWH(sw,sh)
        def img(v): a=np.concatenate([np.clip(v.reshape(gh,gw,3)/2,0,1)*255+.5,np.full((gh,gw,1),255.)],2).astype(np.uint8); return skia.Image.fromarray(a.copy(),colorType=skia.kRGBA_8888_ColorType)
        lin=skia.SamplingOptions(skia.CubicResampler.CatmullRom()); base=np.zeros((gw*gh,3)); rec=R.mat(L,'ADBE Accepts Shadows',t)
        for l in A:
            if not l['on']: continue
            if l['ty']==4415: base+=l['c']*am; continue
            d=l['p'][:,None]-G if l['ty']!=4412 else np.repeat((l['p']-l['a'])[:,None],gw*gh,1); d=d/(np.linalg.norm(d,axis=0)+1e-9); nl=nv@d; e=dc*np.clip(nl,0,1)
            if sp>0:
                rf=2*nl*nv[:,None]-d; vd=eye[:,None]-G; vd=vd/(np.linalg.norm(vd,axis=0)+1e-9); e=e+sp*np.where(nl>0,np.clip((rf*vd).sum(0),0,1)**shn,0)
            if l['ty']==4413:
                ax=l['a']-l['p']; ax=ax/(np.linalg.norm(ax)+1e-9); an=np.degrees(np.arccos(np.clip(-(ax@d),-1,1))); u=np.clip((l['cone']-an)/max(.5,l['cone']*l['fe']),0,1); e=e*u*u*(3-2*u)
            v=(e*ok)[:,None]*l['c']
            cs=[]
            if not one and rec and l['sh'] and v.max()>.004:
                wi=np.linalg.inv(w); lp=wi@np.array([*l['p'],1.])
                for K in R._cast:
                    if K is L: continue
                    B=wi@R.world(C,K,t); ce=B@np.array([K['w']/2 if K['kind']=='solid' else 0,K['h']/2 if K['kind']=='solid' else -10,0,1.]); f=ce[2]/lp[2] if abs(lp[2])>1e-6 else -1
                    if not -.02<f<.98: continue
                    B=B[:,[0,1,3]]; Hm=np.stack([lp[0]*B[2]-lp[2]*B[0],lp[1]*B[2]-lp[2]*B[1],B[2]-lp[2]*B[3]])*-np.sign(lp[2]); cs.append((K,M@Hm,1-abs(f)))
            if not cs: base+=v; continue
            T=skia.Surface(sw,sh); q=T.getCanvas(); q.drawImageRect(img(v),full,lin); q.saveLayer(None,skia.Paint(ColorFilter=skia.ColorFilters.Matrix([0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,l['dk'],0]),ImageFilter=IM.Blur(max(.1,l['df']*k*.12),max(.1,l['df']*k*.12),skia.TileMode.kDecal))); q.scale(sw/W,sh/H)
            for K,m,f in cs: q.save(); a=skia.Matrix(); a.setAll(*[float(x) for x in (m/max(1e-9,np.abs(m).max())).flatten()]); q.concat(a); R.content(q,K,t,R.tr(K,'ADBE Opacity',t)/100,1); q.restore()
            q.restore(); c.drawImage(T.makeImageSnapshot(),0,0,SO,skia.Paint(BlendMode=skia.BlendMode.kPlus))
        if one: return base[0]
        c.drawImageRect(img(base),full,lin,skia.Paint(BlendMode=skia.BlendMode.kPlus)); return S.makeImageSnapshot()
    def order(R,C,run,t,eye):
        """back to front. Walls and floors split the space: what lies behind a wall is drawn before it"""
        i=next((i for i,x in enumerate(run) if x[2]),None)
        if i is None: return [x[1] for x in sorted(run,key=lambda x:-x[0])]
        P=run[i]; w=P[3]; n=np.cross(w[:3,0],w[:3,1]); n=n/(np.linalg.norm(n)+1e-9); o=w[:3,3]; sg=1 if n@(eye-o)>0 else -1; rest=run[:i]+run[i+1:]; f=lambda x: sg*(n@(x[4]-o))
        return R.order(C,[x for x in rest if f(x)<-.5],t,eye)+[P[1]]+R.order(C,[x for x in rest if f(x)>=-.5],t,eye)
    def body(R,cv,C,L,t,tm,cam,k,op):
        M,dep=R.screen(C,L,tm,cam); vec=L['kind'] in('text','shape') or L['collapse']; sc=math.sqrt(abs(np.linalg.det(M[:2,:2]/(M[2,2] or 1)))) if abs(M[2,2])>1e-6 else 1
        if L['three'] and dep is not None:
            zc=dep[2,3] if L['kind'] in('text','shape') and not L['name'].startswith('doorway') else (dep[2]@np.array([[0,L['w'],L['w'],0],[0,0,L['h'],L['h']],[0,0,0,0],[1,1,1,1.]])).max() if L['kind']!='shape' else 99
            if zc<=5: return
            L['_clip']=(M[2],M[2]*C['w']*2+M[0],M[2]*C['w']*3-M[0],M[2]*C['h']*2+M[1],M[2]*C['h']*3-M[1]) if L['kind']=='solid' else None
        if L.get('perChar'): L['_m34']=np.array([[cam[0],0,C['w']/2,0],[0,cam[0],C['h']/2,0],[0,0,1,0]],float)@dep
        cv.save(); m3=skia.Matrix(); m3.setAll(*[float(x) for x in M.flatten()])
        dof=0
        if L['three'] and cam[2]:
            ctr=(dep@np.array([L['w']/2,L['h']/2,0,1]))[2] if not vec else dep[2,3]; dof=cam[2][1]*abs(ctr-cam[2][0])/max(1,ctr)*.35
        layers=0; lm=L['_lm'][1] if L['three'] and not L['name'].startswith('side ') and L.get('_lm',(None,))[0]==t else None
        if dof>.4: cv.saveLayer(None,skia.Paint(ImageFilter=IM.Blur(dof,dof,skia.TileMode.kClamp if L['kind']=='solid' else skia.TileMode.kDecal))); layers+=1
        kk=k if vec else k*sc; W,H=C['w'],C['h']; box=(-W*k,-H*k,2*W*k,2*H*k) if vec else (-50,-50,L['w']*kk*2+50,L['h']*kk*2+50)
        # filters run in device pixels, so distances are scaled by hand
        f=R.filt(L,t,1.0 if True else kk,box) if L['p'].get('ADBE Effect Parade',{}).get('list') else None
        if vec and f: cv.saveLayer(None,skia.Paint(ImageFilter=f)); layers+=1
        if lm is not None: cv.saveLayer(None,skia.Paint(ColorFilter=skia.ColorFilters.Matrix([2,0,0,0,0,0,2,0,0,0,0,0,2,0,0,0,0,0,1,0])))
        cv.save(); cv.concat(m3)
        if (not vec) and f: cv.saveLayer(None,skia.Paint(ImageFilter=f)); layers+=1
        ms=R.masks(cv,L,t,k)
        if ms: cv.saveLayer(None,None)
        R.content(cv,L,t,op,k*sc)
        if ms:
            cv.saveLayer(None,skia.Paint(BlendMode=skia.BlendMode.kDstIn))
            for m in ms:
                q=m['kids']; P=R.path(R.v(q['ADBE Mask Shape'],t)); fe=R.v(q['ADBE Mask Feather'],t)[0]; pa=skia.Paint(AntiAlias=True,Alphaf=R.v(q['ADBE Mask Opacity'],t)/100)
                if fe>.3: pa.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,fe*.32))
                if m.get('inv'): cv.drawColor(skia.ColorBLACK); pa.setBlendMode(skia.BlendMode.kDstOut)
                cv.drawPath(P,pa)
            cv.restore(); cv.restore()
        if (not vec) and f: cv.restore(); layers-=1
        cv.restore()
        if lm is not None: cv.drawPaint(skia.Paint(BlendMode=skia.BlendMode.kModulate,Shader=lm.makeShader(skia.TileMode.kClamp,skia.TileMode.kClamp,SO,skia.Matrix.Scale(C['w']/lm.width(),C['h']/lm.height())))); cv.restore()
        for _ in range(layers): cv.restore()
        cv.restore()
    def draw(R,cv,C,t,surf=None,k=None):
        k=k or R.k; Ls=C['layers']; cam=R.cam(C,t); order=[]; run=[]
        def flush():
            order.extend(R.order(C,list(run),t,np.linalg.inv(cam[1])[:3,3])); run.clear()
        for L in reversed(Ls):
            if not L['on'] or not (L['in']-1e-6<=t<L['out']-1e-6) or L['kind'] in('null','camera','audio','light'): continue
            if L['three']:
                if R.mat(L,'ADBE Casts Shadows',t)==2: continue
                w=R.world(C,L,t); q=L['kind'] in('solid','footage','comp'); g=w@np.array([L['w']/2 if q else 0,L['h']/2 if q else 0,0,1]); run.append(((cam[1]@g)[2],L,L['name'].startswith(('floor','wall','doorway')),w,g[:3]))
            else: flush(); order.append(L)
        flush()
        for L in order:
            if L['adj']:
                if surf is None: continue
                ns=[e for e in L['p']['ADBE Effect Parade']['list']]; op=R.tr(L,'ADBE Opacity',t)/100
                noise=[R.v(list(e['kids'].values())[0],t) for e in ns if e['mn'] in('ADBE Noise','ADBE Noise2')]; f=R.filt(L,t,k,(0,0,surf.width(),surf.height()))
                cv.save(); cv.resetMatrix()
                for e in ns:
                    if e['mn']!='CC Radial Fast Blur': continue
                    q=[R.v(x,t) for x in e['kids'].values()]; a=q[1]/100
                    if a<.004: continue
                    im=surf.makeImageSnapshot(); N=14; W2,H2=surf.width(),surf.height(); cx,cy=q[0][0]*W2/C['w'],q[0][1]*H2/C['h']
                    for i in range(N): z=1+a*.75*i/N; cv.save(); cv.translate(cx,cy); cv.scale(z,z); cv.translate(-cx,-cy); cv.drawImage(im,0,0,SO,skia.Paint(Alphaf=1/(i+1))); cv.restore()
                if f is not None: im=surf.makeImageSnapshot(); cv.saveLayer(None,skia.Paint(ImageFilter=f,Alphaf=op,BlendMode=skia.BlendMode.kSrc if op>.99 else skia.BlendMode.kSrcOver)); cv.drawImage(im,0,0); cv.restore()
                if noise: R.noise(cv,surf.width(),surf.height(),noise[0]*op,int(t*C['fps']))
                cv.restore(); continue
            b=BM.get(L['blend'],'kSrcOver'); mt=L['matte']; need=b!='kSrcOver' or mt
            if need: cv.saveLayer(None,skia.Paint(BlendMode=getattr(skia.BlendMode,b)))
            R.one(cv,C,L,t,cam,k)
            if mt:
                mL=Ls[mt[0]]; inv=mt[1] in(5014,5016); pa=skia.Paint(BlendMode=skia.BlendMode.kDstOut if inv else skia.BlendMode.kDstIn)
                if mt[1] in(5015,5016): pa.setColorFilter(skia.LumaColorFilter.Make())
                cv.saveLayer(None,pa)
                if mL['in']-1e-6<=t<mL['out']-1e-6: R.one(cv,C,mL,t,cam,k,True)
                cv.restore()
            if need: cv.restore()
    def noise(R,cv,w,h,amt,fr):
        r=np.random.RandomState(fr); n=(128+r.randn(h,w)*amt*2.0).clip(0,255).astype(np.uint8); a=np.dstack([n,n,n,np.full_like(n,255)]); im=skia.Image.fromarray(a.copy(),colorType=skia.kRGBA_8888_ColorType); cv.drawImage(im,0,0,SO,skia.Paint(BlendMode=skia.BlendMode.kOverlay))
    def frame(R,t,comp=None):
        C=R.C[str(comp or R.J['main'])]; w,h=int(round(C['w']*R.k/2)*2),int(round(C['h']*R.k/2)*2); s=skia.Surface(w,h); c=s.getCanvas(); c.clear(skia.Color4f(*C['bg'],1)); c.scale(w/C['w'],h/C['h']); R.draw(c,C,t,s,R.k); return s.makeImageSnapshot()
def ffmpeg():
    import shutil
    p=shutil.which('ffmpeg')
    if p: return p
    import imageio_ffmpeg; return imageio_ffmpeg.get_ffmpeg_exe()
