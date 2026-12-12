#include <vector>
#include <cmath>
#include <algorithm>
using namespace std;
struct P {
 double x,y;
 P operator+(P b)const{return {x+b.x,y+b.y};}
 P operator-(P b)const{return {x-b.x,y-b.y};}
 P operator*(double k)const{return {x*k,y*k};}
 double square()const{return x*x+y*y;}
};
// Position-based solver. Time is treated as an extra mesh dimension.
extern "C" void relax(P *p,int T,int N,double dt) {
 vector<P> ref(p,p+T*N), delta(N*T);
 for(int pass=0;pass<180;pass++){
    double alpha=pass<80?.06:pass<135?.018:pass<155?.004:0;
    for(int t=1;t<T-1;t++)for(int n=0;n<N;n++){
        int i=t*N+n;
        delta[i]=(ref[i]-p[i])*alpha+(p[i+N]+p[i-N]-p[i]*2.)*(pass<160?.26:.03);
    }
    for(int i=N;i<(T-1)*N;i++)p[i]=p[i]+delta[i];
    for(int t=0;t<T;t++){
        int b=t*N;
        for(int i=b;i<b+N;i++)for(int j=b;j<i;j++){
            P v=p[i]-p[j];
            if(v.square()>=1.39*1.39)continue;
            if(v.square()<1e-12)v={.0001,0};
            P d=v*((1.39/sqrt(v.square())-1)*.49);
            p[i]=p[i]+d;p[j]=p[j]-d;
        }
    }
    for(int i=N;i<N*T;i++){
        P v=p[i]-p[i-N];
        if(v.square()<pow(2.15*dt,2))continue;
        P d=v*((1-2.15*dt/sqrt(v.square()))*.5);
        p[i]=p[i]-d;p[i-N]=p[i-N]+d;
    }
 }
}
