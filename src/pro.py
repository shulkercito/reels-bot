"""Estilo "pro": personajes articulados, objetos y escenarios con volumen, luces y sombras (todo por código, 0 EUR).

Se usa en las temáticas de config.PRO_CATEGORIES. La IA elige lugar, reparto, acciones y objetos de las listas de abajo
(ver prompt_rules / clean) y draw_shot() pinta el plano entero, con su cámara. Si algo no está dibujado aquí, se usa de
reserva el catálogo de criaturas o los iconos.
Origen de cada objeto: centro de su base en (0, 0), hacia arriba es negativo; tamaño aproximado 400 x 450.
"""
import math
import random

import cairo

W, H, FEET = 1080, 1920, 1335
INK = (.07, .06, .10)
T2 = 2 * math.pi
S, C = math.sin, math.cos
FONT = "DejaVu Sans"


def mix(a,b,k): return tuple(x+(y-x)*k for x,y in zip(a,b))
def li(c,k): return mix(c,(1,.97,.88),k)
def dk(c,k): return mix(c,(.10,.05,.22),k)
def ease(x): x=max(0,min(1,x)); return x*x*(3-2*x)
def lin(c,x0,y0,x1,y1,*st):
    g=cairo.LinearGradient(x0,y0,x1,y1)
    for i,s in enumerate(st): g.add_color_stop_rgba(i/(len(st)-1),*(s if len(s)==4 else s+(1,)))
    c.set_source(g)
def rad(c,x,y,r,*st):
    g=cairo.RadialGradient(x,y,0,x,y,r)
    for i,s in enumerate(st): g.add_color_stop_rgba(i/(len(st)-1),*s)
    c.set_source(g)
def glow(c,x,y,r,col,a):
    rad(c,x,y,r,col+(a,),col+(a*.35,),col+(0,)); c.arc(x,y,r,0,T2); c.fill()
def poly(c,pts,close=True):
    c.new_path(); c.move_to(*pts[0]); [c.line_to(*p) for p in pts[1:]]
    if close:c.close_path()
def smooth(c,pts):  # curva cerrada suave por los puntos
    n=len(pts); c.new_path(); c.move_to(*pts[0])
    for i in range(n):
        p0,p1,p2,p3=pts[i-1],pts[i],pts[(i+1)%n],pts[(i+2)%n]
        c.curve_to(p1[0]+(p2[0]-p0[0])/6,p1[1]+(p2[1]-p0[1])/6,p2[0]-(p3[0]-p1[0])/6,p2[1]-(p3[1]-p1[1])/6,*p2)
    c.close_path()
def ell(c,x,y,rx,ry,a=0):
    c.new_path(); c.save(); c.translate(x,y); c.rotate(a); c.scale(rx,ry); c.arc(0,0,1,0,T2); c.restore()
def vol(c,path,col,lw=9,d=16,rim=None,tex=None):
    """Volumen: degradado + sombra propia + luz de borde + contorno."""
    path(); x0,y0,x1,y1=c.path_extents(); c.save(); c.clip()
    lin(c,x0,y0,x1,y1,li(col,.30),col,dk(col,.38)); c.paint()
    if tex: tex()
    def crescent(dx,dy,color):
        c.save(); c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD); path(); p=c.copy_path(); c.new_path()
        c.translate(dx,dy); c.append_path(p); c.rectangle(x0-300,y0-300,x1-x0+600,y1-y0+600); c.set_source_rgba(*color); c.fill(); c.restore()
    crescent(-d,-d*1.1,dk(col,.7)+(.42,)); crescent(d*.45,d*.5,(rim or (1,1,.95))+(.38,)); c.restore()
    path(); c.set_source_rgb(*INK); c.set_line_width(lw); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()
def limb(c,pts,ws,col,lw=9,rim=None):
    """Extremidad articulada con grosor variable y luz lateral."""
    P=[]
    for i in range(len(pts)-1):
        n=max(16,int(math.dist(pts[i],pts[i+1])/max(2.2,min(ws[i],ws[i+1])*.22))); n=min(n,160)
        for k in range(n+(i==len(pts)-2)):
            u=k/n; P.append((pts[i][0]+(pts[i+1][0]-pts[i][0])*u,pts[i][1]+(pts[i+1][1]-pts[i][1])*u,ws[i]+(ws[i+1]-ws[i])*u))
    def run(g,dx,dy,color):
        c.new_path()
        for x,y,w in P: r=max(1,g(w)); c.new_sub_path(); c.arc(x+dx*w,y+dy*w,r,0,T2)
        c.set_source_rgba(*color); c.fill()
    run(lambda w:w+lw*.62,0,0,INK+(1,)); run(lambda w:w,0,0,dk(col,.42)+(1,)); run(lambda w:w*.80,-.17,-.17,col+(1,)); run(lambda w:w*.34,-.38,-.38,li(col,.34)+(1,))
    if rim: run(lambda w:w*.12,.72,.35,rim+(.8,))
def pt(p,a,l): return (p[0]+l*S(a),p[1]+l*C(a))
def shoe(c,p,a,col,f=1):
    c.save(); c.translate(*p); c.rotate(-a); c.scale(f,1)
    vol(c,lambda:smooth(c,[(-30,-26),(18,-30),(48,-2),(92,10),(94,38),(30,42),(-34,40)]),col,8,9)
    c.rectangle(-32,34,126,12); c.set_source_rgb(.95,.95,.97); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(5); c.stroke()
    for i in range(3): c.move_to(12+i*15,-16+i*9); c.line_to(30+i*15,-20+i*9); c.set_source_rgb(1,1,1); c.set_line_width(5); c.stroke()
    c.restore()
def hand(c,p,a,col,glove=False,open_=1,s=1):
    c.save(); c.translate(*p); c.rotate(-a); c.scale(s,s); w=17 if glove else 11
    for i,(o,l) in enumerate([(-.42,44),(-.14,54),(.14,54),(.40,46)]):
        q=(o*44,20); limb(c,[q,pt(q,o*open_,l*(.5+.5*open_))],[w,w*.85],col,7)
    limb(c,[(-22,2),pt((-22,2),-1.15,40)],[w,w*.8],col,7)
    vol(c,lambda:ell(c,0,8,33 if glove else 27,36 if glove else 30),col,7,9)
    if glove: vol(c,lambda:poly(c,[(-30,-34),(30,-34),(32,-8),(-32,-8)]),(.95,.95,.97),6,6)
    c.restore()
def ball(c,x,y,r,a):
    vol(c,lambda:ell(c,x,y,r,r),(.93,.94,.97),8,r*.22)
    c.save(); ell(c,x,y,r-4,r-4); c.clip(); c.translate(x,y); c.rotate(a)
    def pent(px,py,s,ro): poly(c,[(px+s*S(ro+k*T2/5),py-s*C(ro+k*T2/5)) for k in range(5)]); c.set_source_rgb(.13,.12,.2); c.fill()
    pent(0,0,r*.36,0)
    for k in range(5): q=k*T2/5; pent(r*.92*S(q),-r*.92*C(q),r*.34,q+math.pi); c.move_to(r*.36*S(q),-r*.36*C(q)); c.line_to(r*.7*S(q),-r*.7*C(q)); c.set_source_rgb(.3,.3,.4); c.set_line_width(4); c.stroke()
    c.restore(); glow(c,x-r*.35,y-r*.4,r*.5,(1,1,1),.6)
def vignette(c):
    g=cairo.RadialGradient(W/2,H*.48,500,W/2,H*.48,1250); g.add_color_stop_rgba(0,0,0,.05,0); g.add_color_stop_rgba(1,0,0,.05,.6); c.set_source(g); c.paint()
def o_monster(c,t,label=''):
    LV=(1,.45,.08)
    br=S(t*2.2); roar=ease((t-.5)/.3)*(1-ease((t-2.0)/.3)); sk=(9*S(t*61)*roar,7*C(t*53)*roar); RD=(.66,.11,.13)
    c.save(); c.translate(sk[0],-70+sk[1]); z=.60+.03*roar; c.scale(z,z)
    fl=.18*S(t*3.2)+.22*roar
    for s in (-1,1):
        c.save(); c.scale(s,1); c.translate(130,-560); c.rotate(-fl)
        tips=[(330,-330),(470,-90),(430,130),(300,260)]
        def wing(): 
            c.new_path(); c.move_to(0,0); c.curve_to(60,-200,190,-330,*tips[0])
            for a,b in zip(tips,tips[1:]): c.curve_to(a[0]*.86,a[1]*.8+40,b[0]*.80,b[1]-60,*b)
            c.curve_to(200,170,90,190,-10,170); c.close_path()
        vol(c,wing,(.42,.06,.16),10,20,LV)
        for q in tips: limb(c,[(40,-70),(q[0]*.55+10,q[1]*.6-50),q],[20,13,5],(.30,.05,.12),6)
        limb(c,[(0,20),(150,-250),tips[0]],[28,20,6],(.34,.06,.13),7); c.restore()
    for s in (-1,1):
        limb(c,[(s*110,-190),(s*175,-70),(s*150,40)],[105,72,56],RD,10,LV)
        for k in (-1,0,1): vol(c,lambda:poly(c,[(s*150+k*46-22,40),(s*150+k*46+22,40),(s*150+k*52+6,96)]),(.95,.88,.72),7,7)
    vol(c,lambda:smooth(c,[(-150,-150),(-190,-330),(-270,-520-8*br),(-170,-640-8*br),(0,-620),(170,-640-8*br),(270,-520-8*br),(190,-330),(150,-150),(0,-110)]),RD,11,34,LV)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    for s in (-1,1):
        ell(c,s*98,-500-6*br,92,66,s*.2); c.set_source_rgba(1,.55,.4,.20); c.fill(); c.move_to(s*14,-448); c.curve_to(s*80,-405,s*160,-420,s*196,-480); c.set_source_rgba(*INK,.55); c.set_line_width(10); c.stroke()
        for k in range(3): ell(c,s*50,-372+k*68,42,27); c.set_source_rgba(1,.5,.35,.17); c.fill_preserve(); c.set_source_rgba(*INK,.35); c.set_line_width(6); c.stroke()
    pw=.6+.4*S(t*5)
    for q in ([(0,-560),(-24,-500),(18,-450),(-10,-390),(14,-320)],[(18,-450),(80,-430),(110,-370)],[(-24,-500),(-90,-520),(-130,-470)],[(-10,-390),(-70,-350),(-90,-290)]):
        for w,col,a in ((26,LV,.25),(13,(1,.5,.1),.9),(5,(1,.95,.6),1)): poly(c,q,False); c.set_source_rgba(*col,a*(.6+.4*pw)); c.set_line_width(w); c.stroke()
    for s in (-1,1):
        u=.15*S(t*2.2+s)+.75*roar; e=(s*(400+20*roar),-400-120*u); h=(s*(400+40*u),-170-330*u)
        limb(c,[(s*235,-540),e,h],[88,64,58],RD,10,LV)
        vol(c,lambda:ell(c,h[0],h[1],66,60),RD,9,14,LV); ro=-1 if u>.45 else 1
        for k in range(4): x=h[0]+(k-1.5)*36; limb(c,[(x,h[1]+34*ro),(x+(k-1.5)*8,h[1]+74*ro)],[21,17],RD,7); vol(c,lambda:poly(c,[(x-15+(k-1.5)*8,h[1]+82*ro),(x+15+(k-1.5)*8,h[1]+82*ro),(x+(k-1.5)*16,h[1]+142*ro)]),(.95,.88,.72),6,6)
        for k in range(3): a=(s*(215+k*42),-618+k*16); vol(c,lambda:poly(c,[(a[0]-22,a[1]+10),(a[0]+22,a[1]+10),(a[0]+s*14,a[1]-62)]),(.95,.88,.72),7,8)
    c.translate(0,-700-10*br-22*roar); jaw=16+92*roar
    for s in (-1,1):
        hp=[(s*95,-90),(s*190,-130),(s*250,-215),(s*225,-330)]; P=[]
        for k in range(25): u=k/24; q=[(1-u)**3,3*u*(1-u)**2,3*u*u*(1-u),u**3]; P.append((sum(a*p[0] for a,p in zip(q,hp)),sum(a*p[1] for a,p in zip(q,hp))))
        limb(c,P,[46*(1-k/25)+3 for k in range(25)],(.80,.70,.55),9,LV)
        for k in range(3,20,3): x,y=P[k]; r=44*(1-k/25); c.arc(x,y,r*.9,.2,1.7); c.set_source_rgba(.25,.12,.12,.6); c.set_line_width(6); c.stroke()
        vol(c,lambda:poly(c,[(s*128,-20),(s*225,-66),(s*140,46)]),RD,9,10,LV)
    vol(c,lambda:smooth(c,[(-104,40),(-118,70+jaw),(-60,128+jaw),(0,140+jaw),(60,128+jaw),(118,70+jaw),(104,40)]),RD,10,18,LV)
    smooth(c,[(-88,38),(-92,66+jaw*.8),(0,98+jaw),(92,66+jaw*.8),(88,38),(0,30)]); c.save(); c.clip(); lin(c,0,20,0,130+jaw,(.12,.01,.05),(.55,.08,.05),(1,.55,.10)); c.paint()
    ell(c,0,104+jaw,52,34); c.set_source_rgb(.86,.27,.30); c.fill(); c.restore()
    for k in range(6): x=-70+k*28; vol(c,lambda:poly(c,[(x-14,84+jaw-abs(k-2.5)*7),(x+14,84+jaw-abs(k-2.5)*7),(x,48+jaw-abs(k-2.5)*7)]),(1,.96,.84),5,5)
    vol(c,lambda:smooth(c,[(-125,-60),(-90,-122),(0,-138),(90,-122),(125,-60),(132,20),(96,60),(0,46),(-96,60),(-132,20)]),RD,11,24,LV)
    for k in range(7): x=-78+k*26; h=64 if k in (1,5) else 38; vol(c,lambda:poly(c,[(x-15,44),(x+15,44),(x,44+h)]),(1,.96,.84),5,5)
    for s in (-1,1):
        glow(c,s*56,-28,90,(1,.75,.15),.55+.3*roar); poly(c,[(s*18,-12),(s*98,-58),(s*88,-8),(s*44,8)]); lin(c,0,-58,0,8,(1,1,.75),(1,.72,.10)); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(8); c.stroke()
        ell(c,s*60+4*S(t*1.7),-24,5,18); c.set_source_rgb(*INK); c.fill(); limb(c,[(s*8,-26),(s*112,-88)],[17,13],dk(RD,.25),7)
        ell(c,s*20,28,9,6); c.set_source_rgb(*INK); c.fill()
    c.restore()
