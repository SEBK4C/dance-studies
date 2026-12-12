#include <cmath>
#include <algorithm>
#include <vector>
using namespace std;
struct Vec {
 float x,y,z;
 Vec operator+(Vec v)const{return {x+v.x,y+v.y,z+v.z};}
 Vec operator-(Vec v)const{return {x-v.x,y-v.y,z-v.z};}
 Vec operator*(float f)const{return {x*f,y*f,z*f};}
 float dot(Vec v)const{return x*v.x+y*v.y+z*v.z;}
 Vec unit()const{return *this*(1.f/sqrtf(dot(*this)+1e-18f));}
};
struct Vertex{Vec p,n,c;};
struct Tri{Vertex a,b,c;};
struct Sphere{Vec c;float r;};
struct Pt{float x,y,z;Vec col;};
float sat(float v){return min(1.f,max(0.f,v));}
extern "C" void draw(unsigned char *img,int w,int h,Vec *cam,float f,Vertex *v,int nv,int *ind,int nt,Sphere *s,int ns){
 Vec eye=cam[0],rt=cam[1],up=cam[2],look=cam[3];
 auto project=[&](Vec p){
    Vec d=p-eye;float z=d.dot(look);
    return Pt{w/2+f*d.dot(rt)/z,h/2-f*d.dot(up)/z,z,{}};
 };
 vector<float> depth(w*h,100),shade(w*h,0.f);
 Vec light=Vec{-.35,.45,.83}.unit(), fill=Vec{.65,-.67,.43}.unit();
 for(int i=0;i<ns;++i){
   auto [c,r]=s[i];
   float gap=max(0.f,c.z-r);
   for(int layer=0;layer<2;layer++){
    Vec q={c.x+.22f*gap*layer,c.y-.32f*gap*layer,0};
    Pt p=project(q);
    float R=r*(layer?1.12f:.65f)+(layer?.49f:.25f)*gap;
    float alpha=(layer?.18f:.75f)*powf(r/(r+(layer?.65f:2.7f)*gap),2);
    float a=R*f/p.z,b=a*eye.z/p.z;
    for(int y=max(0,int(p.y-b*3));y<min(h,int(p.y+b*3)+1);y++){
      float dy=(y-p.y)/b;
      float A=alpha*expf(-.5f*dy*dy);
      for(int x=max(0,int(p.x-a*3));x<min(w,int(p.x+a*3)+1);x++){
       float dx=(x-p.x)/a;
       shade[y*w+x]+=A*expf(-.5f*dx*dx);
      }
    }
   }
 }
 for(int i=0;i<w*h;++i)if(shade[i]>.0001f){
   float q=1-expf(-shade[i]);
   for(int k=0;k<3;k++)img[i*3+k]*=1-(.73f-.05f*k)*q;
 }
 vector<Pt> pts(nv);
 for(int i=0;i<nv;++i){
    Vec p=v[i].p, n=v[i].n,view=(eye-p).unit();
    float ao=0;
    for(int j=0;j<ns;++j){
     Vec d=s[j].c-p; float d2=d.dot(d),r=s[j].r;
     if(d2>25*r*r)continue;
     float dp=d.dot(n);
     if(dp>-.45f*r)ao+=max(0.f,(dp+.45f*r)/sqrtf(d2+.2f*r*r))*min(.9f,r*r/(d2+1e-7f));
    }
    float ambient=(1-.47f*sat(.28f*ao))*(1-.46f*expf(-p.z*24));
    float diff=.59f+.40f*max(0.f,n.dot(light))+.17f*max(0.f,n.dot(fill))+.115f*n.z;
    float spec=powf(sat(n.dot((light+view).unit())),34)*33+powf(sat(n.dot((fill+view).unit())),21)*17;
    float rim=powf(1-sat(n.dot(view)),3)*(.5f+.45f*n.z);
    Vec col=(v[i].c*diff+Vec{1,.98,.93}*spec+Vec{48,59,68}*rim+Vec{15,11,8}*sat(-n.z))*ambient;
    pts[i]=project(p);pts[i].col=col;
 }
 for(int k=0;k<nt;++k){
    auto a=pts[*ind++],b=pts[*ind++],c=pts[*ind++];
    float x1=b.x-a.x,y1=b.y-a.y,x2=c.x-a.x,y2=c.y-a.y,det=x1*y2-x2*y1;
    if(fabsf(det)<1e-5)continue;
    int x0=max(0,int(ceilf(min({a.x,b.x,c.x})))),xm=min(w-1,int(max({a.x,b.x,c.x})));
    int y0=max(0,int(ceilf(min({a.y,b.y,c.y})))),ym=min(h-1,int(max({a.y,b.y,c.y})));
    for(int y=y0;y<=ym;++y){
     for(int x=x0;x<=xm;++x){
      float u=((x-a.x)*y2-(y-a.y)*x2)/det,t=((y-a.y)*x1-(x-a.x)*y1)/det;
      if(u<-.00001f||t<-.00001f||u+t>1.00001f)continue;
      int idx=y*w+x;
      float z=a.z+u*(b.z-a.z)+t*(c.z-a.z);
      if(z>=depth[idx])continue;
      depth[idx]=z;
      Vec color=a.col*(1-u-t)+b.col*u+c.col*t;
      auto pixel=img+idx*3;
      pixel[0]=min(color.x,255.f);pixel[1]=min(color.y,255.f);pixel[2]=min(color.z,255.f);
     }
    }
 }
}
