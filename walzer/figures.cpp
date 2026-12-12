// Titan Walzer: two-link IK, swept surfaces and an orthographic CPU z-buffer.
// Units: metres. Camera looks down the negative z axis and down toward y=0.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <vector>

namespace {
using std::max;
using std::min;
using std::sqrt;
constexpr float pi = 3.14159265359f;
constexpr float rad = pi / 180.f;

float clamp(float x) { return min(1.f, max(0.f, x)); }
float ease(float x) { x = clamp(x); return x*x*(3-2*x); }
float sq(float x) { return x*x; }
float mix(float a, float b, float t) { return a + (b-a)*t; }

struct V {
    float x,y,z;
    V operator+(V v) const { return {x+v.x,y+v.y,z+v.z}; }
    V operator-(V v) const { return {x-v.x,y-v.y,z-v.z}; }
    V operator*(float f) const { return {x*f,y*f,z*f}; }
    float dot(V v) const { return x*v.x+y*v.y+z*v.z; }
    float norm2() const { return dot(*this); }
    V unit() const { return *this*(1.f/sqrt(max(1.e-20f,norm2()))); }
    V perp(V axis) const { return (*this-axis*dot(axis)).unit(); }
    V cross(V v) const { return {y*v.z-z*v.y, z*v.x-x*v.z, x*v.y-y*v.x}; }
};
constexpr V Y{0,1,0};
V mix(V a,V b,float t) { return a+(b-a)*t; }
V forward(float yaw) { return {sinf(yaw),0,cosf(yaw)}; }
V left(float yaw) { return {cosf(yaw),0,-sinf(yaw)}; }

struct Person {
    float x,z,yaw,beat,speed;
    V color;
    float motif,arm[2],mirror,phase,vx,vz,bpm,previous,prevArm[2],prevMirror,cue;
    float level,prevLevel,hasFeet,stepClock;
    struct Target { float x,z,yaw; } foot[2];
};
static_assert(sizeof(Person)==31*sizeof(float));
enum { Travel,Rise,Sway,Turn,Reach,Low,Hold,Pulse };
struct Limbs {
    V hip,knee,ankle,ball,shoulder,elbow,wrist,hand;
};
struct Joints {
    V pelvis,waist,chest,neck,head;
    Limbs sides[2];
};
static_assert(sizeof(Joints)==21*sizeof(V));
struct Pose {
    Joints joints;
    V R,F; // anatomical left, front
    V chestLeft, chestFront, up, gaze, crown;
    V toe[2], footUp[2];
};

// Solve the plane through the ankle and the hip with the knee turned out.
V kneeIK(V hip,V ankle,V pole) {
    constexpr float thigh=.439f, tibia=.433f;
    V line=ankle-hip;
    float d=sqrt(max(1.e-8f,line.norm2()));
    V axis=line*(1.f/d);
    float a=(sq(thigh)-sq(tibia)+sq(d))/(2*d);
    return hip+axis*a+pole.perp(axis)*sqrt(max(0.f,sq(thigh)-a*a));
}

Pose pose(const Person& p) {
    Pose m{};
    Joints& j=m.joints;
    float t=ease(p.phase*p.cue/min(1.48f,max(.01f,.75f*p.cue)));
    auto weight=[&](int motif) {
        return mix(int(p.previous)==motif,int(p.motif)==motif,t);
    };
    float mirror=mix(p.prevMirror,p.mirror,t);
    float side=1-2*mirror;
    // Waltz fall on one, rise through two, soften at the end of three.
    float bar=p.beat*2*pi/3;
    float wave=.5f-.5f*cosf(bar);
    float low=weight(Low), hold=weight(Hold), rise=weight(Rise), sway=weight(Sway);
    float reach=weight(Reach), turn=weight(Turn), pulse=weight(Pulse);
    float level=mix(p.prevLevel,p.level,t);
    float crouch=max(low,clamp(-level)*(.39f+.61f*hold));
    float active=1-hold;
    float walk=ease(max(0.f,p.speed)/.65f);
    float step=max(walk,active*(1-.65f*low-.7f*reach));
    float beat=p.hasFeet?p.stepClock:p.beat+mirror;
    float transfer=sinf(pi*beat);
    V L=left(p.yaw), F=forward(p.yaw);
    m.R=L; m.F=F;
    V base=V{p.x,0,p.z};
    V stride=V{p.vx,0,p.vz}*(60.f/max(10.f,p.bpm));
    stride=stride*min(1.f,.67f/sqrt(stride.norm2()+1.e-8f));
    // A compact in-place weight change remains legible even with no travel.
    stride=stride+F*(.125f*(1.f-walk)*step);
    float depth=.226f*crouch+.06f*(1-wave)*pulse;
    float high=(.028f*rise+.024f*active+.022f*pulse)*wave+.019f*clamp(level);
    V center=base+L*(.030f*transfer*step)-F*(.079f*crouch);
    float height=.919f-depth-.036f*active*(1-wave)+high;
    for (int i=0;i<2;++i) {
        float s=i?-1.f:1.f;
        Limbs& b=j.sides[i];
        float f=beat+i; f-=2*floorf(f*.5f);
        // From contact to release the planted foot opposes root motion.
        // Through swing the Hermite return has matching speed at both ends.
        float swing=clamp(f-1);
        float shift=.5f-f+2*ease(swing);
        float flight=int(p.motif)==Hold?0.f:sq(sinf(pi*swing))*step;
        float lift=(.065f+.025f*pulse)*flight;
        float yaw=p.yaw+(p.hasFeet?p.foot[i].yaw:s*(.135f+.37f*crouch));
        V toe=forward(yaw);
        float roll=(.11f+.13f*rise)*wave*active+.28f*flight;
        m.toe[i]=toe*cosf(roll)-Y*sinf(roll);
        m.footUp[i]=Y*cosf(roll)+toe*sinf(roll);
        V offset=p.hasFeet ? L*p.foot[i].x+F*p.foot[i].z :
            L*(s*(.093f+.103f*crouch))+stride*shift+toe*.128f;
        b.ball=base+offset+Y*(.028f+lift);
        b.ankle=b.ball-m.toe[i]*.128f+m.footUp[i]*.044f;
        b.hip=center+L*(s*.088f);
        V d=b.ankle-b.hip; d.y=0;
        height=min(height,b.ankle.y+sqrt(max(.001f,sq(.870f)-d.norm2())));
    }
    j.pelvis=center+Y*height;
    for (int i=0;i<2;++i) {
        float s=i?-1.f:1.f;
        Limbs& b=j.sides[i];
        b.hip.y=height;
        b.knee=kneeIK(b.hip,b.ankle,F+L*(s*(.145f+.47f*crouch)));
    }

    // On a very close crossing, bias the knee poles outward without
    // changing either footprint or the lengths of the leg segments.
    float spacing=(j.sides[0].knee-j.sides[1].knee).dot(L);
    if(spacing<.155f) {
        float open=.145f+.47f*crouch+.5f*ease((.155f-spacing)/.10f);
        for(int i=0;i<2;++i) {
            Limbs& b=j.sides[i];
            b.knee=kneeIK(b.hip,b.ankle,F+L*(i?-open:open));
        }
    }

    // Rib cage follows the lower spine and gently counter-rotates.
    float lateral=side*sinf(bar*.5f)*(.061f*active+.178f*sway+.059f*turn);
    float pitch=.025f+.044f*walk+.32f*crouch-.087f*rise+.075f*reach+.052f*pulse*(1-wave);
    V up=(Y+L*lateral+F*pitch).unit();
    j.waist=j.pelvis+(Y+up).unit()*.154f;
    j.chest=j.waist+up*.183f;
    V spine=(up+L*(.3f*lateral)+F*(.12f*crouch)).unit();
    j.neck=j.chest+spine*.19f;
    float twist=.105f*cosf(pi*beat)*step+side*.124f*turn;
    V chestL=left(p.yaw+twist).perp(spine);
    V chestF=chestL.cross(spine);
    m.chestLeft=chestL; m.chestFront=chestF; m.up=spine;
    V crown=(Y+spine*.65f+F*(.25f*crouch-.082f*rise)).unit();
    m.crown=crown;
    m.gaze=forward(p.yaw+twist*.5f+side*.16f*turn).perp(crown);
    j.head=j.neck+crown*.164f+chestF*.018f;

    for (int i=0;i<2;++i) {
        float s=i?-1.f:1.f;
        Limbs& b=j.sides[i];
        float angle=mix(p.prevArm[i],p.arm[i],t)*rad;
        float breath=(.046f*active+.114f*pulse)*sinf(bar-.53f);
        float arc=std::clamp(angle+breath,.078f,pi-.114f);
        float scoop=.18f+.36f*reach+.08f*turn;
        float swing=s*.32f*cosf(pi*beat)*step*clamp(1.45f-angle);
        V sideAxis=chestL*s;
        b.shoulder=j.neck-spine*(.061f-.022f*clamp((angle-1.6f)*.7f))+sideAxis*.178f;
        V plane=sideAxis*cosf(scoop)+chestF*sinf(scoop);
        V tangent=chestF*cosf(scoop)-sideAxis*sinf(scoop);
        V direction=plane*sinf(arc)-spine*cosf(arc);
        float bend=.157f+.075f*clamp(1-angle)+.069f*crouch;
        V upper=(direction+tangent*(-bend-swing)+sideAxis*.027f).unit();
        V lower=(direction+tangent*(bend-swing)-spine*.058f).unit();
        V hand=(lower+tangent*.105f-spine*.029f).unit();
        b.elbow=b.shoulder+upper*.301f;
        b.wrist=b.elbow+lower*.266f;
        b.hand=b.wrist+hand*.157f;
    }
    return m;
}

using Byte=std::uint8_t;
struct RGB { Byte r,g,b; };
struct Pixel {
    int index;
    float depth[4];
    RGB sub[4];
};
struct Vertex {
    float x,y,z;
    V color;
};
struct Ring {
    float h,a,b,bias; // height along axis, radii, offset along front
    V color;
};
constexpr V ink{29,37,51}, hair{42,34,41}, porcelain{255,218,170}, cream{252,240,201};
constexpr int maxSides=36;

// Keep only covered samples in the depth buffer. This makes 2x antialiasing
// inexpensive when most of the view is empty floor.
struct Raster {
    int w,h,n;
    float scale,cx,cy,st,ct;
    V eye,sun,halfway,fill;
    RGB* pixels;
    std::vector<int> mapping;
    std::vector<Pixel> fragments;
    float cs[maxSides],sn[maxSides];