def o_arcade(c,t,label=''):
    c.save(); c.scale(.74,.74); c.translate(-10,0)
    PU=(.40,.16,.72); side=[(170,0),(170,-420),(215,-470),(150,-560),(150,-930),(200,-1040),(200,-1090)]; dx,dy=95,-46
    vol(c,lambda:poly(c,side+[(x+dx,y+dy) for x,y in side[::-1]]),dk(PU,.35),9,14)
    vol(c,lambda:poly(c,[(-190,0),(170,0),(170,-420),(-190,-420)]),PU,9,16)
    for k,col in enumerate(((1,.80,.20),(1,.42,.30),(.95,.25,.60))): poly(c,[(-190,-60-k*52),(170,-250-k*52),(170,-212-k*52),(-190,-22-k*52)]); c.set_source_rgb(*col); c.fill()
    poly(c,[(-190,0),(170,0),(170,-420),(-190,-420)]); c.set_source_rgb(*INK); c.set_line_width(9); c.stroke()
    vol(c,lambda:poly(c,[(-75,-60),(55,-60),(55,-230),(-75,-230)]),(.24,.23,.33),7,9)
    for x in (-42,22): vol(c,lambda:poly(c,[(x-19,-150),(x+19,-150),(x+19,-205),(x-19,-205)]),(.85,.20,.22),5,5); c.rectangle(x-3,-196,6,34); c.set_source_rgb(1,.9,.6); c.fill()
    vol(c,lambda:poly(c,[(-190,-560),(150,-560),(150,-930),(-190,-930)]),(.10,.09,.16),9,10)
    sx,sy,sw,sh=-160,-905,280,315; c.save(); c.rectangle(sx,sy,sw,sh); c.clip(); lin(c,0,sy,0,sy+sh,(.02,.03,.16),(.07,.05,.30)); c.paint(); r=random.Random(4)
    for i in range(40): c.rectangle(sx+r.uniform(0,sw),sy+(r.uniform(0,sh)+t*r.uniform(30,110))%sh,3,3); c.set_source_rgba(1,1,1,.8); c.fill()
    pat=["00100100","01111110","11011011","11111111","10100101"]; ox=22*S(t*2)
    shipx=sx+sw/2-20+75*S(t*1.9); sho=(t*2.2)%1
    for ry in range(3):
        for rx in range(5):
            X,Y=sx+32+rx*46+ox,sy+36+ry*44; dead=(int(t*2.2)>ry*5+rx+0) and ry==2
            if dead: continue
            for j,row in enumerate(pat):
                for i,q in enumerate(row):
                    if q=='1': c.rectangle(X+i*4,Y+j*4,4,4)
            c.set_source_rgb(*[(1,.35,.5),(1,.85,.3),(.4,1,.7)][ry]); c.fill()
    c.rectangle(shipx+17,sy+sh-60-sho*190,6,20); c.set_source_rgb(1,1,.6); c.fill(); poly(c,[(shipx,sy+sh-22),(shipx+20,sy+sh-54),(shipx+40,sy+sh-22)]); c.set_source_rgb(.35,.85,1); c.fill()
    for y in range(0,sh,6): c.rectangle(sx,sy+y,sw,2); c.set_source_rgba(0,0,0,.28); c.fill()
    poly(c,[(sx,sy),(sx+110,sy),(sx+10,sy+sh),(sx,sy+sh)]); c.set_source_rgba(1,1,1,.10); c.fill(); c.restore(); c.rectangle(sx,sy,sw,sh); c.set_source_rgb(*INK); c.set_line_width(10); c.stroke()
    vol(c,lambda:poly(c,[(-190,-420),(170,-420),(215,-470),(150,-560),(-190,-560),(-235,-470)]),(.20,.18,.30),9,12)
    j=.35*S(t*6); limb(c,[(-120,-490),(-120+60*S(j),-490-62)],[9,8],(.6,.6,.68),6); vol(c,lambda:ell(c,-120+66*S(j),-566,25,25),(.92,.15,.20),7,9)
    for i,col in enumerate(((1,.8,.2),(.3,.9,.5),(.3,.6,1),(1,.35,.6))): dn=6 if int(t*7+i)%4==0 else 0; vol(c,lambda:ell(c,10+i*42,-492-(i%2)*16+dn,18,12),col,6,5)
    f=.85+.15*S(t*9); glow(c,-5,-1010,420,(1,.55,.85),.28*f); vol(c,lambda:poly(c,[(-190,-930),(150,-930),(200,-1040),(200,-1090),(-235,-1090),(-235,-1040)]),(1,.80,.25),9,12)
    c.select_font_face('DejaVu Sans',0,1); c.set_font_size(62); s='RETRO X'; e=c.text_extents(s); c.move_to(-18-e.width/2,-985); c.text_path(s); c.set_source_rgb(*INK); c.set_line_width(14); c.stroke_preserve(); c.set_source_rgb(1,.25,.45); c.fill()
    c.restore()

def text(c,s,x,y,size,col=(1,1,1),line=None,lw=10,maxw=None):
    c.select_font_face(FONT,0,1); c.set_font_size(size); e=c.text_extents(s)
    if maxw and e.width>maxw: size*=maxw/e.width; c.set_font_size(size); e=c.text_extents(s)
    c.new_path(); c.move_to(x-e.width/2-e.x_bearing,y-e.height/2-e.y_bearing); c.text_path(s)
    if line: c.set_source_rgb(*line); c.set_line_width(lw); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke_preserve()
    c.set_source_rgb(*col); c.fill()
def box(c,x,y,w,h,col,r=14,lw=9,d=12,tex=None):
    def p():
        c.new_path(); c.arc(x+w-r,y+r,r,-math.pi/2,0); c.arc(x+w-r,y+h-r,r,0,math.pi/2); c.arc(x+r,y+h-r,r,math.pi/2,math.pi); c.arc(x+r,y+r,r,math.pi,1.5*math.pi); c.close_path()
    vol(c,p,col,lw,d,tex=tex)
def flat(c,pts,col): poly(c,pts); c.set_source_rgb(*col); c.fill()

# ------------------------------------------------------------------ personajes
SKIN={'clara':(.97,.79,.66),'media':(.90,.68,.50),'morena':(.72,.48,.33),'oscura':(.45,.29,.21)}
HAIR={'negro':(.10,.09,.13),'castano':(.30,.18,.11),'rubio':(.88,.68,.30),'pelirrojo':(.76,.33,.13),'gris':(.60,.61,.66),'blanco':(.92,.92,.95)}
COLORS={'rojo':(.86,.16,.20),'azul':(.18,.40,.90),'azul_oscuro':(.12,.18,.42),'celeste':(.45,.74,.96),'blanco':(.94,.95,.98),'negro':(.16,.16,.22),'verde':(.13,.62,.33),'amarillo':(1,.80,.15),'naranja':(.98,.52,.10),'morado':(.50,.24,.78),'rosa':(.96,.42,.66),'gris':(.55,.57,.65),'marron':(.48,.31,.20),'granate':(.55,.09,.20)}
HAIRSTYLES=('corto','largo','rizado','calvo','gorra','mono')
_k=lambda **a:a
ROLES={'futbolista':_k(shirt='rojo',short='blanco',sock='rojo',shoe=(.95,.80,.15),num='10'),'portero':_k(shirt='naranja',short='negro',sock='naranja',shoe='rojo',glove=(.55,.90,.22),long=1,num='1'),
 'arbitro':_k(shirt='amarillo',short='negro',sock='negro',shoe='negro',whistle=1),'entrenador':_k(shirt='azul_oscuro',pants=1,short='azul_oscuro',shoe='blanco',long=1,zip=1),
 'directivo':_k(shirt='negro',pants=1,short='negro',shoe='negro',long=1,suit='rojo'),'programador':_k(shirt='morado',pants=1,short='azul_oscuro',shoe='blanco',long=1,hood=1),
 'jugador':_k(shirt='azul',short='gris',sock='blanco',shoe='blanco',band='amarillo'),'aficionado':_k(shirt='blanco',pants=1,short='azul_oscuro',shoe='rojo',scarf='rojo',long=1),
 'periodista':_k(shirt='celeste',pants=1,short='marron',shoe='marron',long=1,suit='azul_oscuro'),'nino':_k(shirt='verde',short='azul_oscuro',sock='blanco',shoe='rojo',small=.80),
 'cientifico':_k(shirt='blanco',pants=1,short='gris',shoe='negro',long=1,coat=1),'policia':_k(shirt='azul_oscuro',pants=1,short='azul_oscuro',shoe='negro',long=1,badge=1,cap='azul_oscuro'),
 'trabajador':_k(shirt='naranja',pants=1,short='azul_oscuro',shoe='marron',cap='amarillo'),'rey':_k(shirt='granate',pants=1,short='morado',shoe='marron',long=1,crown=1,cape=1),
 'caballero':_k(shirt='gris',pants=1,short='gris',shoe='gris',long=1,armor=1),'persona':_k(shirt='verde',pants=1,short='azul_oscuro',shoe='blanco')}
def col(v,d='azul'): return v if isinstance(v,tuple) else COLORS.get(v,COLORS[d])

def outfit(p):
    """De la ficha que escribe la IA ({role, skin, hair, ...}) a los colores y prendas que usa human()."""
    r=ROLES.get(p.get('role'),ROLES['persona']); O={k:(col(v) if k in('shirt','short','sock','shoe','suit','scarf','band','cap') else v) for k,v in r.items()}
    O['skin']=SKIN.get(p.get('skin'),SKIN['clara']); O['hair']=HAIR.get(p.get('hair'),HAIR['castano']); O['eye']=(.28,.20,.13)
    O['style']=p.get('style') if p.get('style') in HAIRSTYLES else 'corto'
    if p.get('shirt') in COLORS: O['shirt']=COLORS[p['shirt']]; O['sock']=O['shirt'] if 'sock' in O and p.get('role') in('futbolista','portero') else O.get('sock')
    if p.get('shorts') in COLORS: O['short']=COLORS[p['shorts']]
    n=str(p.get('number') or '').strip()
    if 'num' in O and n.isdigit() and len(n)<=2: O['num']=n
    O['beard']=p.get('beard') if p.get('beard') in('barba','bigote') else ''; O['glasses']=bool(p.get('glasses')); O['fem']=p.get('sex')=='f'
    if O.get('pants'): O['sock']=O['short']
    return O

MOUTH={'joy','laugh'}
def head(c,p,a,t,O,mood='neutral',look=(0,0),talk=True):
    sk,hr=O['skin'],O['hair']; st=O['style']; c.save(); c.translate(*p); c.rotate(a); w=6*S(t*7)
    if st=='largo':
        e=128 if O['fem'] else 74
        for x0,x1 in((-52,-96),(-34,-66),(46,58),(58,88)): limb(c,[(x0,-60),(x0*1.35,10),(x1+w*.5,e+10*S(x0))],[26,25,8],dk(hr,.2),8)
    if st=='mono': vol(c,lambda:ell(c,-30,-118,36,32),hr,8,9)
    if not O.get('armor'): vol(c,lambda:ell(c,-70,8,17,24),sk,7,7)
    vol(c,lambda:smooth(c,[(-66,-52),(0,-88),(66,-52),(72,10),(46,66),(4,86),(-42,66),(-70,12)]),sk,9,15)
    glow(c,46,30,26,(.95,.35,.30),.26); glow(c,-28,32,26,(.95,.35,.30),.26)
    if not O['fem'] and not O['beard'] and not O.get('small') and st in('largo','mono','calvo'): glow(c,6,70,46,dk(hr,.4),.38)
    if O['beard']=='barba': vol(c,lambda:smooth(c,[(-70,2),(-52,22),(-14,34),(16,28),(48,34),(70,6),(62,66),(8,104),(-48,74)]),hr,8,9)
    big=1.28 if mood=='shock' else 1; bl=.1 if (t*0.37)%1<.04 and mood!='shock' else 1
    if mood in('laugh',): bl=.12
    for ex in (-16,42):
        c.save(); ell(c,ex,-4,17*big,21*bl*big); c.set_source_rgb(1,1,1); c.fill_preserve(); c.clip()
        q=8 if mood=='shock' else 11; ell(c,ex+4+look[0],-1+look[1],q,q*1.2); c.set_source_rgb(*O['eye']); c.fill(); ell(c,ex+5+look[0],look[1],q*.55,q*.65); c.set_source_rgb(*INK); c.fill(); ell(c,ex+look[0],-6+look[1],3.6,4.2); c.set_source_rgb(1,1,1); c.fill(); c.restore()
        ell(c,ex,-4,17*big,21*bl*big); c.set_source_rgb(*INK); c.set_line_width(5); c.stroke()
        if O['fem']: c.set_line_width(5); c.move_to(ex+(14 if ex>0 else -14),-14); c.line_to(ex+(27 if ex>0 else -27),-23); c.stroke()
    B={'focus':8,'angry':13,'joy':-8,'laugh':-10,'shock':-20,'sad':-13,'think':3}.get(mood,-3); up=-12 if mood=='shock' else 0
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_source_rgb(*dk(hr,.3)); c.set_line_width(8 if O['fem'] else 11)
    c.move_to(-34,-36-B*.4+up); c.line_to(-4,-34+B+up*.4); c.stroke(); c.move_to(26,-34+(B if mood!='think' else -14)+up*.4); c.line_to(58,-38-B*.4+up); c.stroke()
    c.move_to(16,8); c.curve_to(30,14,30,28,14,27); c.set_source_rgb(*dk(sk,.45)); c.set_line_width(5); c.stroke()
    if O['beard']: vol(c,lambda:smooth(c,[(-22,46),(-4,33),(14,37),(32,33),(52,45),(32,48),(14,45),(-4,49)]),hr,5,5)
    op=(.35+.65*abs(S(t*11)*S(t*4.3+1))) if talk else .3
    if mood in('joy','laugh'): m=[(-16,42),(14,45),(46,40),(40,62),(14,80 if mood=='laugh' else 74),(-10,62)]
    elif mood=='shock': m=[(0,42),(16,38),(32,42),(36,60),(16,78),(-4,60)]
    elif mood in('sad','angry'): h=8+16*op; m=[(-8,58),(16,48),(40,56),(36,58+h*.6),(16,54+h),(-4,60+h*.6)]
    else: h=7+24*op; m=[(-8,48),(14,46),(36,46),(32,48+h*.7),(14,50+h),(-4,50+h*.6)]
    M=lambda:smooth(c,m); M(); c.save(); c.set_source_rgb(.38,.05,.10); c.fill_preserve(); c.clip(); c.rectangle(-20,30,80,18 if mood in MOUTH else 22); c.set_source_rgb(1,1,1); c.fill(); ell(c,14,82,22,14); c.set_source_rgb(.93,.40,.42); c.fill(); c.restore(); M(); c.set_source_rgb(*INK); c.set_line_width(5); c.stroke()
    if O['glasses']:
        for ex in(-16,44): c.new_path(); ell(c,ex,-3,27,26); c.set_source_rgba(.7,.9,1,.22); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(7); c.stroke()
        c.move_to(11,-4); c.line_to(17,-4); c.move_to(-43,-6); c.line_to(-68,-2); c.stroke()
    if O.get('armor'):
        vol(c,lambda:smooth(c,[(-82,40),(-90,-50),(-40,-118),(30,-118),(86,-60),(84,-30),(-20,-34),(-40,-20),(-46,60)]),(.66,.70,.80),9,14); limb(c,[(0,-112),(-40,-160),(-110,-150+w)],[12,18,8],(.86,.16,.20),7)
    elif st=='rizado':
        for x,y,r in((-70,-20,26),(-72,-58,30),(-44,-92,32),(-6,-106,34),(34,-100,32),(66,-72,28),(76,-40,20)): vol(c,lambda:ell(c,x+w*.3,y,r,r),hr,8,8)
    elif st=='largo':
        vol(c,lambda:smooth(c,[(6,-84),(-20,-62),(-52,-40),(-66,14),(-78,52),(-98,30),(-92,-50),(-62,-104),(-6,-122)]),hr,9,11)
        vol(c,lambda:smooth(c,[(2,-90),(34,-66),(62,-40),(70,8),(80,34),(94,10),(88,-52),(58,-102),(0,-122)]),hr,9,11)
        for s_ in(-1,1): c.move_to(s_*14,-104); c.curve_to(s_*50,-92,s_*74,-60,s_*80,-14); c.set_source_rgba(*li(hr,.45),.7); c.set_line_width(5); c.stroke()
    elif st in('corto','mono'):
        q=[(-76,14),(-86,-44),(-60,-98),(-6,-122),(48,-112),(84+w,-78),(70,-46),(36,-62),(4,-46),(-26,-60),(-48,-34),(-56,4)] if st=='corto' else [(-78,30),(-88,-44),(-58,-100),(0,-116),(56,-100),(82,-50),(76,-6),(56,-44),(16,-66),(-30,-52),(-54,-20)]
        vol(c,lambda:smooth(c,q),hr,9,12)
        for k in range(4): c.move_to(-56+k*30,-78-k*6); c.curve_to(-44+k*30,-100,-24+k*30,-104,-10+k*30,-92+k*4); c.set_source_rgba(*li(hr,.45),.7); c.set_line_width(5); c.stroke()
    elif st=='calvo': c.move_to(-34,-66); c.curve_to(-20,-80,0,-82,12,-80); c.set_source_rgba(1,1,1,.7); c.set_line_width(9); c.stroke()
    cp=O.get('cap') or (O['shirt'] if st=='gorra' else None)
    if cp: vol(c,lambda:smooth(c,[(-80,-28),(-78,-86),(-10,-124),(62,-96),(76,-44),(0,-52)]),cp,9,13); vol(c,lambda:smooth(c,[(10,-60),(76,-60),(128,-36),(80,-32),(14,-40)]),dk(cp,.2),8,6)
    if O.get('crown'): vol(c,lambda:poly(c,[(-66,-78),(-76,-150),(-36,-112),(0,-166),(36,-112),(76,-150),(66,-78)]),(1,.80,.20),9,10); [vol(c,lambda:ell(c,x,-92,9,9),(.9,.15,.3),4,4) for x in(-34,0,34)]
    c.restore()

