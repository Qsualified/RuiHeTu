"""宫城内外的屋宇与庭树。中景的阙门、街廊、院墙均有实体进深。"""
import bpy
from math import sin,cos,tau,pi,sqrt,radians
from mathutils import Vector
import random
from arch_geometry import Mesh,PALETTE,_finish
from masonry import instance,plinth


def pavilion(name,w,d,eaves,rise,bays,steps=1,fine=False,open_bays=False):
    """An enclosed timber hall, tower or open-sided gallery on a coursed base."""
    group=bpy.data.collections.new(name)
    frame=Mesh()
    roof=Mesh()
    base=.55 if fine else .28
    plinth(frame,0,0,(w-.69,d-.69),(w-.89,d-.89),-.07,base-.12,'brick')
    frame.box((0,0,base-.07),(w-.41,d-.41,.14),'limestone')
    if fine:
        for s in (-1,1):
            for k in range(4):
                frame.box((0,s*(d*.5-.082+k*.285),.242-k*.067),(w*.282,.31,.484-k*.133),'slab')
    rng=random.Random(bays+steps*10)
    for level in range(steps):
        shrink=1-level*.119
        half=w*shrink/2
        depth=d*shrink/2
        height=eaves+level*(eaves-.29)
        start=base if level==0 else height-eaves+.45
        col=.135*eaves/4 if fine else .111
        offset=1.48 if fine else .816
        core_w=half-offset
        core_d=depth-offset
        if not open_bays:
            frame.box((0,0,(height+start)/2),(1.92*core_w,1.8*core_d,height-start),'brown')
        for s in (-1,1):
            for j in range(bays+1):
                x=core_w*(2*j/bays-1)
                frame.lathe([(x,core_d*s,start,col*1.12),(x,core_d*s,height-.31,col)],'pillar' if fine else 'brown',8 if fine else 5)
                if fine:
                    frame.box((x,s*core_d,start+.117),(.485,.49,.234),'trim')
                    for k in range(3):
                        frame.box((x,s*(core_d+.15*k),height-1.194+k*.278),
                                  (.566+.435*k,.523+k*.378,.26),'jade' if k==1 else 'red')
                if j<bays and not open_bays:
                    span=2*core_w/bays
                    y=s*(core_d*.904)
                    u=x+span/2
                    frame.box((u,y,start+(height-start)*.47),(span-.182,.153,(height-start)*.893),'red' if fine else 'brown')
                    glass=rng.choice(('dusk','dusk','dusk','window'))
                    frame.box((u,y+s*.082,start+(height-start)*.528),(span-.32,.053,.491*(height-start)),glass)
                    if fine:
                        for k in range(1,12):
                            frame.box((x+span*k/12,y+s*.117,start+(height-start)*.526),(.059,.067,.518*(height-start)),'brown')
                        for k in range(7):
                            frame.box((u,y+s*.117,start+(height-start)*(.291+.08*k)),(span-.36,.067,.045),'brown')
            for level_z,dz,hue in [(-.325,.49,'jade' if fine else 'brown'),(-.69,.27,'red')]:
                frame.box((0,s*core_d,height+level_z),(2*core_w+.436,.471,dz),hue)
                frame.box((s*core_w,0,height+level_z),(.481,2*core_d+.326,dz),hue)
            for j in (-1,0,1):
                frame.lathe([(s*core_w,j*core_d*.50,start,col),(s*core_w,j*core_d*.50,height-.23,col)],'red' if fine else 'dark',7)
            frame.box((0,s*depth,height-.091),(half*2,.179,.136),'brown')
        frame.box((0,0,height-.12),(half*1.93,depth*1.97,.227),'brown')
        # Swept hipped roofs. The outline and the courses follow the same raised corners.
        h=rise*(1.-.04*level) if level==steps-1 else rise*.72
        def point(u,v,t):
            x=half-t*(depth-.062)
            y=depth-t*(depth-.062)
            lift=h*.181*(abs(u*v)**5)*(1-t)**3
            return x*u,y*v,height+h*(.453*t+.547*t*t)+lift
        samples=24 if fine else 10
        borders=[(-1+2*j/samples,-1) for j in range(samples)]
        borders += [(1,-1+4*j/samples) for j in range(samples//2)]
        borders += [(1-2*j/samples,1) for j in range(samples)]
        borders += [(-1,1-4*j/samples) for j in range(samples//2)]
        folds=7 if fine else 4
        sections=[[point(u,v,i/folds) for u,v in borders] for i in range(folds+1)]
        roof.loft(sections,rng.choice(('tile','darktile','pale' if not fine else 'tile')),True)
        for s in (-1,1):
            for k in (-1,1):
                roof.tube([point(s,k,j/folds) for j in range(folds+1)],.109 if fine else .079,'ridge',7)
            if fine and level==steps-1:
                u=s*(half-depth)
                top=height+h
                for z,dx,width in [(0,0,.15),(.23,-.077,.216)]:
                    roof.box((u+dx*s,0,top+z),(width*1.6,.346,.25),'dragon')
                roof.tube([(u+s*a,0,top+b) for a,b in [(.011,.22),(.165,.54),(.16,1.14),(-.29,1.424),(-.505,1.683)]],
                          [.428,.369,.314,.22,.023],'dragon',8)
            if fine:
                count=round(half*2/.337)
                for j in range(1,count):
                    x=half*(2*j/count-1)
                    end=min(1,(half-abs(x))/depth)
                    coords=[]
                    for k in range(6):
                        t=end*k/5
                        u=x/(half-(depth-.062)*t)
                        a,b,c=point(u,s,t)
                        coords.append((a,b,c+.024))
                    roof.tube(coords,.071,'pale' if j%5==3 else 'tile',5)
        roof.box((0,0,height+h+.118),(2*(half-depth)+.534,.328,.317),'ridge')
    frame.object(group,'额柱 · 槛墙与纱窗')
    roof.object(group,'四阿卷杀 · 脊饰')
    return group


def wall_and_lane():
    wall=Mesh()
    for s in (-1,1):
        for u in (52.2,111.8,171.36,230.63):
            wall.box((s*u,243,1.66),(.886,409,3.43),'red' if u==52.2 else 'white')
            wall.box((s*u,243,.412),(1.22,409,.883),'brick')
            wall.box((s*u,243,3.505),(1.662,409,.321),'tile')
            wall.box((s*u,243,3.716),(.45,409,.238),'ridge')
        for i,y in enumerate((53,109,166,223,280,337,394,451)):
            for x,w in [(101,97.5),(193,56),(252,45)]:
                wall.box((x*s,y,1.508),(w,.932,3.121),'white' if i%3 else 'red')
                wall.box((x*s,y,.394),(w,1.054,.859),'brick')
                wall.box((x*s,y,3.184),(w+.23,1.327,.313),'darktile')
        for x in (71.51,115.09,163.,216.106,272.):
            wall.box((x*s,-236,1.388),(.816,281,2.849),'white')
            wall.box((x*s,-236,2.89),(1.052,281,.247),'tile')
        for y in (-65,-110,-155,-200,-245,-290,-335):
            wall.box((185*s,y,1.138),(185,.546,2.443),'limestone')
            wall.box((185*s,y,2.437),(185,.897,.304),'tile')
    return wall


def precincts(coll,arc):
    hall=pavilion('大庆殿 · 宫苑远景',59.,30.,9.66,7.8,9,2,True)
    gate=pavilion('大庆门 · 正衙',37.,17.,7.54,5.54,7,1,True)
    court=pavilion('庑殿 · 廨宇',26.,14.,5.19,4.33,5,1,True)
    wing=pavilion('回廊 · 绕院',18.,6.65,4.184,2.16,4,1,True,True)
    porch=pavilion('御廊 · 外街',16.42,8.125,4.378,2.253,4,1,True,True)
    tower=pavilion('街鼓楼 · 复檐',16.31,12.95,6.786,4.54,3,2,True)
    small=pavilion('宫巷 · 舍',20.85,9.33,4.46,2.796,5)
    secondary=pavilion('门阁 · 复屋',19.936,10.514,5.193,3.77,3,2)
    town=pavilion('坊 · 店舍',11.022,7.193,3.918,2.567,3)
    wall_and_lane().object(coll,'院垣 · 分隔坊巷')
    instance(coll,gate,(0,84,0))
    instance(coll,hall,(0,179,0))
    instance(coll,hall,(0,277,0),0,(.775,.775,.63))
    instance(coll,court,(0,219,0))
    instance(coll,gate,(0,318,0))
    instance(coll,court,(0,358,0))
    instance(coll,hall,(0,410,0),0,(.755,)*3)
    rng=random.Random(1125)
    dais=Mesh()
    for s in (-1,1):
        for i in range(4):
            instance(coll,wing,(s*43.163,98+i*17.97,-.003),pi/2)
        # The inland halls are seen over the shoulder of the eastern crane.
        for y,w,d,kind in [(113.,11.67,17.89,'tower'),(149.,15.94,23.42,'wing')]:
            x=s*29.87
            plinth(dais,x,y,(w,d),(w-.37,d-.37),-.065,.894,'brick')
            dais.box((x,y,.944),(w+.05,d+.053,.235),'trim')
            for i in range(6):
                h=1.0615*(6-i)/7
                dais.box((x-s*(w/2+.173+i*.333),y,h*.5),(.34,d*.241,h),'slab')
            instance(coll,arc[kind],(x,y,1.0615),-s*pi/2,name='内廷 · '+kind)
        for y in (84,181,217,315,358):
            instance(coll,wing,(s*29.481,y,0))
        for j in range(7):
            for k in range(4):
                x=s*(82.296+59.66*k)
                y=80.7+56.64*j
                building=court if k==0 and j<3 else (secondary if (j+2*k)%4==1 else small)
                scl=rng.uniform(.91,1.22)
                instance(coll,building,(x,y+14.11,0),0,(scl,scl,scl*rng.uniform(.89,1.21)))
                instance(coll,small,(x,y-15.519,.001),0,(1.,1.,.877))
                for q in (-1,1):
                    instance(coll,small,(x+s*q*19.349,y,-.011),-s*q*pi/2,(1.181,1.,.931))
        for j in range(6):
            instance(coll,secondary,(s*30.49,235+j*32.,0),pi/2)
        for x in (103,151,198,241,274):
            instance(coll,gate if x==151 else small,(s*x,31.4,0))
            instance(coll,small,(s*x,-25.19,0),pi/2,(1.562,1.36,1))
        for j in range(15):
            instance(coll,porch,(46.965*s,-100.81-j*16.41,0),pi/2)
        for j in (0,1,2,3):
            instance(coll,tower,(s*59.63,-105.44-j*68.78,-.01),-s*pi/2)
            instance(coll,court,(s*59.63,-137.43-j*68.78,-.01),-s*pi/2)
        for ix in range(5):
            for iy in range(7):
                x=s*(96+49.77*ix)
                y=-87.47-45*iy
                front=secondary if (ix+iy)%4==2 else small
                instance(coll,front,(x,y+11.1,0))
                instance(coll,small,(x,y-10.5,0))
                for v in (-1,1):
                    instance(coll,town,(x+v*16.43,y,-.016),pi/2,(1.42,1.,rng.uniform(.9,1.23)))
    dais.object(coll,'内廷 · 白石台阶')
    # Outer wards break up the horizon from every direction, including reverse views.
    for i in range(3):
        for j in range(27):
            for side in (-1,1):
                x=side*rng.uniform(309+i*51,342+i*51)
                y=-430+j*34+rng.uniform(-4,4)
                obj=rng.choice([small,small,secondary,town])
                instance(coll,obj,(x,y,0),rng.choice([0,pi/2]),(1.44,1.21,rng.uniform(.97,2.1)))
    for s in (-1,1):
        for i in range(18):
            instance(coll,secondary,((i-8.5)*33.66,s*448.322,0),0,(1.32,1.236,rng.uniform(1.,1.76)))


def winter_tree(name,seed,evergreen):
    rng=random.Random(seed)
    wood=Mesh()
    def curve(base,direction,length,radius,order):
        points=[base]
        for k in range(3):
            direction=(direction+Vector((rng.uniform(-.22,.22),rng.uniform(-.22,.22),.049 if k<2 else .097))).normalized()
            points.append(points[-1]+direction*length/3)
        wood.tube(points,[radius*k for k in (1,.82,.59,.27 if order else .035)],'bark',7 if order>2 else 4)
        if order:
            for j in range(3 if order>1 else 2):
                a=rng.random()*tau+j*2.35
                d=Vector((cos(a),sin(a),rng.uniform(-.23,.83)))
                reach=(d*(1 if j else .43)+direction*(.72 if j else 1.3)).normalized()
                curve(points[-1-(j>0)],reach,length*rng.uniform(.57,.772),radius*(.61 if j==0 else .45),order-1)
        elif evergreen:
            for j in range(6):
                t=rng.random()*tau
                center=points[-1]+Vector((rng.uniform(-.42,.42),rng.uniform(-.42,.42),rng.uniform(-.12,.37)))
                r=rng.uniform(.26,.68)
                rings=[]
                for k in range(3):
                    ring=[]
                    for u in range(7):
                        a=u*tau/7+t
                        w=r*(1. if k==1 else .51)*rng.uniform(.78,1.42)
                        ring.append(center+Vector((w*cos(a),w*sin(a),.167*(k-1)+rng.uniform(-.121,.154))))
                    rings.append(ring)
                wood.loft(rings,'pine' if j%2 else 'pine2',False)
    curve(Vector((0,0,-.047)),Vector((.06,0,1)),3.82,.282,4 if evergreen else 5)
    group=bpy.data.collections.new(name)
    wood.object(group,'苍松' if evergreen else '疏枝')
    return group


def environs(coll):
    _finish('pine','冬青 · 墨','twig',('0f1b1c','182220','213129','364330','506047'),.79)
    _finish('pine2','冬青 · 明','twig',('101818','1a302a','2f4538','405646','56624c'),.77)
    _finish('bark','木皮','column',('1b1716','261e1a','352e24','574230','44372b'),.85)
    trees=[winter_tree('禁苑 · 疏木 %d'%i,1112+173*i,i>=2) for i in range(4)]
    rng=random.Random(134)
    bases=Mesh()
    for s in (-1,1):
        for i in range(13):
            x=s*38.743
            y=-89.43-18.43*i
            u=rng.uniform(.703,1.04)
            instance(coll,trees[i%2],(x,y,.007),rng.random()*tau,(u,)*3)
            bases.box((x,y,.023),(2.209,2.217,.128),'bed')
            for k in (-1,1):
                bases.box((x+k*1.098,y,.106),(.186,2.242,.286),'trim')
                bases.box((x,y+k*1.089,.112),(2.023,.168,.286),'trim')
        groves=[(44.56,34.),(44.56,68.),(17.19,127.),(44.56,204.)]
        for i in range(3):
            for y in (80.7,137.34,193.98,250.62):
                groves.append((82.296+59.66*i,y))
        for x,y in groves:
            for j in (-1,1):
                u=rng.uniform(.774,1.27)
                instance(coll,rng.choice(trees),(s*x+5*j,y+j*2.17,0),rng.random()*tau,(u,)*3)
        for y in [-42.,-61.,-78.]:
            for j in range(4):
                u=rng.uniform(.886,1.424)
                instance(coll,trees[j],(s*(77.42+5*j),y+rng.uniform(-4.7,4.7),0),rng.random()*tau,(u,)*3)
    bases.object(coll,'廊前树池',.011)


def build(scene,arc):
    coll=bpy.data.collections.new('05  汴京 ｜ 宫阙剪影 · 御廊 · 街坊 · 冬木')
    scene.collection.children.link(coll)
    precincts(coll,arc)
    environs(coll)