    void start(RGB* dst,int width,int height,float zoom,float x,float y,float tilt) {
        w=width; h=height;
        pixels=dst;
        scale=zoom; cx=x; cy=y;
        st=sinf(tilt); ct=cosf(tilt);
        eye={0,st,ct};
        sun=V{-.55f,.81f,.40f}.unit();
        halfway=(eye+sun).unit();
        fill=V{.83f,.20f,.52f}.unit();
        mapping.assign(size_t(w)*h,-1);
        fragments.clear();
        // Increase mesh density in close-ups.
        n=scale<80?10:scale<145?14:scale<270?20:scale<410?28:36;
        for (int i=0;i<n;++i) {
            cs[i]=cosf(i*2*pi/n);
            sn[i]=sinf(i*2*pi/n);
        }
    }

    Vertex project(V p,V norm,V color) const {
        float key=max(0.f,norm.dot(sun)), side=max(0.f,norm.dot(fill));
        float facing=clamp(norm.dot(eye));
        float spec=sq(sq(sq(sq(clamp(norm.dot(halfway))))));
        float shade=.565f+.443f*key+.172f*side+.081f*norm.y;
        float rim=sq(1.f-facing)*(.48f+.43f*norm.y);
        V lit=color*shade+V{35,32,28}*spec+V{51,61,73}*rim
              +V{17,13,10}*clamp(-norm.y);
        lit=lit*(.73f+.27f*clamp(p.y*8));
        return {2*(cx+scale*p.x)-.5f, 2*(cy+scale*(p.z*st-p.y*ct))-.5f,
                p.dot(eye),lit};
    }
    void tri(const Vertex& a,const Vertex& b,const Vertex& c) {
        float dx=b.x-a.x,dy=b.y-a.y,ex=c.x-a.x,ey=c.y-a.y,det=dx*ey-dy*ex;
        if(det<=1.e-6f) return;
        int x0=max(0,int(ceilf(min({a.x,b.x,c.x}))));
        int y0=max(0,int(ceilf(min({a.y,b.y,c.y}))));
        int x1=min(w*2-1,int(max({a.x,b.x,c.x})));
        int y1=min(h*2-1,int(max({a.y,b.y,c.y})));
        if(x0>x1 || y0>y1)return;
        float inv=1.f/det;
        dx*=inv; dy*=inv; ex*=inv; ey*=inv;
        for (int y=y0;y<=y1;++y) {
            float u0=(y-a.y)*ex, v0=(y-a.y)*dx;
            for (int x=x0;x<=x1;++x) {
                float u=(x-a.x)*ey-u0;
                float v=v0-(x-a.x)*dy;
                if(u<-.00001f || v<-.00001f || u+v>1.00001f) continue;
                float z=a.z+u*(b.z-a.z)+v*(c.z-a.z);
                int idx=(y/2)*w+x/2;
                int& entry=mapping[idx];
                if(entry<0) {
                    entry=int(fragments.size());
                    RGB bg=pixels[idx];
                    fragments.push_back({idx,{-1.e30f,-1.e30f,-1.e30f,-1.e30f},{bg,bg,bg,bg}});
                }
                Pixel& f=fragments[entry];
                int k=(y&1)*2+(x&1);
                if(z<=f.depth[k]) continue;
                f.depth[k]=z;
                V col=a.color*(1-u-v)+b.color*u+c.color*v;
                f.sub[k]={Byte(min(255.f,col.x)),Byte(min(255.f,col.y)),Byte(min(255.f,col.z))};
            }
        }
    }
    void resolve() {
        for(const auto& f : fragments) {
            auto a=f.sub;
            pixels[f.index]={Byte((a[0].r+a[1].r+a[2].r+a[3].r+2)/4),
                             Byte((a[0].g+a[1].g+a[2].g+a[3].g+2)/4),
                             Byte((a[0].b+a[1].b+a[2].b+a[3].b+2)/4)};
        }
    }