def human(c,P,O,t,flip=False):
    """P: lean, arms[(hombro,codo)x2], legs[(cadera,rodilla)x2]. Origen en la cadera. Devuelve el punto de las manos."""
    a=P['lean']; neck=pt((0,0),math.pi-a,205); L,R=[(neck[0]+s*C(a)*62,neck[1]+24+s*S(a)*62) for s in(-1,1)]; hands=[None,None]; legc=O['short'] if O.get('pants') else O['skin']
    if O.get('cape'): w=14*S(t*3); vol(c,lambda:smooth(c,[(neck[0]-60,neck[1]+10),(neck[0]+60,neck[1]+10),(120+w,120),(130+w*2,262),(0,240),(-140+w*2,262),(-124+w,120)]),(.80,.12,.22),9,16)
    def leg(i,s):
        h=(s*30,0); k=pt(h,P['legs'][i][0],150); f=pt(k,P['legs'][i][1],150)
        limb(c,[h,k,f],[43,33,27] if O.get('pants') else [41,31,24],legc); mid=(k[0]*.75+f[0]*.25,k[1]*.75+f[1]*.25)
        if not O.get('pants'): limb(c,[mid,f],[31,26],O.get('sock') or O['skin']); limb(c,[h,((h[0]+k[0]*1.6)/2.6,(h[1]+k[1]*1.6)/2.6)],[47,48],O['short'])
        if O.get('armor'): vol(c,lambda:ell(c,k[0],k[1],36,34),(.70,.74,.84),7,9)
        shoe(c,f,P['legs'][i][1]*.6+P.get('foot',0),O['shoe'])
    slv=O.get('suit') or O['shirt']
    def arm(i,sh):
        e=pt(sh,P['arms'][i][0],112); h=pt(e,P['arms'][i][1],104); hands[i]=pt(e,P['arms'][i][1],122)
        limb(c,[e,h],[25,20],slv if O.get('long') else O['skin']); limb(c,[sh,e],[36,28],slv)
        if O.get('armor'): vol(c,lambda:ell(c,sh[0],sh[1],50,44),(.70,.74,.84),8,10)
        hand(c,h,P['arms'][i][1],O.get('glove',O['skin']),'glove' in O,P.get('open',.8),1.25 if 'glove' in O else 1)
    arm(1,R); leg(1,1); leg(0,-1); base=O['shirt']
    def tors():
        c.new_path(); c.save(); c.rotate(a); smooth(c,[(-60,14),(-66,-80),(-84,-178),(-40,-212),(0,-206),(40,-212),(84,-178),(66,-80),(60,14),(0,26)] if not O.get('coat') else [(-74,90),(-66,-80),(-84,-178),(-40,-212),(0,-206),(40,-212),(84,-178),(66,-80),(78,90),(0,100)]); c.restore()
    def tex():
        c.save(); c.rotate(a)
        if O.get('band'): c.set_source_rgb(*O['band']); c.rectangle(-100,-150,200,44); c.fill()
        if O.get('suit'):
            flat(c,[(-34,-215),(34,-215),(4,-70),(-4,-70)],(.96,.96,.99)); s=O['suit']
            flat(c,[(-90,-220),(-34,-215),(2,-66),(0,40),(-90,40)],s); flat(c,[(90,-220),(34,-215),(2,-66),(0,40),(90,40)],s)
            for k in(-1,1): poly(c,[(k*34,-215),(k*56,-150),(k*34,-138),(k*2,-66)]); c.set_source_rgb(*li(s,.16)); c.fill_preserve(); c.set_source_rgba(*INK,.7); c.set_line_width(4); c.stroke()
            flat(c,[(-9,-200),(9,-200),(13,-108),(0,-88),(-13,-108)],(.85,.16,.22))
        if O.get('coat'): flat(c,[(-30,-215),(30,-215),(0,-90)],(.35,.60,.85)); c.move_to(0,-90); c.line_to(0,100); c.set_source_rgba(*INK,.6); c.set_line_width(5); c.stroke()
        if O.get('zip'): c.move_to(0,-206); c.line_to(0,26); c.set_source_rgb(1,1,1); c.set_line_width(7); c.stroke()
        if O.get('hood'): smooth(c,[(-46,-60),(46,-60),(54,-6),(-54,-6)]); c.set_source_rgba(0,0,0,.18); c.fill(); [(c.move_to(x,-196),c.line_to(x,-140),c.set_source_rgb(1,1,1),c.set_line_width(6),c.stroke()) for x in(-18,18)]
        if O.get('badge'): text(c,'★',34,-140,52,(1,.82,.2),INK,5)
        if O.get('armor'): c.move_to(0,-200); c.line_to(0,20); c.move_to(-70,-90); c.curve_to(-30,-70,30,-70,70,-90); c.set_source_rgba(*INK,.5); c.set_line_width(6); c.stroke()
        if O.get('num'):
            c.save(); c.scale(-1 if flip else 1,1); text(c,O['num'],0,-72,96,(1,1,1) if sum(base)<2.3 else (.12,.14,.35),INK if sum(base)<2.3 else None,5); c.restore()
        c.set_source_rgba(0,0,0,.14); c.set_line_width(6)
        for y,k in((-20,1),(-60,-1)): c.move_to(k*62,y); c.curve_to(k*30,y+14,k*14,y+4,k*4,y+16); c.stroke()
        c.restore()
    vol(c,tors,base,9,18,tex=tex)
    limb(c,[pt(neck,-a,6),pt(neck,math.pi-a,34)],[27,25],O['skin'],8)
    if O.get('hood'): vol(c,lambda:smooth(c,[(neck[0]-66,neck[1]+14),(neck[0],neck[1]-22),(neck[0]+66,neck[1]+14),(neck[0],neck[1]+34)]),dk(base,.1),8,8)
    if O.get('scarf'): vol(c,lambda:smooth(c,[(neck[0]-60,neck[1]-6),(neck[0],neck[1]-22),(neck[0]+60,neck[1]-6),(neck[0]+44,neck[1]+28),(neck[0]-44,neck[1]+28)]),O['scarf'],8,8); limb(c,[(neck[0]+26,neck[1]+20),(neck[0]+34+6*S(t*4),neck[1]+130)],[20,22],O['scarf'],8)
    if O.get('whistle'): c.move_to(neck[0]-28,neck[1]); c.line_to(neck[0],neck[1]+80); c.line_to(neck[0]+28,neck[1]); c.set_source_rgb(*INK); c.set_line_width(5); c.stroke(); vol(c,lambda:ell(c,neck[0],neck[1]+88,17,12),(.8,.82,.88),5,5)
    n=P.get('nod',0); hp=pt(neck,math.pi-a+n*.4,98); head(c,hp,a+n,t,O,P.get('mood','neutral'),P.get('look',(0,0)),P.get('talk',True)); arm(0,L)
    return hands,hp

# ------------------------------------------------------------------ acciones (ángulos: 0 = abajo, + = derecha, pi = arriba)
def _p(L,R,l=((-.13,-.05),(.13,.05)),lean=0,mood='neutral',**k): return dict(arms=[L,R],legs=list(l),lean=lean,mood=mood,**k)
def _cyc(t,f,amp):
    q=t*f; L=[]
    for s in(0,math.pi): h=amp*S(q+s); L.append((h,h-amp*1.25*max(0,C(q+s+.5))-.08))
    return L
def act(name,t):
    b=S(t*2.6); q=S(t*9)
    if name=='hablar': return _p((-.35+.05*b,.45+.2*S(t*3.1)),(.55+.12*S(t*4),1.95+.35*S(t*5.3)),lean=.02*b)
    if name=='senalar': return _p((-.35,.55),(1.42+.06*q,1.55+.08*q),lean=.05,mood='joy',open=.35)
    if name=='pensar': return _p((-.25,1.35),(.60,-2.56),lean=-.03,mood='think',nod=-.08+.03*b,look=(3,-6),talk=False)
    if name=='celebrar': return _p((-2.35,-2.95+.2*q),(2.35,2.95-.2*q),((-.25,-.1),(.25,.1)),mood='joy',hop=70*abs(S(t*6.2)))
    if name=='reir': return _p((-.75,1.15),(.75,-1.15),lean=-.10+.03*S(t*22),mood='laugh',nod=-.12,hop=5*abs(S(t*22)))
    if name=='sorpresa': return _p((-2.0,2.23),(2.0,-2.23),((-.22,-.1),(.22,.1)),lean=.02*S(t*34)*math.exp(-t*2),mood='shock',hop=46*S(min(1,t/.32)*math.pi))
    if name=='triste': return _p((-.10,-.04),(.12,.05),lean=.10,mood='sad',nod=.20,look=(0,5),talk=False)
    if name=='enfadado': return _p((-.95,1.0),(2.05,2.75+.35*S(t*13)),lean=.07+.01*S(t*26),mood='angry',open=.15)
    if name=='encogerse': u=ease(t/.3); return _p((-.35-.5*u,-.4-1.6*u),(.35+.5*u,.4+1.6*u),mood='think',nod=.10)
    if name=='saludar': return _p((-.2,.1),(2.25,2.85+.4*S(t*9)),mood='joy',open=1)
    if name=='correr': return _p((.95*S(t*11),.95*S(t*11)+1.45),(-.95*S(t*11),-.95*S(t*11)+1.45),_cyc(t,11,.85),lean=.20,mood='focus',hop=20*abs(S(t*11)),run=1)
    if name=='caminar': return _p((.45*S(t*6),.45*S(t*6)+.35),(-.45*S(t*6),-.45*S(t*6)+.35),_cyc(t,6,.42),lean=.04,run=.4)
    if name=='chutar':
        u=ease(t/.38); v=ease((t-.45)/.16); w=ease((t-.8)/.5); hip=-.85*u+2.05*v-.85*w; kn=-1.75*u+2.95*v-.95*w
        return _p((-.9-.5*v,-1.2),(.8-.9*v,1.3-.8*v),((-.10-.12*v,-.05),(hip,kn)),lean=.12*u-.34*v+.2*w,mood='focus' if t<.9 else 'joy',kick=t-.56)
    if name=='parar':
        u=ease((t-.15)/.6); return _p((-2.2-.72*u,-2.75-.30*u),(2.2+.80*u,2.75+.32*u),((-.42-.1*u,.10-.75*u),(.42+.55*u,-.12-.55*u)),mood='focus' if t<1.1 else 'joy',dive=u,open=1-.5*u,nod=-.15*u,look=(5,-3))
    if name=='jugar': return _p((-.42,1.12+.05*S(t*17)),(.42,-1.12+.05*S(t*19)),lean=.05*S(t*2.2),mood='focus',nod=.10,look=(2,5),open=.3,pad=1)
    if name=='teclear': return _p((-.25,1.05+.12*S(t*21)),(.35,.95+.12*S(t*24)),lean=.05,mood='focus',nod=.05,open=.4,desk=1)
    if name=='levantar': return _p((-2.45,-3.0),(2.45,3.0),((-.2,-.08),(.2,.08)),mood='joy',hop=26*abs(S(t*5)),over=1,open=.5)
    if name=='tarjeta': u=ease(t/.25); return _p((-.35,.9),(.5+2.25*u,.8+2.25*u),lean=-.04,mood='angry',card=1,open=.2)
    if name=='telefono': return _p((-.3,.7),(1.0,-2.75),lean=.03*b,mood='neutral',phone=1)
    if name=='firmar': return _p((-.35,.9),(.25+.05*S(t*13),1.25+.10*S(t*17)),lean=.08,mood='joy',nod=.12,look=(3,6),desk=2)
    if name=='asustado': return _p((-1.1+.05*S(t*31),2.3),(1.1+.05*S(t*29),-2.3),((-.08,.10),(.08,-.10)),lean=-.10+.015*S(t*37),mood='shock')
    return _p((-.2+.03*b,.10),(.2-.03*b,-.10+.2),lean=.015*b)
ACTIONS=('hablar','senalar','pensar','celebrar','reir','sorpresa','triste','enfadado','encogerse','saludar','correr','caminar','chutar','parar','jugar','teclear','levantar','tarjeta','telefono','firmar','asustado','quieto')

def o_pad(c,t,label='',k=1):
    G=(.20,.20,.28); c.save(); c.scale(k,k)
    vol(c,lambda:smooth(c,[(-150,-60),(-120,-168),(-50,-176),(50,-176),(120,-168),(150,-60),(128,-6),(88,-30),(50,-78),(-50,-78),(-88,-30),(-128,-6)]),G,9,14)
    for a,b in((44,16),(16,44)): box(c,-86-a/2,-126-b/2,a,b,(.10,.10,.15),4,4,3)
    for x,y,q in((86,-146,(.3,.85,.5)),(104,-126,(.95,.3,.3)),(68,-126,(.3,.6,1)),(86,-106,(1,.8,.25))): vol(c,lambda:ell(c,x,y,10,10),q,4,4)
    for x in(-36,36): vol(c,lambda:ell(c,x+4*S(t*7+x),-96,20,18),(.12,.12,.18),6,6)
    c.restore()

def actor(c,x,name,O,t,k=1.12,flip=False,feet=FEET,obj=None,label=''):
    """Dibuja un personaje con su acción (y lo que lleva en la mano). Devuelve dónde le queda la cabeza."""
    k*=O.get('small',1)*(.84 if name=='levantar' else 1); P=act(name,t); lo=max(pt(pt((0,0),h,150),n,150)[1] for h,n in P['legs']); hy=-lo-38
    f=-1 if flip else 1; hop=P.get('hop',0); dv=P.get('dive'); dx=0
    if P.get('run'): dx=f*P['run']*(170*t-150)
    if name=='celebrar' or name=='levantar': pass
    c.save(); c.translate(x+dx+(f*150*dv if dv is not None else 0),feet+6); c.scale(1,.15); r=190*k*(1-.25*min(1,hop/80)); rad(c,0,0,r,(0,0,0,.5),(0,0,0,.32),(0,0,0,0)); c.arc(0,0,r,0,T2); c.fill(); c.restore()
    c.save(); c.translate(x+dx,feet); c.scale(f*k,k); c.translate(0,hy-hop)
    if P.get('desk'): c.translate(-40,-10)
    if dv is not None: c.translate(-90+190*dv,-200*S(min(1,dv)*math.pi*.62)); c.rotate(1.28*dv)
    if P.get('over'):
        c.save(); c.translate(0,-392); c.scale(.56,.56); OBJ.get(obj if obj in OBJ and obj not in BIG else 'trofeo',OBJ['trofeo'])(c,t,label); c.restore()
    hands,hp=human(c,P,O,t,flip); R=hands[1]
    if P.get('pad'): c.save(); c.translate(0,-52); o_pad(c,t,k=.62); c.restore()
    if P.get('card'): c.save(); c.translate(R[0]+6,R[1]-34); c.rotate(.12); box(c,-30,-52,60,84,(.90,.10,.16) if obj!='tarjeta_amarilla' else (1,.82,.12),7,7,7); c.restore()
    if P.get('phone'): c.save(); c.translate(R[0]-2,R[1]-6); c.rotate(-.25); box(c,-16,-44,32,82,(.15,.15,.22),7,6,5); c.restore()
    if dv is not None and dv>.55:
        g=((hands[0][0]+hands[1][0])/2,(hands[0][1]+hands[1][1])/2-14); ball(c,g[0],g[1],56,1)
    c.restore()
    if P.get('desk'):
        c.save(); c.translate(x+f*70,feet); c.scale(f*k*1.05,k*1.05); WD=(.55,.35,.21)
        for q in(-190,190): box(c,q-14,-250,28,250,dk(WD,.2),5,8,7)
        box(c,-235,-285,470,44,WD,8,9,8)
        if P['desk']==1: _monitor(c,t,60,-285,f)
        else: c.save(); c.translate(20,-287); c.transform(cairo.Matrix(1,0,-.4,.35,0,0)); box(c,-90,-110,180,120,(.97,.96,.92),5,6,4); [(c.rectangle(-66,-88+q*22,120-q*12,7),c.set_source_rgba(.2,.2,.4,.5),c.fill()) for q in range(4)]; c.restore()
        c.restore()
    if 'kick' in P:
        d=max(0,P['kick']); bx,by=x+f*k*(120+980*d),feet-58*k-f*0-(520*d-260*d*d)*k
        if -120<bx<W+160:
            for q in range(1,7): e=max(0,d-q*.018); c.arc(x+f*k*(120+980*e),feet-58*k-(520*e-260*e*e)*k,(50-5*q)*k,0,T2); c.set_source_rgba(1,1,1,.12 if d>0 else 0); c.fill()
            ball(c,bx,by,54*k,d*22)
        if 0<P['kick']<.22:
            for i in range(10): a=i*T2/10; z=P['kick']/.22; c.move_to(x+f*k*120+(70+60*z)*C(a),feet-70*k+(70+60*z)*S(a)); c.line_to(x+f*k*120+(100+110*z)*C(a),feet-70*k+(100+110*z)*S(a)); c.set_source_rgba(1,.95,.5,1-z); c.set_line_width(11); c.stroke()
    if dv is not None and dv<=.55: ball(c,x+f*(760-620*dv/.55),feet-560*k+60*dv,56*k,t*9)
    if dv is not None: return (x+f*k*150,feet-330*k)
    return (x+dx+f*k*hp[0],feet+k*(hy-hop+hp[1]))
def _monitor(c,t,x,y,f=1):
    box(c,x-24,y-46,48,46,(.3,.3,.38),4,7,6); box(c,x-125,y-222,250,180,(.18,.18,.25),12,9,10)
    c.save(); c.rectangle(x-108,y-206,216,146); c.clip(); lin(c,0,y-206,0,y-60,(.05,.09,.22),(.08,.16,.34)); c.paint(); r=random.Random(3)
    for i in range(9):
        w=r.uniform(50,150)*min(1,max(0,t*2.2-i*.18+1)); c.rectangle(x-96+r.choice((0,18,36)),y-196+i*15,w,7); c.set_source_rgb(*r.choice([(.4,1,.6),(.5,.8,1),(1,.8,.4),(1,.5,.7)])); c.fill()
    c.restore(); glow(c,x,y-130,210,(.4,.7,1),.16)

# ------------------------------------------------------------------ objetos
GOLD=(1,.78,.20); STEEL=(.70,.74,.84)
def o_ball(c,t,l=''): b=70*abs(S(t*4)); ball(c,0,-150-b,150,t*2)
def o_trofeo(c,t,l=''):
    for s in(-1,1): c.new_path(); c.save(); c.translate(s*112,-318); c.scale(1,1.25); c.arc(0,0,52,0,T2); c.restore(); c.set_source_rgb(*INK); c.set_line_width(38); c.stroke_preserve(); c.set_source_rgb(*dk(GOLD,.12)); c.set_line_width(20); c.stroke()
    box(c,-95,-62,190,62,(.30,.18,.14),8,9,10); box(c,-62,-50,124,34,GOLD,5,5,5); vol(c,lambda:poly(c,[(-28,-190),(28,-190),(46,-62),(-46,-62)]),GOLD,9,10)
    vol(c,lambda:smooth(c,[(-125,-410),(125,-410),(112,-270),(46,-186),(-46,-186),(-112,-270)]),GOLD,10,24); vol(c,lambda:ell(c,0,-408,126,26),dk(GOLD,.3),9,8); text(c,'1',0,-300,110,(1,.95,.7),dk(GOLD,.5),8)
    q=(t*.8)%1; c.save(); c.translate(-70+140*q,-380+60*q); k=S(q*math.pi); poly(c,[(0,-46*k),(9*k,-9*k),(46*k,0),(9*k,9*k),(0,46*k),(-9*k,9*k),(-46*k,0),(-9*k,-9*k)]); c.set_source_rgb(1,1,1); c.fill(); c.restore()
def o_bota(c,t,l=''):
    c.save(); c.translate(0,-60-10*S(t*3)); c.rotate(-.08); R_=(.90,.20,.25); vol(c,lambda:smooth(c,[(-170,-190),(-60,-200),(0,-110),(120,-70),(190,-20),(170,20),(-160,20),(-180,-60)]),R_,10,20)
    for x in(-140,-90,40,90,140): vol(c,lambda:poly(c,[(x-16,20),(x+16,20),(x+10,54),(x-10,54)]),(.92,.93,.97),6,5)
    for i in range(4): c.move_to(-34+i*30,-150+i*22); c.line_to(10+i*30,-172+i*22); c.set_source_rgb(1,1,1); c.set_line_width(11); c.set_line_cap(1); c.stroke()
    for k in range(3): poly(c,[(-120+k*34,-20),(-100+k*34,-20),(-70+k*34,-100),(-90+k*34,-100)]); c.set_source_rgb(1,1,1); c.fill()
    c.restore()
def o_camiseta(c,t,l=''):
    c.save(); c.translate(0,-30+8*S(t*2.4)); c.rotate(.03*S(t*2)); Q=(.18,.40,.90)
    vol(c,lambda:poly(c,[(-70,-400),(-150,-360),(-215,-240),(-150,-205),(-118,-250),(-122,0),(122,0),(118,-250),(150,-205),(215,-240),(150,-360),(70,-400),(0,-352)]),Q,10,22,tex=lambda:[(c.rectangle(x,-420,36,440),c.set_source_rgba(1,1,1,.9),c.fill()) for x in(-90,-18,54)]); text(c,(l or '10')[:8],0,-180,150,(.95,.15,.22),(1,1,1),16,210); c.restore()
def _card(q):
    def f(c,t,l=''): c.save(); c.translate(0,-230+12*S(t*3)); c.rotate(.12+.05*S(t*2)); box(c,-105,-155,210,310,q,18,10,20); poly(c,[(-105,-60),(105,-155),(105,-100),(-105,0)]); c.set_source_rgba(1,1,1,.16); c.fill(); c.restore()
    return f
def o_silbato(c,t,l=''):
    c.save(); c.translate(0,-190); c.rotate(-.12+.05*S(t*20)); box(c,20,-86,190,72,STEEL,12,10,12); vol(c,lambda:ell(c,-40,0,120,112),STEEL,10,22); vol(c,lambda:ell(c,-40,0,46,44),(.15,.15,.22),7,8); vol(c,lambda:ell(c,-40+16*S(t*17),10*C(t*17),24,24),(.75,.5,.25),5,6); c.restore()
    for i in range(3): k=(t*1.6+i/3)%1; c.arc(-60,-330,60+130*k,-2.5,-.7); c.set_source_rgba(1,1,1,.8*(1-k)); c.set_line_width(12); c.stroke()
def o_marcador(c,t,l=''):
    for x in(-150,150): box(c,x-14,-150,28,150,(.35,.36,.44),4,8,6)
    box(c,-260,-400,520,260,(.12,.13,.20),16,11,16); box(c,-232,-374,464,206,(.04,.05,.09),8,6,5); glow(c,0,-270,260,(1,.6,.1),.22+.05*S(t*8)); text(c,(l or '1 - 0')[:9],0,-270,150,(1,.72,.12),(.35,.12,.02),8,430)
def o_dinero(c,t,l=''):
    for k,(x,n) in enumerate(((-120,3),(110,4),(0,6))):
        for i in range(n): y=-34-i*38; box(c,x-92,y-36,184,42,(.28,.68,.38),6,7,7); box(c,x-20,y-36,40,42,(.93,.90,.75),2,5,4)
    for i in range(5): q=(t*.5+i*.2)%1; c.save(); c.translate(-200+100*i+30*S(t*3+i),-520+470*q); c.rotate(S(t*4+i)*.7); c.scale(1,.4+.6*abs(C(t*5+i))); box(c,-46,-24,92,48,(.40,.78,.46),4,5,5); c.restore()
def o_monedas(c,t,l=''):
    for x,n in((-130,3),(120,4),(0,7)):
        for i in range(n): y=-20-i*30; vol(c,lambda:ell(c,x,y,78,26),GOLD,7,7)
    y=-330-30*abs(S(t*4)); k=abs(C(t*4))*.9+.1; vol(c,lambda:ell(c,0,y,82*k,82),GOLD,9,14); vol(c,lambda:ell(c,0,y,56*k,56),li(GOLD,.2),5,5)
def o_contrato(c,t,l=''):
    c.save(); c.translate(0,-230); c.rotate(-.05+.02*S(t*2)); box(c,-150,-215,300,430,(.98,.96,.90),10,10,16); text(c,(l or 'CONTRATO')[:12],0,-168,40,(.15,.16,.35),maxw=250)
    for i in range(7): c.rectangle(-112,-120+i*32,224-(i%3)*38,9); c.set_source_rgba(.2,.2,.35,.45); c.fill()
    c.new_path(); c.set_line_cap(1); n=int(40*ease((t-.3)/.9))
    for i in range(n+1): x=-100+i*4.2; y=150+22*S(i*.8)*(1-i/60); c.line_to(x,y)
    c.set_source_rgb(.1,.2,.75); c.set_line_width(8); c.stroke(); vol(c,lambda:ell(c,98,150,36,36),(.85,.15,.20),6,8); c.restore()
def o_periodico(c,t,l=''):
    c.save(); c.translate(0,-215); u=ease(t/.4); c.rotate(-.06+6.2*(1-u)); c.scale(.3+.7*u,.3+.7*u); box(c,-195,-215,390,430,(.94,.92,.86),6,10,14); text(c,'DIARIO',0,-172,58,(.12,.12,.16)); c.rectangle(-170,-136,340,6); c.set_source_rgb(.1,.1,.15); c.fill(); text(c,(l or '¡INCREÍBLE!')[:16],0,-92,62,(.80,.10,.15),maxw=340)
    box(c,-170,-50,170,140,(.62,.66,.75),3,5,6); [(c.rectangle(18,-46+i*22,150-(i%3)*24,9),c.set_source_rgba(.15,.15,.2,.5),c.fill()) for i in range(6)]; [(c.rectangle(-170,110+i*22,340-(i%2)*50,9),c.set_source_rgba(.15,.15,.2,.5),c.fill()) for i in range(4)]; c.restore()
def _screen(c,x,y,w,h,t,l=''):
    """Pantalla con un plataformas inventado moviéndose."""
    c.save(); c.rectangle(x,y,w,h); c.clip(); lin(c,0,y,0,y+h,(.30,.62,1),(.72,.90,1)); c.paint(); u=w/16
    for i in range(3): cx=x+((i*w*.42-t*30)%(w*1.3))-w*.15; [(c.rectangle(cx+a*u,y+u*(1.5+i)+b*u,u*n,u),c.set_source_rgb(1,1,1),c.fill()) for a,b,n in((1,0,2),(0,1,4))]
    for i in range(20): X=x+((i*u-t*70)%(20*u))-2*u; c.rectangle(X,y+h-2*u,u+1,2*u); c.set_source_rgb(*((.62,.36,.18) if i%2 else (.70,.42,.22))); c.fill(); c.rectangle(X,y+h-2*u,u+1,u*.5); c.set_source_rgb(.25,.75,.30); c.fill()
    for i in range(3): X=x+((i*7*u+5*u-t*70)%(20*u))-2*u; c.rectangle(X,y+h-5.5*u,u*2.2,u); c.set_source_rgb(1,.72,.20); c.fill()
    j=2.4*u*abs(S(t*4)); X,Y=x+w*.32,y+h-2*u-j; c.rectangle(X,Y-2*u,1.6*u,2*u); c.set_source_rgb(.45,.20,.75); c.fill(); c.rectangle(X+.7*u,Y-1.7*u,.4*u,.6*u); c.set_source_rgb(1,1,1); c.fill()
    if l: c.rectangle(x,y+h*.36,w,h*.28); c.set_source_rgba(0,0,0,.72); c.fill(); text(c,l,x+w/2,y+h/2,h*.17,(1,.9,.3),maxw=w*.9)
    poly(c,[(x,y),(x+w*.4,y),(x+w*.12,y+h),(x,y+h)]); c.set_source_rgba(1,1,1,.12); c.fill(); c.restore(); c.rectangle(x,y,w,h); c.set_source_rgb(*INK); c.set_line_width(9); c.stroke()
def o_tele(c,t,l=''):
    WD=(.46,.30,.22); [box(c,x-14,-44,28,44,(.2,.2,.26),4,7,5) for x in(-140,140)]; box(c,-225,-380,450,344,WD,24,11,20); box(c,-200,-354,316,292,(.12,.12,.18),18,8,8); _screen(c,-184,-338,284,260,t,l[:14]); [vol(c,lambda:ell(c,168,y,24,24),(.85,.80,.70),7,7) for y in(-310,-240)]; [(c.rectangle(142,-180+i*18,52,8),c.set_source_rgb(*INK),c.fill()) for i in range(6)]
    for s in(-1,1): limb(c,[(0,-380),(s*110,-500)],[6,5],STEEL,5)