    // Orthogonal axes: B = A cross C. Smooth normals use neighbours on both
    // sides of each section, retaining the silhouette at elbows and knees.
    void loft(V origin,V A,V B,V C,std::initializer_list<Ring> profile,
              bool face=false) {
        Vertex pair[2][maxSides];
        const Ring* r=profile.begin();
        int last=int(profile.size())-1;
        for(int i=0;i<=last;++i) {
            Ring a=r[max(0,i-1)], b=r[min(last,i+1)], q=r[i];
            Vertex* row=pair[i&1];
            for(int j=0;j<n;++j) {
                V p=origin+C*q.h+A*(cs[j]*q.a)+B*(sn[j]*q.b+q.bias);
                V normal;
                if(q.a<.00001f) normal=C*(i==0?-1.f:1.f);
                else {
                    float da=cs[j]*q.b, db=sn[j]*q.a;
                    float slope=da*cs[j]*(b.a-a.a)+db*(sn[j]*(b.b-a.b)+b.bias-a.bias);
                    normal=((A*da+B*db)*(b.h-a.h)-C*slope).unit();
                }
                V col=q.color;
                if(face) {
                    float h=sn[j]+.44f-1.6f*clamp((q.h+.001f)*11.f);
                    col=mix(hair,col,ease((h-.15f)*3));
                }
                row[j]=project(p,normal,col);
            }
            if(!i) continue;
            Vertex* old=pair[(i-1)&1];
            for(int j=0;j<n;++j) {
                int k=(j+1)%n;
                tri(old[j],old[k],row[j]);
                tri(old[k],row[k],row[j]);
            }
        }
    }
    void oval(V p,V A,V B,V C,float a,float b,float c,V color) {
        loft(p,A,B,C,{{-c,0,0,0,color},{-.68f*c,.74f*a,.74f*b,0,color},
             {0,a,b,0,color},{.68f*c,.74f*a,.74f*b,0,color},{c,0,0,0,color}});
    }
    void tube(V p,V q,V hint,float r,float middle,float end,V a,V b) {
        V axis=(q-p).unit();
        float len=(q-p).dot(axis);
        V A=hint.perp(axis), B=A.cross(axis);
        loft(p,A,B,axis,{
            {-r,0,0,0,a},{-.63f*r,.82f*r,.82f*r,0,a},{0,r,r,0,a},
            {len*.28f,middle,1.05f*middle,0,a},
            {len*.70f,mix(middle,end,.73f),mix(middle,end,.62f),0,b},
            {len,end,end,0,b},{len+.68f*end,.74f*end,.74f*end,0,b},
            {len+end,0,0,0,b}});
    }