def o_ordenador(c,t,l=''): c.save(); c.scale(1.7,1.7); _monitor(c,t,0,-14); c.restore(); box(c,-190,-26,380,34,(.80,.80,.84),8,8,6)
def o_consola(c,t,l=''):
    box(c,-215,-130,430,130,(.78,.78,.82),16,11,16); box(c,-215,-168,430,50,(.60,.60,.66),14,10,10); box(c,-90,-182,180,30,(.18,.18,.24),6,7,6); [box(c,-180+i*60,-92,44,24,q,6,6,5) for i,q in enumerate(((.85,.2,.25),(.3,.3,.4)))]; vol(c,lambda:ell(c,164,-80,10,10),(1,.25,.25),4,3); glow(c,164,-80,40,(1,.2,.2),.4+.3*S(t*4))
    u=ease((t-.2)/.4); c.save(); c.translate(0,-165-170*(1-u)); c.scale(.6,.6); o_cartucho(c,t,l); c.restore()
def o_cartucho(c,t,l=''):
    box(c,-130,-300,260,290,(.55,.56,.62),14,10,18); [(c.rectangle(-112+i*22,-290,8,34),c.set_source_rgba(*INK,.5),c.fill()) for i in range(11)]; box(c,-100,-238,200,170,(.95,.75,.20),8,7,8); c.save(); c.rectangle(-94,-232,188,158); c.clip(); lin(c,0,-232,0,-74,(.50,.15,.75),(.95,.35,.45)); c.paint(); flat(c,[(-100,-74),(-40,-150),(0,-110),(50,-180),(110,-74)],(.25,.10,.40)); c.restore(); text(c,(l or 'JUEGO')[:12],0,-200,40,(1,1,1),INK,8,176); box(c,-80,-34,160,28,(.25,.25,.3),4,6,4)
def o_portatil(c,t,l=''):
    c.save(); c.translate(0,8*S(t*2.4)-10); G=(.80,.80,.76); box(c,-140,-430,280,430,G,26,11,20); box(c,-112,-404,224,196,(.38,.38,.46),14,8,8); _screen(c,-86,-388,172,160,t,l[:10])
    for a,b in((74,26),(26,74)): box(c,-72-a/2,-128-b/2,a,b,(.16,.16,.22),5,6,5)
    for x,y in((52,-116),(98,-146)): vol(c,lambda:ell(c,x,y,22,22),(.65,.15,.35),6,6)
    for i in range(4): c.move_to(60+i*18,-22); c.line_to(78+i*18,-58); c.set_source_rgba(*INK,.6); c.set_line_width(7); c.stroke()
    c.restore()
def o_disco(c,t,l=''):
    c.save(); c.translate(0,-210); vol(c,lambda:ell(c,0,0,200,200),(.80,.84,.92),10,16)
    for k in range(3): c.new_path(); c.move_to(0,0); a=t*2+k*T2/3; c.arc(0,0,190,a,a+.5); c.close_path(); c.set_source_rgba(*((1,.5,.8),(.5,1,.8),(.5,.7,1))[k],.45); c.fill()
    text(c,l[:12],0,-110,46,(.15,.15,.3),maxw=250); vol(c,lambda:ell(c,0,0,58,58),(.92,.93,.97),7,6); vol(c,lambda:ell(c,0,0,22,22),INK,4,2); c.restore()
def _pix(c,rows,pal,x,y,u):
    for j,row in enumerate(rows):
        for i,q in enumerate(row):
            if q!='.': c.rectangle(x+i*u,y+j*u,u+.6,u+.6); c.set_source_rgb(*pal[q]); c.fill()
def o_marciano(c,t,l=''):
    A=["..#.....#..","...#...#...","..#######..",".##.###.##.","###########","#.#######.#","#.#.....#.#","...##.##..."]; B=["..#.....#..","#..#...#..#","#.#######.#","###.###.###","###########",".#########.","..#.....#..",".#.......#."]
    glow(c,0,-190,300,(.4,1,.6),.35); c.save(); c.translate(20*S(t*2),0); _pix(c,A if int(t*3)%2 else B,{'#':(.10,.35,.20)},-203+9,-340+9,37); _pix(c,A if int(t*3)%2 else B,{'#':(.42,1,.60)},-203,-340,37); c.restore()
def o_corazon(c,t,l=''): u=34*(1+.08*abs(S(t*4))); _pix(c,[".kkk.kkk.","krrrkrrrk","kwrrrrrrk","krrrrrrrk",".krrrrrk.","..krrrk..","...krk...","....k...."],{'k':INK,'r':(.95,.18,.28),'w':(1,.75,.80)},-4.5*u,-40-8*u,u)
def o_nave(c,t,l=''):
    c.save(); c.translate(0,-210+18*S(t*2.4)); c.rotate(.05*S(t*2)); f=70+34*S(t*31)
    for x in(-60,60): poly(c,[(x-26,150),(x+26,150),(x,190+f)]); lin(c,0,150,0,190+f,(1,1,.7),(1,.5,.1),(1,.1,.1,0)); c.fill()
    for s in(-1,1): vol(c,lambda:poly(c,[(s*50,-20),(s*215,120),(s*215,160),(s*60,130)]),(.86,.18,.25),9,14); box(c,s*200-10,40,20,120,STEEL,6,7,6)
    vol(c,lambda:smooth(c,[(0,-215),(56,-80),(74,90),(50,158),(-50,158),(-74,90),(-56,-80)]),(.88,.90,.96),10,20); vol(c,lambda:smooth(c,[(0,-120),(32,-50),(28,20),(-28,20),(-32,-50)]),(.25,.65,.95),8,10); c.restore()
def o_bomba(c,t,l=''):
    c.save(); c.translate(0,-165); k=1+.03*S(t*12); c.scale(k,k); vol(c,lambda:ell(c,0,0,155,155),(.16,.16,.24),11,26); box(c,-42,-186,84,46,(.4,.4,.5),8,9,8); limb(c,[(0,-186),(30,-240),(90,-250)],[9,8,7],(.80,.70,.50),6); glow(c,96,-254,90+20*S(t*40),(1,.75,.2),.9); [(c.move_to(96,-254),c.line_to(96+(40+20*S(t*50+i))*C(i*1.05),-254+(40+20*S(t*50+i))*S(i*1.05)),c.set_source_rgb(1,.95,.6),c.set_line_width(7),c.stroke()) for i in range(6)]; ell(c,-60,-62,34,22,-.7); c.set_source_rgba(1,1,1,.55); c.fill(); c.restore()
def o_calavera(c,t,l=''):
    c.save(); c.translate(0,-210+8*S(t*2)); B=(.95,.93,.86); j=16*abs(S(t*5)); box(c,-80,86+j,160,72,B,20,9,12); [(c.rectangle(-52+i*27,86+j,6,44),c.set_source_rgb(*INK),c.fill()) for i in range(5)]; vol(c,lambda:smooth(c,[(0,-190),(150,-120),(165,10),(98,100),(-98,100),(-165,10),(-150,-120)]),B,10,24)
    for s in(-1,1): smooth(c,[(s*24,-20),(s*70,-58),(s*118,-24),(s*98,34),(s*44,36)]); c.set_source_rgb(.10,.05,.12); c.fill(); glow(c,s*72,-6,44,(1,.2,.1),.8+.2*S(t*6))
    flat(c,[(0,34),(24,76),(-24,76)],INK); c.restore()
def o_cofre(c,t,l=''):
    WD=(.55,.33,.17); u=ease((t-.3)/.35); glow(c,0,-230,360*u+1,(1,.85,.3),.8*u); box(c,-190,-200,380,200,WD,10,11,18); c.save(); c.translate(0,-200); c.scale(1,1-1.5*u if u<.66 else -.35-(u-.66)*.9); vol(c,lambda:smooth(c,[(-195,6),(-190,-90),(0,-130),(190,-90),(195,6)]),dk(WD,.12),11,14); c.restore()
    if u>.5: [vol(c,lambda:ell(c,-130+i*52,-206-(i%3)*18,34,26),GOLD,6,7) for i in range(6)]
    [box(c,x-16,-200,32,200,GOLD,4,7,7) for x in(-140,140)]; box(c,-34,-190,68,76,GOLD,8,8,8); vol(c,lambda:ell(c,0,-158,11,14),INK,3,2)
def o_espada(c,t,l=''):
    c.save(); c.translate(0,-215); c.rotate(.5+.08*S(t*2)); vol(c,lambda:poly(c,[(0,-290),(30,-240),(30,70),(-30,70),(-30,-240)]),(.82,.88,.97),10,14); c.rectangle(-4,-240,8,300); c.set_source_rgba(.4,.5,.7,.5); c.fill(); box(c,-105,66,210,38,GOLD,14,9,9); box(c,-20,104,40,96,(.45,.22,.15),8,8,8); vol(c,lambda:ell(c,0,214,30,30),(.85,.15,.3),8,8); q=(t*.9)%1; glow(c,0,60-330*q,70,(1,1,1),.9*S(q*math.pi)); c.restore()
def o_estrella(c,t,l=''): c.save(); c.translate(0,-215+16*S(t*3)); c.rotate(.12*S(t*2.4)); glow(c,0,0,320,(1,.85,.3),.4); vol(c,lambda:poly(c,[((190 if i%2==0 else 88)*S(i*math.pi/5),-(190 if i%2==0 else 88)*C(i*math.pi/5)) for i in range(10)]),GOLD,12,20); c.restore()
def o_corona(c,t,l=''): c.save(); c.translate(0,-120+10*S(t*2.5)); vol(c,lambda:poly(c,[(-170,90),(-200,-120),(-100,-20),(0,-170),(100,-20),(200,-120),(170,90)]),GOLD,12,20); [vol(c,lambda:ell(c,x,46,22,22),q,6,6) for x,q in((-100,(.2,.5,1)),(0,(.9,.15,.25)),(100,(.2,.8,.45)))]; c.restore()
def o_pregunta(c,t,l=''): c.save(); c.translate(0,-230+14*S(t*3)); c.rotate(.10*S(t*2.2)); c.scale(1.05,1.05); text(c,'?',8,10,480,dk((1,.80,.15),.4),INK,38); text(c,'?',0,0,480,(1,.82,.18),INK,20); c.restore()
def o_bombilla(c,t,l=''): on=ease((t-.35)/.12); glow(c,0,-290,380,(1,.9,.4),.65*on); box(c,-52,-120,104,96,STEEL,10,9,10); [(c.move_to(-52,-96+i*24),c.line_to(52,-104+i*24),c.set_source_rgba(*INK,.6),c.set_line_width(7),c.stroke()) for i in range(3)]; vol(c,lambda:smooth(c,[(0,-430),(130,-380),(140,-250),(58,-120),(-58,-120),(-140,-250),(-130,-380)]),mix((.75,.80,.85),(1,.90,.40),on),10,20); poly(c,[(-34,-130),(-44,-250),(-14,-220),(0,-255),(14,-220),(44,-250),(34,-130)],False); c.set_source_rgb(.9,.4,.1); c.set_line_width(8); c.stroke()
def o_calendario(c,t,l=''): box(c,-180,-390,360,380,(.97,.97,.98),18,11,16); box(c,-180,-390,360,104,(.88,.18,.22),18,10,10); [box(c,x-12,-424,24,66,STEEL,8,7,6) for x in(-96,96)]; text(c,(l or '?')[:9],0,-150,150,(.14,.15,.28),maxw=310)
def o_reloj(c,t,l=''):
    c.save(); c.translate(0,-215); vol(c,lambda:ell(c,0,0,205,205),(.86,.20,.26),12,20); vol(c,lambda:ell(c,0,0,166,166),(.98,.97,.93),8,10)
    for i in range(12): a=i*T2/12; c.move_to(140*S(a),-140*C(a)); c.line_to(156*S(a),-156*C(a)); c.set_source_rgb(*INK); c.set_line_width(9); c.stroke()
    for a,r,w in((t*.5,84,15),(t*6,130,10)): c.move_to(0,0); c.line_to(r*S(a),-r*C(a)); c.set_source_rgb(*INK); c.set_line_width(w); c.set_line_cap(1); c.stroke()
    vol(c,lambda:ell(c,0,0,15,15),(.86,.2,.26),5,4); c.restore()
def o_caja(c,t,l=''): Q=(.80,.58,.34); vol(c,lambda:poly(c,[(130,-300),(215,-350),(215,-50),(130,0)]),dk(Q,.25),10,12); vol(c,lambda:poly(c,[(-200,-300),(-115,-350),(215,-350),(130,-300)]),li(Q,.2),10,8); box(c,-200,-300,330,300,Q,4,10,18); c.rectangle(-60,-300,50,300); c.set_source_rgba(1,.95,.75,.5); c.fill(); text(c,(l or '')[:12],-35,-130,64,(.35,.2,.1),maxw=280)
def o_mundo(c,t,l=''):
    c.save(); c.translate(0,-225); vol(c,lambda:ell(c,0,0,200,200),(.20,.52,.92),11,26); ell(c,0,0,192,192); c.clip(); r=random.Random(2)
    for i in range(9): x=((i*150+t*60)%1000)-500; y=r.uniform(-140,140); vol(c,lambda:smooth(c,[(x-60,y),(x-20,y-50-20*(i%2)),(x+50,y-30),(x+66,y+24),(x+10,y+60),(x-40,y+34)]),(.30,.74,.36),5,6)
    c.restore(); glow(c,-70,-300,130,(1,1,1),.4)
def o_lupa(c,t,l=''): c.save(); c.translate(-30+30*S(t*2),-250+16*C(t*2)); c.rotate(-.7); box(c,-22,130,44,190,(.45,.25,.16),12,10,10); vol(c,lambda:ell(c,0,0,150,150),(.75,.78,.86),11,14); vol(c,lambda:ell(c,0,0,118,118),(.72,.90,1),7,14); ell(c,-40,-44,44,20,-.8); c.set_source_rgba(1,1,1,.8); c.fill(); c.restore()
def o_candado(c,t,l=''): u=ease((t-.8)/.25)*0; c.new_path(); c.arc(0,-280,88,math.pi,0); c.line_to(88,-220); c.move_to(-88,-280); c.line_to(-88,-220); c.set_source_rgb(*INK); c.set_line_width(62); c.stroke_preserve(); c.set_source_rgb(*STEEL); c.set_line_width(40); c.stroke(); box(c,-150,-240,300,240,GOLD,22,11,22); vol(c,lambda:ell(c,0,-140,30,30),INK,4,2); flat(c,[(-12,-140),(12,-140),(20,-66),(-20,-66)],INK)
def o_avion(c,t,l=''):
    c.save(); c.translate(0,-230+16*S(t*2)); c.rotate(-.10+.03*S(t*1.7)); Q=(.93,.94,.98); vol(c,lambda:poly(c,[(-190,-20),(-240,-140),(-190,-140),(-110,-30)]),(.86,.2,.26),9,10); vol(c,lambda:smooth(c,[(-220,-20),(-60,-62),(140,-58),(235,0),(150,46),(-60,50)]),Q,11,18); vol(c,lambda:poly(c,[(-20,10),(60,10),(-60,150),(-120,150)]),dk(Q,.18),9,12); [vol(c,lambda:ell(c,-90+i*44,-14,13,14),(.35,.65,.95),5,4) for i in range(6)]; vol(c,lambda:smooth(c,[(172,-36),(214,-14),(200,-2),(168,-8)]),(.25,.45,.75),6,5); c.restore()
def o_bus(c,t,l=''):
    j=3*S(t*24); [vol(c,lambda:ell(c,x,-48,48,48),(.15,.15,.2),9,10) for x in(-140,140)]; c.save(); c.translate(0,j); box(c,-255,-330,510,270,(.86,.18,.24),30,12,24); [box(c,-228+i*92,-300,78,100,(.55,.80,.98),10,7,9) for i in range(5)]; c.rectangle(-250,-160,500,26); c.set_source_rgb(1,1,1); c.fill(); text(c,l[:14],0,-108,46,(1,1,1),maxw=420); vol(c,lambda:ell(c,238,-96,14,20),(1,.95,.6),5,4); c.restore(); [vol(c,lambda:ell(c,x,-48,22,22),STEEL,6,5) for x in(-140,140)]
def o_medalla(c,t,l=''): [vol(c,lambda:poly(c,[(s*8,-200),(s*70,-440),(s*130,-430),(s*50,-180)]),q,8,8) for s,q in((-1,(.86,.2,.26)),(1,(.2,.4,.9)))]; k=.55+.45*abs(C(t*1.8)); vol(c,lambda:ell(c,0,-130,125*k,125),GOLD,11,18); vol(c,lambda:ell(c,0,-130,92*k,92),li(GOLD,.15),6,6); c.save(); c.translate(0,-130); c.scale(k,1); text(c,(l or '1')[:3],0,0,110,(.62,.38,.05),maxw=130); c.restore()
def o_perro(c,t,l=''):
    B=(.78,.52,.28); w=.5*S(t*12); limb(c,[(-120,-190),pt((-120,-190),-2.2+w,110)],[24,14],B); [limb(c,[(x,-130),(x,-20)],[32,26],B) for x in(-90,-40,60,104)]; vol(c,lambda:smooth(c,[(-150,-190),(-60,-240),(90,-240),(140,-170),(100,-95),(-120,-95)]),B,10,20); c.save(); c.translate(130,-280); c.rotate(.06*S(t*4)); vol(c,lambda:smooth(c,[(-90,-40),(0,-100),(80,-50),(150,10),(130,56),(30,66),(-70,50)]),B,10,18); vol(c,lambda:smooth(c,[(-86,-60),(-50,-86),(-34,20),(-70,66),(-104,20)]),dk(B,.4),9,10); vol(c,lambda:ell(c,146,2,22,17),INK,4,4); [vol(c,lambda:ell(c,x,-22,13,17),(1,1,1),5,2) or vol(c,lambda:ell(c,x+4,-20,7,10),INK,1,1) for x in(20,66)]; vol(c,lambda:smooth(c,[(70,48),(104,48),(100,92+6*S(t*10)),(76,90)]),(.95,.45,.5),6,5); c.restore()
def o_codigo(c,t,l=''):
    box(c,-230,-400,460,380,(.10,.11,.18),16,11,14); r=random.Random(5); [(vol(c,lambda:ell(c,-198+i*32,-370,9,9),q,2,2)) for i,q in enumerate(((1,.35,.35),(1,.8,.3),(.3,.85,.4)))]
    for i in range(10):
        x=-200+r.choice((0,30,60))
        for k in range(3): w=r.uniform(30,110); c.rectangle(x,-332+i*29,w*min(1,max(0,t*4-i*.3+.5)),12); c.set_source_rgb(*r.choice([(.4,1,.6),(.5,.8,1),(1,.8,.4),(1,.5,.7)])); c.fill(); x+=w+12
    if int(t*3)%2: box(c,-120,-250,240,104,(.90,.15,.22),12,9,9)
    if int(t*3)%2: text(c,(l or 'ERROR')[:10],0,-198,60,(1,1,1),maxw=210)
def o_huevo(c,t,l=''): c.save(); c.translate(0,-4); c.rotate(.10*S(t*9)*ease(t-.3)); vol(c,lambda:smooth(c,[(0,-400),(130,-240),(140,-100),(0,0),(-140,-100),(-130,-240)]),(.98,.92,.80),11,24); [vol(c,lambda:ell(c,x,y,q,q*1.1),(.40,.78,.95),6,6) for x,y,q in((-50,-240,34),(60,-160,42),(-60,-90,30),(30,-310,22))]; c.restore()
OBJ={'balon':o_ball,'trofeo':o_trofeo,'bota':o_bota,'camiseta':o_camiseta,'tarjeta_roja':_card((.90,.10,.16)),'tarjeta_amarilla':_card((1,.82,.12)),'silbato':o_silbato,'marcador':o_marcador,'medalla':o_medalla,'autobus':o_bus,
 'dinero':o_dinero,'monedas':o_monedas,'contrato':o_contrato,'periodico':o_periodico,'calendario':o_calendario,'reloj':o_reloj,'caja':o_caja,'mundo':o_mundo,'lupa':o_lupa,'candado':o_candado,'avion':o_avion,'perro':o_perro,'pregunta':o_pregunta,'bombilla':o_bombilla,
 'television':o_tele,'ordenador':o_ordenador,'consola':o_consola,'cartucho':o_cartucho,'consola_portatil':o_portatil,'mando':lambda c,t,l='':(c.save(),c.translate(0,-120+10*S(t*3)),c.rotate(.06*S(t*4)),o_pad(c,t,k=1.55),c.restore()),'recreativa':o_arcade,'disco':o_disco,'codigo_error':o_codigo,
 'monstruo':o_monster,'marciano':o_marciano,'nave':o_nave,'bomba':o_bomba,'calavera':o_calavera,'cofre':o_cofre,'espada':o_espada,'corazon_pixel':o_corazon,'estrella':o_estrella,'corona':o_corona,'huevo':o_huevo}
def o_espinilleras(c,t,l=''):
    for s in(-1,1): c.save(); c.translate(s*100,-215+8*S(t*3+s)); c.rotate(s*.08); vol(c,lambda:smooth(c,[(-66,-170),(0,-192),(66,-170),(72,-20),(50,150),(0,180),(-50,150),(-72,-20)]),(.93,.94,.98),11,20); vol(c,lambda:smooth(c,[(-34,-126),(0,-138),(34,-126),(36,-10),(24,96),(0,110),(-24,96),(-36,-10)]),(.20,.50,.95),7,10); [box(c,-78,y,156,26,(.16,.16,.24),6,7,6) for y in(-86,70)]; c.restore()
def o_guantes(c,t,l=''):
    for s in(-1,1): c.save(); c.translate(s*105,-90+8*S(t*4+s)); c.scale(s,1); G=(.55,.90,.22); [limb(c,[(x,-90),(x*1.35,-235+abs(x)*.5)],[25,22],G) for x in(-48,-16,16,48)]; limb(c,[(-50,-50),(-104,-130)],[25,21],G); vol(c,lambda:smooth(c,[(-70,-120),(70,-120),(72,-10),(-72,-10)]),G,10,16); box(c,-66,-20,132,54,(.96,.96,.98),10,9,8); c.restore()