    // Radially softened ellipses in the floor plane. Two contacts sit under
    // each shoe, and broader penumbrae carry the oblique studio light.
    void shadow(V p,float radius,float opacity) {
        float x0=cx+p.x*scale, y0=cy+p.z*scale*st;
        float rx=max(1.f,radius*scale),ry=max(1.f,rx*st);
        int xl=max(0,int(x0-rx)),xr=min(w-1,int(x0+rx));
        int yl=max(0,int(y0-ry)),yr=min(h-1,int(y0+ry));
        for(int y=yl;y<=yr;++y) {
            float f=1.f-sq((y-y0)/ry);
            for(int x=xl;x<=xr;++x) {
                float d=f-sq((x-x0)/rx);
                if(d<=0)continue;
                float q=opacity*d*d;
                RGB& c=pixels[y*w+x];
                c={Byte(c.r*(1-q)+.5f),Byte(c.g*(1-.91f*q)+.5f),Byte(c.b*(1-.79f*q)+.5f)};
            }
        }
    }
    void ground(const Pose& m) {
        const auto& j=m.joints;
        V offset{.38f,0,-.28f};
        shadow(j.pelvis,.56f,.127f);
        shadow(j.chest+offset*.72f,.55f,.09f);
        shadow(j.head+offset*1.35f,.48f,.069f);
        for(const auto& b:j.sides) {
            shadow(b.knee+offset*.39f,.245f,.09f);
            shadow(b.elbow+offset*.92f,.27f,.048f);
            shadow(b.ankle,.168f,.47f/(1.f+max(0.f,b.ankle.y-.072f)*34.f));
            shadow(b.ball,.155f,.48f/(1.f+max(0.f,b.ball.y-.028f)*47.f));
        }
    }
    void render(const Pose& m,V hue) {
        const auto& j=m.joints;
        V L=m.R,F=m.F,A=m.chestLeft,B=m.chestFront,C=m.up;
        V tights=mix(ink,hue,.31f), shoe=mix(ink,hue,.14f);
        V trim=mix(cream,hue,.18f);
        for (int i=0;i<2;++i) {
            const Limbs& b=j.sides[i];
            V toe=m.toe[i], up=m.footUp[i], across=up.cross(toe);
            // Slipper sole balanced about the ball of the foot during rise.
            loft(b.ball,across,up*(-1.f),toe,{
                {-.193f,0,0,-.014f,shoe},{-.175f,.032f,.037f,-.009f,shoe},
                {-.139f,.037f,.056f,-.028f,shoe},{-.102f,.035f,.043f,-.015f,shoe},
                {-.054f,.039f,.028f,.0f,shoe},{.0f,.048f,.028f,0,shoe},
                {.039f,.043f,.022f,.005f,shoe},{.064f,0,0,.005f,shoe}});
            // Both sides of the short costume follow the upper thighs, so
            // the hem follows a deep plié without cutting into the leg.
            V axis=(b.knee-b.hip).unit();
            V acrossLeg=L.perp(axis), along=acrossLeg.cross(axis);
            loft(b.hip,acrossLeg,along,axis,{
                {-.058f,0,0,0,hue*.82f},{-.032f,.066f,.071f,0,hue*.91f},
                {.018f,.081f,.086f,0,hue},{.083f,.085f,.090f,0,hue},
                {.137f,.082f,.087f,0,hue*.91f},{.140f,.078f,.081f,0,tights*.81f},
                {.240f,.067f,.070f,0,tights},{.382f,.051f,.053f,0,tights},
                {.438f,.049f,.049f,0,tights},{.469f,.037f,.037f,0,tights},
                {.486f,0,0,0,tights}});
            tube(b.knee,b.ankle,L,.049f,.052f,.029f,tights,tights*.82f);
        }

        // Fitted dance costume with a pale waist sash.
        loft(j.pelvis,L,F,Y,{
            {-.101f,0,0,0,hue*.67f},{-.090f,.091f,.063f,0,hue*.89f},
            {-.069f,.144f,.099f,0,hue},{-.022f,.170f,.123f,0,hue},
            {.028f,.164f,.122f,0,hue},{.069f,.149f,.115f,0,hue},
            {.132f,.124f,.096f,0,hue*.80f},
            {.152f,.111f,.086f,0,hue*.77f},{.166f,0,0,0,hue*.77f}});
        loft(j.waist,A,B,C,{
            {-.060f,0,0,0,hue*.84f},{-.043f,.131f,.098f,0,hue*.84f},
            {0,.127f,.098f,0,hue*.89f},{.080f,.134f,.100f,0,hue},
            {.168f,.151f,.115f,0,hue},{.249f,.169f,.120f,0,hue},
            {.310f,.187f,.103f,0,hue},{.342f,.152f,.081f,0,hue},
            {.365f,.085f,.059f,0,hue},{.381f,0,0,0,hue}});
        loft(j.waist,A,B,C,{
            {-.039f,.141f,.109f,0,trim},{-.011f,.138f,.105f,0,trim},
            {.004f,.135f,.105f,0,trim}});
        tube(j.neck-C*.048f,j.head-m.crown*.082f,A,.055f,.050f,.050f,
             porcelain*.7f,porcelain*.84f);
        V gaze=m.gaze,crown=m.crown,across=crown.cross(gaze);
        loft(j.head,across,gaze,crown,{
            {-.123f,0,0,.03f,porcelain},{-.106f,.046f,.059f,.024f,porcelain},
            {-.074f,.064f,.081f,.012f,porcelain},{-.014f,.081f,.098f,0,porcelain},
            {.048f,.083f,.100f,-.006f,porcelain},{.080f,.074f,.086f,-.009f,porcelain},
            {.108f,.051f,.060f,-.012f,porcelain},{.126f,0,0,-.012f,hair}},true);
        oval(j.head+gaze*.094f-crown*.021f,across,gaze,crown,
             .015f,.025f,.028f,porcelain);
        if(scale>120.f) {
            for(float s:{-1.f,1.f}) {
                oval(j.head+gaze*.087f+across*(s*.032f)-crown*.001f,
                     across,gaze,crown,.012f,.006f,.005f,ink);
            }
        }
        for(int i=0;i<2;++i) {
            const Limbs& b=j.sides[i];
            tube(b.shoulder,b.elbow,B,.056f,.050f,.036f,hue,hue*.89f);
            tube(b.elbow,b.wrist,B,.035f,.040f,.024f,hue*.94f,hue);
            V axis=(b.hand-b.wrist).unit(), lateral=B.perp(axis);
            V inner=lateral.cross(axis);
            loft(b.wrist,lateral,inner,axis,{
                {-.028f,.028f,.027f,0,trim},{.001f,.027f,.026f,0,trim},
                {.006f,.024f,.023f,0,porcelain},{.056f,.036f,.026f,0,porcelain},
                {.092f,.034f,.021f,0,porcelain},{.144f,.022f,.014f,0,porcelain},
                {.157f,0,0,0,porcelain}});
        }
    }
};
} // namespace

extern "C" void titan_joints(const Person* person,Joints* out) {
    *out=pose(*person).joints;
}
extern "C" void titan_draw(RGB* rgb,int w,int h,const Person* p,int count,
                           float scale,float cx,float cy,float tilt) {
    static thread_local Raster renderer;
    renderer.start(rgb,w,h,scale,cx,cy,tilt);
    std::vector<Pose> poses;
    poses.reserve(count);
    for(int i=0;i<count;++i) {
        poses.push_back(pose(p[i]));
        renderer.ground(poses.back());
    }
    for(int i=0;i<count;++i)renderer.render(poses[i],p[i].color);
    renderer.resolve();
}