def o_libro(c,t,l=''): c.save(); c.translate(0,-200); c.rotate(-.08+.02*S(t*2)); box(c,-138,-178,300,380,(.95,.93,.86),8,9,8); box(c,-160,-195,300,380,(.62,.16,.22),10,11,18); c.rectangle(-132,-195,12,380); c.set_source_rgba(1,.85,.4,.7); c.fill(); text(c,(l or '★')[:12],0,-60,76,(1,.85,.4),maxw=220); c.restore()
def o_carta(c,t,l=''): c.save(); c.translate(0,-200+10*S(t*3)); c.rotate(.04*S(t*2)); box(c,-200,-130,400,260,(.98,.95,.86),10,11,14); poly(c,[(-196,-124),(0,30),(196,-124)]); c.set_source_rgb(.93,.88,.76); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(9); c.stroke(); vol(c,lambda:ell(c,0,26,38,38),(.85,.15,.2),8,8); c.restore()
def o_telefono(c,t,l=''): c.save(); c.translate(0,-215); c.rotate(.06*S(t*26)*(1 if int(t*1.4)%2 else .1)); box(c,-108,-205,216,410,(.14,.14,.20),32,11,14); c.rectangle(-88,-170,176,330); lin(c,0,-170,0,160,(.30,.50,1),(.65,.30,.85)); c.fill(); [box(c,-70+i%3*50,-60+i//3*52,38,38,q,9,4,4) for i,q in enumerate([(1,.4,.4),(1,.8,.3),(.4,.85,.5),(.95,.95,1),(.3,.7,1),(1,.5,.8)])]; text(c,'12:00',0,-115,46); c.restore()
def o_camara(c,t,l=''): k=max(0,1-((t*.9)%1)*6); box(c,-190,-290,380,250,(.20,.20,.27),24,11,18); box(c,-70,-340,140,60,(.20,.20,.27),10,10,8); c.rectangle(-185,-190,370,60); c.set_source_rgb(.45,.45,.52); c.fill(); vol(c,lambda:ell(c,0,-160,98,98),(.70,.72,.80),10,12); vol(c,lambda:ell(c,0,-160,66,66),(.15,.25,.50),8,14); ell(c,-22,-184,18,12,-.7); c.set_source_rgba(1,1,1,.8); c.fill(); box(c,110,-270,56,40,(1,.95,.7),6,6,5); glow(c,138,-250,420*k+1,(1,1,1),.9*k)
def o_microfono(c,t,l=''): c.save(); c.translate(0,-30); c.rotate(.16+.04*S(t*3)); limb(c,[(0,-230),(0,0)],[36,24],(.20,.20,.28),10); vol(c,lambda:ell(c,0,-310,92,100),(.72,.75,.83),11,20); ell(c,0,-310,84,92); c.save(); c.clip(); c.set_source_rgba(*INK,.35); c.set_line_width(5); [(c.move_to(x,-420),c.line_to(x,-200),c.stroke(),c.move_to(-100,-310+x),c.line_to(100,-310+x),c.stroke()) for x in range(-80,90,26)]; c.restore(); box(c,-62,-236,124,34,GOLD,8,8,7); c.restore()
def o_musica(c,t,l=''):
    for x,y,k,q in((-90,-120,1,(.60,.30,.95)),(120,-200,.7,(1,.45,.6))): c.save(); c.translate(x,y+22*S(t*5+x)); c.scale(k,k); [vol(c,lambda:ell(c,d,0,54,42),q,10,12) for d in(-60,90)]; vol(c,lambda:poly(c,[(-24,-10),(-24,-230),(144,-270),(144,-10),(118,-10),(118,-190),(2,-162),(2,-10)]),q,10,12); c.restore()
def o_disquete(c,t,l=''): c.save(); c.translate(0,-200); c.rotate(.05*S(t*2)); vol(c,lambda:poly(c,[(-180,-180),(140,-180),(180,-140),(180,180),(-180,180)]),(.20,.35,.80),11,18); box(c,-90,-176,180,120,STEEL,6,8,8); box(c,30,-160,38,86,(.2,.25,.4),4,5,4); box(c,-130,-10,260,184,(.97,.96,.92),6,8,8); text(c,(l or 'v1.0')[:10],0,70,60,(.2,.2,.35),maxw=220); c.restore()
def o_comida(c,t,l=''): Q=(.93,.66,.30); vol(c,lambda:smooth(c,[(-180,-90),(180,-90),(170,-10),(-170,-10)]),Q,11,12); box(c,-186,-140,372,52,(.48,.25,.15),24,9,9); vol(c,lambda:poly(c,[(-196,-150),(196,-150),(140,-112),(90,-146),(20,-104),(-50,-146),(-120,-110)]),(1,.80,.20),8,6); limb(c,[(-190,-164),(-90,-150),(0,-166),(90,-150),(190,-164)],[17]*5,(.35,.75,.30),8); vol(c,lambda:smooth(c,[(-190,-180),(-150,-300),(0,-345),(150,-300),(190,-180)]),Q,11,20); [(ell(c,x,y,13,8,.4),c.set_source_rgb(1,.95,.8),c.fill()) for x,y in((-90,-270),(-20,-300),(60,-285),(110,-240),(10,-245))]; [(c.move_to(x,-380),c.curve_to(x+24,-410,x-24,-440,x+12*S(t*3+x),-470),c.set_source_rgba(1,1,1,.55),c.set_line_width(12),c.stroke()) for x in(-60,0,60)]
def o_botella(c,t,l=''): vol(c,lambda:smooth(c,[(-80,0),(-86,-220),(-34,-320),(-34,-400),(34,-400),(34,-320),(86,-220),(80,0)]),(.45,.78,.98),11,22); box(c,-40,-436,80,50,(.86,.2,.26),8,9,8); box(c,-84,-200,168,110,(.96,.96,.99),4,7,6); text(c,(l or 'AGUA')[:8],0,-145,50,(.15,.35,.75),maxw=140)
def o_casa(c,t,l=''): box(c,-160,-230,320,230,(.96,.86,.68),4,11,16); vol(c,lambda:poly(c,[(-205,-215),(0,-410),(205,-215)]),(.80,.25,.22),11,16); box(c,-38,-130,76,130,(.48,.28,.17),4,8,8); [box(c,x-34,-180,68,64,(.60,.85,1),4,8,6) for x in(-100,100)]
def o_coche(c,t,l=''): j=3*S(t*22); Q=(.90,.20,.26); c.save(); c.translate(0,j); vol(c,lambda:smooth(c,[(-150,-140),(-90,-250),(70,-255),(150,-140)]),Q,11,12); vol(c,lambda:smooth(c,[(-122,-150),(-78,-226),(-8,-230),(-8,-150)]),(.65,.88,1),8,7); vol(c,lambda:smooth(c,[(12,-150),(12,-230),(62,-228),(116,-150)]),(.65,.88,1),8,7); vol(c,lambda:smooth(c,[(-245,-60),(-235,-140),(-120,-160),(150,-160),(235,-125),(248,-60),(200,-44),(-210,-44)]),Q,11,18); vol(c,lambda:ell(c,226,-108,14,18),(1,.95,.6),6,4); c.restore(); [(vol(c,lambda:ell(c,x,-46,50,50),(.15,.15,.2),9,10),vol(c,lambda:ell(c,x,-46,24,24),STEEL,6,5)) for x in(-140,140)]
def o_foto(c,t,l=''): c.save(); c.translate(0,-210); c.rotate(-.07+.03*S(t*2)); box(c,-165,-200,330,400,(.98,.98,.99),8,11,14); c.rectangle(-138,-172,276,260); lin(c,0,-172,0,88,(.45,.75,1),(.90,.95,1)); c.fill(); c.save(); c.rectangle(-138,-172,276,260); c.clip(); c.rectangle(-138,30,276,60); c.set_source_rgb(.3,.7,.35); c.fill(); [(limb(c,[(x,90),(x,10)],[34,30],q,7),vol(c,lambda:ell(c,x,-36,30,34),(.93,.74,.58),7,8)) for x,q in((-80,(.86,.2,.26)),(0,(.2,.4,.9)),(80,(.95,.8,.25)))]; c.restore(); text(c,l[:12],0,142,44,(.2,.2,.35),maxw=270); c.restore()
def o_mapa(c,t,l=''): c.save(); c.translate(0,-210); [vol(c,lambda:poly(c,[(-210+i*105,-150+(i%2)*26),(-105+i*105,-150+((i+1)%2)*26),(-105+i*105,130+((i+1)%2)*26),(-210+i*105,130+(i%2)*26)]),li((.90,.84,.66),.12*(i%2)),9,8) for i in range(4)]; c.set_source_rgb(.85,.2,.2); c.set_line_width(12); c.set_dash([26,20],-t*60); c.move_to(-160,90); c.curve_to(-60,-120,20,130,120,-50); c.stroke(); c.set_dash([]); y=-60-14*abs(S(t*4)); vol(c,lambda:smooth(c,[(120,y),(76,y-90),(120,y-140),(164,y-90)]),(.90,.18,.24),9,10); vol(c,lambda:ell(c,120,y-90,16,16),(1,1,1),5,3); c.restore()
def o_llave(c,t,l=''): c.save(); c.translate(0,-210); c.rotate(-.6+.12*S(t*3)); box(c,-20,-40,40,250,GOLD,8,10,10); [box(c,14,y,60,34,GOLD,5,9,7) for y in(110,166)]; vol(c,lambda:ell(c,0,-110,92,92),GOLD,11,16); vol(c,lambda:ell(c,0,-110,40,40),dk(GOLD,.6),8,5); c.restore()
def o_martillo(c,t,l=''): c.save(); c.translate(0,-30); c.rotate(-.35+.5*abs(S(t*4))); limb(c,[(0,0),(0,-330)],[20,18],(.62,.40,.22),10); box(c,-120,-420,240,110,(.55,.58,.68),14,11,16); c.restore()
def o_medicina(c,t,l=''): box(c,-100,-270,200,270,(.96,.56,.18),20,11,18); box(c,-112,-330,224,74,(.97,.97,.99),12,10,10); box(c,-94,-200,188,130,(.98,.98,1),4,7,7); c.rectangle(-16,-184,32,98); c.rectangle(-49,-151,98,32); c.set_source_rgb(.88,.16,.22); c.fill()
def o_escudo(c,t,l=''): c.save(); c.translate(0,-215+8*S(t*3)); vol(c,lambda:smooth(c,[(-165,-170),(0,-200),(165,-170),(160,20),(0,205),(-160,20)]),(.86,.88,.95),11,18); poly(c,[(0,-170),(132,-146),(130,10),(0,168)]); c.set_source_rgb(.18,.40,.90); c.fill(); poly(c,[(0,-170),(-132,-146),(-130,10),(0,168)]); c.set_source_rgb(.90,.22,.28); c.fill(); text(c,l[:3] or '★',0,-10,150,(1,.88,.4),INK,12,230); c.restore()
OBJ.update(espinilleras=o_espinilleras,guantes=o_guantes,libro=o_libro,carta=o_carta,telefono=o_telefono,camara=o_camara,microfono=o_microfono,nota_musical=o_musica,disquete=o_disquete,hamburguesa=o_comida,botella=o_botella,casa=o_casa,coche=o_coche,foto=o_foto,mapa=o_mapa,llave=o_llave,martillo=o_martillo,medicina=o_medicina,escudo=o_escudo)
BIG={'recreativa','monstruo','autobus','marcador','television'}

# ------------------------------------------------------------------ escenarios
def _ground(c,y,a,b,x=0): lin(c,0,y,0,H,a,b); c.rectangle(-300,y,W+600,H); c.fill()
def _room(c,t,wall,floor,y=1190):
    lin(c,0,0,0,y,dk(wall,.45),wall); c.rectangle(-300,-300,W+600,y+300); c.fill(); _ground(c,y,floor,dk(floor,.55)); c.rectangle(-300,y-26,W+600,26); c.set_source_rgb(*dk(wall,.5)); c.fill()
    for i in range(-7,8): c.move_to(W/2+i*110,y); c.line_to(W/2+i*300,H); c.set_source_rgba(0,0,0,.13); c.set_line_width(5); c.stroke()
rnd=random.Random(5); CROWD=[(rnd.uniform(-160,W+160),rnd.uniform(560,1010),rnd.random(),rnd.random()) for _ in range(760)]; CROWD.sort(key=lambda q:q[1])
def _stadium(c,t,night,goal=False):
    lin(c,0,0,0,1050,*(((.03,.05,.16),(.10,.18,.42),(.30,.38,.62)) if night else ((.28,.58,.95),(.62,.82,1),(.88,.95,1)))); c.paint()
    if not night:
        for i in range(3): x=(i*430+t*14)%1500-200; [ell(c,x+q*60,300+i*70-abs(q)*-14,74,46) or c.set_source_rgba(1,1,1,.85) or c.fill() for q in(-1,0,1)]
    c.rectangle(-300,540,W+600,480); c.set_source_rgb(*((.08,.10,.24) if night else (.32,.36,.52))); c.fill()
    for x,y,k,q in CROWD:
        f=(y-560)/450; cl=[(.80,.25,.28),(.95,.80,.35),(.85,.87,.95),(.25,.35,.75)][int(k*4)]; c.arc(x,y-6*abs(S(t*6+q*9)),7+8*f,0,T2); c.set_source_rgb(*mix((.08,.10,.24) if night else (.40,.44,.58),cl,.30+.45*f)); c.fill()
    for x in(150,930):
        for k in range(8):
            X,Y=x-75+50*(k%4),330+48*(k//4)
            if night: glow(c,X,Y,80,(1,.98,.85),.5)
            c.arc(X,Y,15,0,T2); c.set_source_rgb(1,1,.95); c.fill()
    _ground(c,1010,(.13,.46,.24),(.10,.40,.20))
    for i in range(-6,7,2): poly(c,[(W/2+i*110,1010),(W/2+(i+1)*110,1010),(W/2+(i+1)*330,H),(W/2+i*330,H)]); c.set_source_rgba(1,1,.6,.08); c.fill()
    c.set_source_rgba(1,1,1,.75); c.set_line_width(9); c.move_to(-300,1250); c.line_to(W+300,1250); c.stroke()
    if goal:
        c.set_line_width(3); c.set_source_rgba(1,1,1,.42)
        for i in range(21): x=70+i*47; c.move_to(x,600); c.curve_to(x,780,W/2+(x-W/2)*.9,880,W/2+(x-W/2)*.86,1160); c.stroke()
        for i in range(13): y=600+i*46; k=1-.14*(i/12)**1.4; c.move_to(W/2-470*k,y); c.line_to(W/2+470*k,y); c.stroke()
        for q in([(60,1250),(60,590)],[(60,590),(1020,590)],[(1020,590),(1020,1250)]): limb(c,q,[15,15],(.95,.96,.99),7)
def _window(c,x,y,w,h,night=False): box(c,x-14,y-14,w+28,h+28,(.90,.88,.84),8,8,8); c.save(); c.rectangle(x,y,w,h); c.clip(); lin(c,0,y,0,y+h,*(((.05,.07,.2),(.2,.2,.45)) if night else ((.4,.7,1),(.85,.95,1)))); c.paint(); r=random.Random(int(x)); [(c.rectangle(x+i*w/6,y+h-r.uniform(.2,.7)*h,w/6-4,h),c.set_source_rgb(*((.10,.10,.24) if night else (.55,.65,.82))),c.fill()) for i in range(6)]; c.restore(); c.rectangle(x+w/2-4,y,8,h); c.set_source_rgb(.9,.88,.84); c.fill()
def _frame(c,x,y,w,h,q): box(c,x,y,w,h,(.35,.24,.18),6,7,7); box(c,x+14,y+14,w-28,h-28,q,3,4,6)
def b_vestuario(c,t):
    _room(c,t,(.36,.46,.60),(.44,.46,.52))
    for i in range(7): x=-120+i*195; box(c,x,470,180,700,(.24,.33,.48),8,8,10); c.save(); c.translate(x+90,900); c.scale(.36,.36); o_camiseta(c,0,str((i*3+2)%11+1)); c.restore()
    box(c,-200,1090,1500,50,(.60,.42,.26),8,9,8)
def b_oficina(c,t): _room(c,t,(.78,.70,.58),(.45,.31,.24)); _window(c,120,430,340,420); _frame(c,620,440,190,240,(.35,.55,.75)); c.save(); c.translate(900,760); c.scale(.42,.42); o_trofeo(c,0); c.restore(); box(c,800,760,220,26,(.45,.30,.2),4,7,6)
def b_rueda_prensa(c,t):
    _room(c,t,(.16,.22,.42),(.20,.22,.32)); r=random.Random(3)
    for i in range(5):
        for j in range(4): box(c,-60+i*250+(j%2)*70,420+j*165,170,86,[(.86,.2,.26),(.95,.95,.98),(.2,.5,.95),(1,.78,.2)][(i+j)%4],12,6,8)
    k=(t*2.3)%1; glow(c,r.uniform(0,W)+300*S(int(t*2.3)*7),900,360,(1,1,1),.6*(1-k)**3)
def b_estudio(c,t):
    _room(c,t,(.24,.24,.40),(.26,.20,.30)); _window(c,650,420,330,330,True); _frame(c,120,420,200,260,(.86,.30,.45)); _frame(c,370,470,170,200,(.30,.75,.65)); box(c,-60,900,520,30,(.45,.30,.22),4,8,6); [box(c,-30+i*52,790+(i%3)*14,44,110-(i%3)*14,[(.85,.25,.3),(.3,.6,.9),(.95,.75,.3),(.4,.75,.5)][i%4],3,6,5) for i in range(8)]; glow(c,W/2,900,700,(.5,.4,1),.16)
def b_dormitorio(c,t):
    _room(c,t,(.26,.42,.70),(.55,.38,.26)); _window(c,700,420,280,340,True); _frame(c,110,430,190,250,(.95,.60,.25)); _frame(c,350,400,240,180,(.45,.85,.60)); box(c,560,960,640,230,(.86,.35,.40),40,10,18); box(c,900,880,220,140,(.96,.96,.99),40,9,12); [(ell(c,120+i*170,380+20*S(i),10,10),c.set_source_rgb(*((1,.8,.4),(.6,.9,1))[(i+int(t*3))%2]),c.fill()) for i in range(6)]
def b_salon_recreativo(c,t):
    lin(c,0,0,0,1190,(.05,.03,.14),(.15,.06,.30),(.26,.10,.40)); c.paint(); _ground(c,1190,(.18,.08,.30),(.06,.03,.13))
    for i in range(-9,10): c.move_to(W/2+i*75,1190); c.line_to(W/2+i*330,H); c.set_source_rgba(.95,.3,.85,.24); c.set_line_width(4); c.stroke()
    for k in range(6): y=1190+720*((k+(t*.5)%1)/6)**2; c.move_to(-300,y); c.line_to(W+300,y); c.set_source_rgba(.95,.3,.85,.24); c.stroke()
    for i,(x,q) in enumerate(((30,(.2,.8,1)),(290,(1,.3,.7)),(790,(1,.8,.3)),(1050,(.4,1,.6)))): c.save(); c.translate(x,1195); c.scale(.72,.72); poly(c,[(-130,0),(-130,-820),(130,-820),(130,0)]); c.set_source_rgb(.10,.06,.19); c.fill(); glow(c,0,-560,280,q,.4); c.rectangle(-92,-660,184,180); c.set_source_rgba(*q,.55+.15*S(t*5+i)); c.fill(); c.rectangle(-130,-820,260,70); c.set_source_rgba(*q,.5); c.fill(); c.restore()
def b_calle(c,t):
    lin(c,0,0,0,1150,(.35,.62,.96),(.80,.92,1)); c.paint(); r=random.Random(4)
    for i in range(7):
        x=-160+i*200; h=r.uniform(420,760); q=[(.86,.55,.42),(.60,.66,.82),(.92,.78,.52),(.62,.74,.62)][i%4]; box(c,x,1150-h,192,h+20,q,6,8,14)
        for a in range(3):
            for b in range(int(h//110)): c.rectangle(x+22+a*54,1150-h+36+b*104,38,58); c.set_source_rgb(*((1,.92,.6) if r.random()<.3 else (.35,.48,.68))); c.fill()
    _ground(c,1150,(.62,.62,.68),(.40,.40,.47)); c.rectangle(-300,1460,W+600,500); c.set_source_rgb(.26,.26,.32); c.fill()
def b_tienda(c,t):
    _room(c,t,(.90,.62,.35),(.62,.48,.38)); r=random.Random(6)
    for j in range(4):
        y=520+j*170; [box(c,-60+i*92,y-112+r.uniform(0,22),74,112-r.uniform(0,22),r.choice([(.86,.2,.28),(.2,.5,.9),(.2,.7,.45),(.95,.8,.25),(.55,.3,.8)]),4,6,7) for i in range(13)]; box(c,-200,y,1500,22,(.45,.28,.18),4,8,6)
def b_cueva(c,t):
    LV=(1,.45,.08); lin(c,0,0,0,H,(.10,.03,.12),(.30,.06,.13),(.62,.16,.08)); c.paint(); glow(c,W/2,1500,1000,LV,.5); r=random.Random(3)
    p=[(-300,H)]+[(-300+i*110,960-r.uniform(60,420)*abs(i-7.5)/7) for i in range(16)]+[(W+300,H)]; poly(c,p); c.set_source_rgb(.17,.04,.12); c.fill()
    for i in range(-1,10): x=i*135; l=150+110*abs(S(i*2.3)); vol(c,lambda:poly(c,[(x-70,-20),(x+75,-20),(x+8,l*1.6)]),(.23,.10,.20),7,14,LV)
    vol(c,lambda:poly(c,[(-300,1260),(200,1230),(700,1250),(W+300,1235),(W+300,1500),(-300,1520)]),(.27,.12,.20),10,20,LV); y0=1500; poly(c,[(-300,H)]+[(x,y0+14*S(x*.012+t*2)+9*S(x*.03-t*3)) for x in range(-300,W+320,20)]+[(W+300,H)]); lin(c,0,y0,0,H,(1,.85,.30),(1,.42,.05),(.55,.08,.03)); c.fill()
    r=random.Random(8)
    for i in range(36): v=r.uniform(.12,.4); q=(t*v+r.random())%1; glow(c,r.uniform(0,W)+40*S(t*2+i),1600-1500*q,r.uniform(9,24),(1,.6,.15),.9*(1-q))
def b_castillo(c,t):
    W_=(.50,.48,.60); lin(c,0,0,0,1190,dk(W_,.5),W_); c.rectangle(-300,-300,W+600,1500); c.fill()
    for j in range(12):
        for i in range(-2,8): c.rectangle(i*180+(j%2)*90,300+j*76,172,68); c.set_source_rgba(0,0,0,.08+.05*((i*j)%3)); c.fill()
    for x in(160,920): vol(c,lambda:poly(c,[(x-80,430),(x+80,430),(x+80,900),(x,970),(x-80,900)]),(.70,.10,.20),9,12); c.save(); c.translate(x,720); c.scale(.35,.35); o_corona(c,0); c.restore()
    for x in(400,680): glow(c,x,640,240,(1,.6,.15),.6+.1*S(t*13+x)); box(c,x-12,680,24,130,(.35,.22,.15),4,7,5); poly(c,[(x-26,690),(x,600+14*S(t*17+x)),(x+26,690)]); c.set_source_rgb(1,.72,.2); c.fill()
    _ground(c,1190,(.42,.38,.46),(.20,.17,.25)); flat(c,[(W/2-120,1190),(W/2+120,1190),(W/2+420,H),(W/2-420,H)],(.66,.10,.18))
def b_espacio(c,t):
    lin(c,0,0,0,H,(.03,.02,.12),(.10,.05,.28),(.22,.08,.36)); c.paint(); r=random.Random(9)
    for i in range(150): c.arc((r.uniform(-300,W+300)-t*r.uniform(4,30)),r.uniform(0,1400),r.uniform(1.5,5),0,T2); c.set_source_rgba(1,1,1,.4+.5*abs(S(t*2+i))); c.fill()
    vol(c,lambda:ell(c,860,430,150,150),(.95,.55,.35),9,26); ell(c,860,430,240,40,-.3); c.set_source_rgba(1,.85,.6,.8); c.set_line_width(16); c.stroke(); vol(c,lambda:ell(c,W/2,2050,1300,800),(.60,.58,.70),10,40); [vol(c,lambda:ell(c,x,y,q,q*.3),(.46,.44,.56),6,8) for x,y,q in((160,1420,80),(840,1480,110),(480,1560,60))]
def b_mundo_pixel(c,t):
    lin(c,0,0,0,1190,(.30,.60,1),(.70,.90,1)); c.paint(); u=36
    for i in range(4): x=(i*400+t*22)%1700-300; [(c.rectangle(x+a*u,420+i*60+b*u,n*u,u),c.set_source_rgb(1,1,1),c.fill()) for a,b,n in((2,0,3),(1,1,6),(0,2,8))]
    for i in range(3): x=-100+i*480; [(c.rectangle(x+k*u,1190-(k+1)*u,(12-2*k)*u,u),c.set_source_rgb(.36,.76,.42),c.fill()) for k in range(6)]
    c.rectangle(-300,1190,W+600,H); c.set_source_rgb(.40,.23,.14); c.fill()
    for j in range(20):
        for i in range(-8,38): c.rectangle(i*u,1190+j*u,u-3,u-3); c.set_source_rgb(*((.28,.74,.32) if j==0 else mix((.72,.44,.24),(.45,.25,.15),j/20))); c.fill()
    for x in(130,166,202,850,886): y=700; c.rectangle(x,y,u-3,u-3); c.set_source_rgb(1,.74,.2); c.fill()
def b_museo(c,t): _room(c,t,(.86,.84,.80),(.60,.45,.32)); [_frame(c,x,430,240,320,q) for x,q in((90,(.35,.55,.8)),(420,(.85,.45,.35)),(750,(.45,.7,.5)))]; [(poly(c,[(x-30,250),(x+30,250),(x+170,900),(x-170,900)]),c.set_source_rgba(1,.95,.7,.16),c.fill()) for x in(210,540,870)]
def b_playa(c,t): lin(c,0,0,0,900,(.25,.62,.98),(.85,.95,1)); c.paint(); glow(c,820,360,300,(1,.95,.6),.9); lin(c,0,850,0,1160,(.10,.45,.80),(.35,.80,.88)); c.rectangle(-300,850,W+600,400); c.fill(); poly(c,[(-300,H)]+[(x,1140+12*S(x*.01+t*2)) for x in range(-300,W+320,30)]+[(W+300,H)]); lin(c,0,1140,0,H,(.98,.88,.64),(.82,.66,.42)); c.fill()
def b_foco(c,t): lin(c,0,0,0,H,(.10,.10,.26),(.22,.16,.44),(.10,.07,.20)); c.paint(); poly(c,[(W/2-90,-50),(W/2+90,-50),(W/2+470,1340),(W/2-470,1340)]); lin(c,0,0,0,1340,(1,.95,.75,.34),(1,.95,.75,.10)); c.fill(); c.save(); c.translate(W/2,1345); c.scale(1,.2); rad(c,0,0,520,(1,.95,.75,.5),(1,.95,.75,.25),(1,.95,.75,0)); c.arc(0,0,520,0,T2); c.fill(); c.restore(); r=random.Random(1); [glow(c,r.uniform(100,W-100),(r.uniform(0,1300)-t*30)%1300,10,(1,1,.8),.5) for _ in range(20)]
PLACES={'estadio_noche':lambda c,t:_stadium(c,t,True),'estadio_dia':lambda c,t:_stadium(c,t,False),'porteria':lambda c,t:_stadium(c,t,True,True),'vestuario':b_vestuario,'oficina':b_oficina,'rueda_prensa':b_rueda_prensa,'estudio_programacion':b_estudio,'dormitorio':b_dormitorio,
 'salon_recreativo':b_salon_recreativo,'calle':b_calle,'tienda':b_tienda,'cueva_lava':b_cueva,'castillo':b_castillo,'espacio':b_espacio,'mundo_pixel':b_mundo_pixel,'museo':b_museo,'playa':b_playa,'foco':b_foco}

# ------------------------------------------------------------------ plano completo
def _extra(c,sc,t):
    """Reserva: criatura del catálogo antiguo o icono, si lo nombrado no está dibujado en el estilo nuevo."""
    from src import creatures, emoji
    if sc.get('creature') in creatures.CREATURES: creatures.draw_creature(c,sc['creature'],t+.4,0,0,.74)
    elif sc.get('icon'): emoji.draw(c,sc['icon'],0,-230,430,t)
def draw_shot(c,sc,t,dur,j):
    P=sc['_pro']; acts=P['actors']; ob=P['object'] if P['object'] in OBJ else ''; lab=P.get('label','')
    has=bool(ob or sc.get('creature') or sc.get('icon'))
    if any(a['do']=='levantar' for a in acts) and ob and ob not in BIG: has=False
    if any(a['do'] in('chutar','parar') for a in acts) and ob=='balon': has=False
    if any(a['do']=='tarjeta' for a in acts) and ob.startswith('tarjeta'): has=False
    if any(a['do']=='jugar' for a in acts) and ob=='mando': has=False
    act2=any(a['do'] in('chutar','parar') for a in acts)
    if act2 and has:  # primero la jugada, luego el objeto solo y en grande
        if dur>=1.7 and t>=dur*.55: acts=[]; t-=dur*.55
        else: has=False
    elif has and len(acts)==1 and (sc.get('_closeup') or (j>0 and dur>=1.9 and t>=dur*.5)) and j%2: acts=[]; t-=0 if sc.get('_closeup') else dur*.5
    solo=not acts and bool(P['actors'])
    n=len(acts); big=ob in BIG; side=1 if (j%2==0 or P.get('_hold')) else -1
    if n==0: slot=[]; ox,ok=540,1.55 if not big else 1.35
    elif n==1 and not has: slot=[(540,1.22,False)]; ox=ok=0
    elif n==1: slot=[(290 if side>0 else 790,1.10,side<0)]; ox,ok=(770 if side>0 else 310),(1.12 if not big else 1.0)
    else: slot=[(285,1.06,False),(795,1.06,True)]; ox,ok=540,.62
    if n==1 and has and acts[0]['do'] in('teclear','firmar'):  # la mesa ocupa sitio: el objeto, más apartado y pequeño
        x0,k0,f0=slot[0]; slot=[(235 if side>0 else 845,1.0,f0)]; ox,ok=(845 if side>0 else 235),ok*.74
    if n==1 and acts[0]['do'] in('chutar','parar'): slot=[(330,1.10,False)]; ox=800
    foc=[]; pop=min(1.0,.55+.45*ease(t/.22)); half=dur*.5
    cut=not solo and bool(sc.get('_closeup')) or not solo and (j>0 and dur>=1.9 and t>=half) ; two=cut and not sc.get('_closeup')
    moving=any(a['do'] in('correr','caminar','chutar','parar') for a in acts)
    # posiciones de interés calculadas antes de mover la cámara
    heads=[(x,FEET-650*k*a['o'].get('small',1)) for (x,k,f),a in zip(slot,acts)]; objp=(ox,FEET-(230*ok if n<2 else 700))
    z=1.0+.05*t/max(dur,.1); fx,fy=540,960
    if cut and not moving:
        tgt=heads[0] if heads else objp; z=1.42+.05*t/max(dur,.1); fx,fy=tgt[0],tgt[1]+60
        fx=min(max(fx,540/z),W-540/z); fy=min(max(fy,960/z),H-960/z-120)
    c.save(); c.rectangle(0,0,W,H); c.clip(); c.translate(540,880 if cut and not moving else 960); c.scale(z,z); c.translate(-fx,-fy)
    c.save(); c.translate(-10*(t/max(dur,.1)-.5)*side*2,0); PLACES[P['place']](c,t); c.restore()
    if has and n<2:
        c.save(); c.translate(ox,FEET+(20 if big else 0)); c.save(); c.scale(1,.14); rad(c,0,0,250*ok,(0,0,0,.5),(0,0,0,.3),(0,0,0,0)); c.arc(0,0,250*ok,0,T2); c.fill(); c.restore(); c.scale(ok*pop,ok*pop); OBJ[ob](c,t,lab) if ob else _extra(c,sc,t); c.restore()
    for (x,k,f),a in zip(slot,acts): actor(c,x,a['do'],a['o'],t if a is acts[0] else t+.15,k*(.9+.1*pop),f,obj=ob,label=lab)
    if has and n>=2: c.save(); c.translate(ox,FEET-520+10*S(t*3)); c.scale(ok*pop,ok*pop); OBJ[ob](c,t,lab) if ob else _extra(c,sc,t); c.restore()
    c.restore(); vignette(c)

# ------------------------------------------------------------------ lo que elige la IA
def prompt_rules():
    return f"""- El vídeo es una ANIMACIÓN con personajes de dibujos detallados. Di qué se ve en cada escena SOLO con estos valores:
  * "place" (dónde pasa): {', '.join(PLACES)}. "foco" = escenario neutro para ideas y datos. El lugar tiene que ser donde ocurre
    la frase. Usa al menos 4 lugares distintos en el vídeo y nunca más de 3 escenas seguidas en el mismo.
  * "actors": 0 a 2 personajes, cada uno {{"who": nombre de "cast", "do": acción}}. Acciones: {', '.join(ACTIONS)}.
    La acción tiene que ser lo que la frase cuenta (marca un gol -> chutar; lo evita -> parar; programa -> teclear; gana -> levantar o
    celebrar; el árbitro expulsa -> tarjeta; negocia -> telefono o firmar). Usa "hablar" lo menos posible.
  * "object": el objeto del que habla la frase, SOLO si está en esta lista: {', '.join(OBJ)}. Si no está, deja "" (nunca pongas otro
    parecido ni uno al azar: se vería algo que no se dice).
    "monstruo" sirve para jefes finales y demonios; "consola_portatil" para portátiles antiguas; "codigo_error" para fallos de programación.
  * "label": texto MUY corto que se escribe en el objeto si es camiseta (solo el dorsal), marcador ("3 - 1"), periodico (titular), calendario (año),
    contrato, cartucho, television, caja o autobus; "" si no. Solo datos que diga la frase. Nada de logotipos.
  * "creature": SOLO si se nombra un animal o cosa que no está en "object" (en inglés: horse, penguin, car, shark, robot, dinosaur...); "" si no.
  * "keyword": 1-3 palabras en MAYÚSCULAS con el dato clave, en la mitad de las escenas; "" en las demás.
- "cast" (nivel superior del JSON): ficha de cada persona que sale, de 2 a 4 (los protagonistas y quien los rodea: rival, jefe, aficionado, jugador, periodista...), y que se vayan alternando. SIEMPRE la misma persona = el mismo nombre, para que tenga la misma
  cara todo el vídeo: {{"nombre_corto": {{"role": uno de ({', '.join(ROLES)}), "sex": "m" o "f", "skin": {'/'.join(SKIN)}, "hair": {'/'.join(HAIR)},
  "style": {'/'.join(HAIRSTYLES)}, "beard": "barba"/"bigote"/"", "glasses": true/false, "shirt": color ({', '.join(COLORS)}), "shorts": color, "number": "dorsal o vacío"}}}}
  Usa los colores reales de la equipación si los sabes. Los personajes de videojuegos famosos NO se dibujan: enseña a su creador, a un jugador o el objeto.
- La escena 0 enseña el gancho OCURRIENDO: un personaje haciendo la acción principal con el objeto principal."""
SCHEMA='{"text": "frase(s) de la narración", "place": "...", "actors": [{"who": "...", "do": "..."}], "object": "", "label": "", "creature": "", "keyword": ""}'

def _s(v): return str(v).strip() if isinstance(v,(str,int,float)) and not isinstance(v,bool) else ''
def _near(v,opts,alias={}):
    import unicodedata
    v=unicodedata.normalize('NFKD',_s(v).lower()).encode('ascii','ignore').decode().replace(' ','_'); v=alias.get(v,v)
    return v if v in opts else next((o for o in opts if v and (o.startswith(v) or v.startswith(o))),'')
def clean(data):
    """Valida lo que ha pedido la IA y prepara cada escena (nunca lanza error: lo que no existe se cambia por algo razonable)."""
    raw=data.get('cast') if isinstance(data.get('cast'),dict) else {}; cast={}
    for k,v in list(raw.items())[:6]:
        v=v if isinstance(v,dict) else {}
        cast[_s(k).lower()]=outfit({'role':_near(v.get('role'),ROLES),'sex':_s(v.get('sex')).lower()[:1],'skin':_near(v.get('skin'),SKIN),'hair':_near(v.get('hair'),HAIR),'style':_near(v.get('style'),HAIRSTYLES),'beard':_near(v.get('beard'),('barba','bigote')),'glasses':v.get('glasses') is True,'shirt':_near(v.get('shirt'),COLORS),'shorts':_near(v.get('shorts'),COLORS),'number':v.get('number')})
    foot='tbol' in str(data.get('category','')).lower() or any('num' in o for o in cast.values())
    if not cast: cast['protagonista']=outfit({'role':'futbolista' if foot else 'jugador'})
    prev='estadio_noche' if foot else 'foco'; run=0; last=None
    alt=('rueda_prensa','foco','calle') if foot else ('foco','salon_recreativo','tienda')
    for i,s in enumerate(data['scenes']):
        A=[]
        for a in (s.get('actors') if isinstance(s.get('actors'),list) else [])[:2]:
            if not isinstance(a,dict): continue
            w=_s(a.get('who')).lower(); o=cast.get(w) or next((q for k,q in cast.items() if w and (w in k or k in w)),None)
            if o is None: o=cast[w]=outfit({'role':_near(w,ROLES) or 'persona'})
            if any(o is q['o'] for q in A): continue
            A.append({'o':o,'do':_near(a.get('do'),ACTIONS) or 'hablar'})
        ob=_near(s.get('object'),OBJ); pl=_near(s.get('place'),PLACES) or prev; prev=pl
        if ob: s['creature'],s['icon']='',None
        if not A and not ob and not s.get('creature') and not s.get('icon'): A=[{'o':next(iter(cast.values())),'do':'hablar'}]
        run=run+1 if pl==last else 1; last=pl
        if run>3 and not any(a['do'] in('chutar','parar') for a in A):  # demasiadas escenas en el mismo sitio
            pl=alt[(i//4)%len(alt)]; last=pl; run=1
        lab=_s(s.get('label')).upper()[:16]
        if ob=='camiseta' and not lab.isdigit(): lab=''
        for a in A:
            if a['do'] in('chutar','parar') and pl not in('estadio_noche','estadio_dia','porteria','calle','playa'): pl='estadio_noche'
        s['_pro']={'place':pl,'actors':A,'object':ob,'label':lab}
