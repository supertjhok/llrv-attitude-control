// Sampled pitch plant with continuous-time actuator, pilot delay and relay.
#include <cmath>
#include <algorithm>
#include <random>
#include <vector>
#ifdef _WIN32
#define API extern "C" __declspec(dllexport)
#else
#define API extern "C"
#endif

// N periods / model second, independent q and theta read windows. Jet time
// is not rounded to a clock edge. Feedforward and ADC-free states are real.
API int sc_loop(int N,int seed,int capacity,const double* par,double* edges,double* states) {
    const double lead=par[0], gq=par[1],gy=par[2],bq=par[3],by=par[4],
        nq=par[5],ny=par[6],readQ=par[7],readY=par[8],cross=par[9],
        latency=par[10], phase=par[11];
    const double h=1./N;
    const int delay=N/10;
    std::vector<double> pq(delay),py(delay);
    std::mt19937_64 gen(seed);
    std::normal_distribution<double> gauss;
    auto noise=[&](double a){return a?gauss(gen)*a:0.;};
    double T=0,tt=0,jet=0,q=noise(par[12]),y=noise(par[13]),Q=0,Y=0,F=0;
    double pastQ=0,pastY=0;
    int count=0,next=0;
    auto thrust=[&](double time) {
        auto advance=[&](double t) {
            T+=(jet-T)*(-std::expm1(-(t-tt)/.05));
            tt=t;
        };
        while(next<count && edges[2*next]<=time){
            advance(edges[2*next]); jet=edges[2*next+1]; ++next;
        }
        advance(time);
        return T;
    };
    // Optional first-order reconstruction. The two delayed slopes arrive
    // with the corresponding held samples. Split at dead-band crossings.
    const bool ramp=par[15]!=0;
    double dQ=0,dY=0,pdQ=0,pdY=0;
    std::vector<double> sq(delay),sy(delay);
    // Optional two-part read. Follow the settled state during acquisition,
    // then release the current pump. Store both segments for the delayed pilot.
    const bool pump=par[15]==2 || par[15]==4;
    // Optional SKY130 fit. Drift is a fraction of the stored voltage per
    // transfer. Three tested amplitudes determine the even polynomial.
    // Mode 5 appends interleaved (rate, angle) differential sample errors
    // in normalized units. The rate sample also drives the second stage.
    const bool sampled=par[15]==5;
    const bool retention=par[15]==3 || par[15]==4 || sampled;
    auto drift=[&](double x,int k){
        if(!retention)return 0.;
        if(pump)k+=6;
        const double v=x*x;
        return x*(par[k]+v*(par[k+1]+v*par[k+2]));
    };
    const double span=pump?par[16]:0;
    const double origin=pump?par[17]:0;
    const double slopeGain=pump?par[18]:1;
    const double linearGain=pump?par[19]:0, cubic=pump?par[20]:0;
    const double start=pump?par[21]:(sampled?.9:.8);
    const double back=sampled?-.1:-.2;
    std::vector<double> tq(delay),ty(delay);
    auto released=[&](double state,double slope){
        return state*(1+linearGain+cubic*state*state)+origin*h*slope;
    };
    auto linear=[&](double start,double dt,double u,double slope){
        // Exact response of tau*F' + F = u + slope*t. At most one extremum.
        const double tau=.04, initial=F;
        auto value=[&](double t){
            return initial+slope*t-(u-initial-slope*tau)*std::expm1(-t/tau);
        };
        auto piece=[&](double left,double right){
            auto relay=[](double x){return (x>.2)-(x<-.2);};
            int a=relay(value(left)), b=relay(value(right));
            const int sign=b>a?1:-1;
            for(int old=a;old!=b;old+=sign){
                if(count>=capacity)return false;
                double l=left,r=right,threshold=(2*old+sign)*.2;
                for(int j=0;j<40;++j){
                    double m=(l+r)*.5;
                    if(sign*(value(m)-threshold)<0) l=m; else r=m;
                }
                edges[2*count]=start+.5*(l+r)+.04;
                edges[2*count+1]=old+sign;
                ++count;
            }
            return true;
        };
        double mid=dt;
        if(slope*(u-initial)<0)
            mid=std::min(dt,tau*std::log1p((initial-u)/(tau*slope)));
        if(!piece(0,mid) || (mid<dt && !piece(mid,dt)))return false;
        F=value(dt);
        return true;
    };
    auto segment=[&](double start,double end,bool target) {
        double D=2*((target?1.:0.)-pastY-2*pastQ);
        if(ramp){
            const double dt=end-start,m=-2*(pdY+2*pdQ);
            double last=0;
            auto integrate=[&](double t){
                bool active=std::abs(D+.5*m*(last+t))>.2;
                double slope=(active?m:0)-dQ;
                bool ok=linear(start+last,t-last,(active?D:0)-Q+slope*last,slope);
                last=t;
                return ok;
            };
            if(m){
                for(double z:{m>0?-.2:.2,m>0?.2:-.2}){
                    double t=(z-D)/m;
                    if(t>0 && t<dt && !integrate(t))return false;
                }
            }
            if(!integrate(dt))return false;
            Q+=dQ*dt; Y+=dY*dt; pastQ+=pdQ*dt; pastY+=pdY*dt;
            return true;
        }
        if(std::abs(D)<=.2)D=0;
        const double U=D-Q;
        const double tail=F+(U-F)*(-std::expm1(-(end-start)/.04));
        auto relay=[](double x){return (x>.2)-(x<-.2);};
        const int a=relay(F),b=relay(tail);
        if(a!=b){
            const int sign=b>a?1:-1;
            for(int old=a; old!=b; old+=sign) {
                if(count>=capacity)return false;
                double threshold=(2*old+sign)*.2;
                edges[2*count]=start-.04*std::log1p(-(threshold-F)/(U-F))+.04;
                edges[2*count+1]=old+sign;
                ++count;
            }
        }
        F=tail;
        return true;
    };
    const double arrival=1.1+par[14]*h;
    auto filter=[&](double start,double end) {
        if(start<arrival && arrival<end)
            return segment(start,arrival,false) && segment(arrival,end,true);
        return segment(start,end,start>=arrival);
    };
    // t=0 is a period boundary. First sample of T at .50h, first rate
    // read at .80h, first updated angle read at 1.30h. Pending state y
    // holds the angle after receiving the latest rate packet.
    for(int i=0;i<102*N;++i) {
        const double a=(i+(pump?.15:0))*h,b=(i+start-.5+latency)*h,
                     c=(i+start+latency)*h,d=(i+1+(pump?.15:0))*h;
        const int slot=i%delay;
        if(!filter(a,b))return -1;
        if(pump){
            Y=y; dY=0; pastY=ty[slot]; ty[slot]=Y; pdY=0;
            if(!filter(b,b+span*h))return -1;
        }
        dY=q*slopeGain;
        const double eq=sampled?par[22+2*i]:0.;
        const double ey=sampled?par[23+2*i]:0.;
        Y=(pump?released(y,dY):y+(ramp?back:lead)*h*q)+noise(readY)+ey;
        pdY=sy[slot]; sy[slot]=dY;
        const double readY0=Y;
        pastY=py[slot]; py[slot]=Y;
        if(!filter(b+span*h,c))return -1;
        const double u=thrust((i+.5+phase)*h);
        const double dq=h*(gq*u+bq)+noise(nq)+drift(q,16);
        q+=dq;
        if(pump){
            Q=q; dQ=0; pastQ=tq[slot]; tq[slot]=Q; pdQ=0;
            if(!filter(c,c+span*h))return -1;
        }
        dQ=thrust(c+span*h)*slopeGain;
        Q=(pump?released(q,dQ):q+(ramp?back:lead)*h*dQ)+noise(readQ)+eq;
        pdQ=sq[slot]; sq[slot]=dQ;
        const double readQ0=Q;
        pastQ=pq[slot]; pq[slot]=Q;
        if(!filter(c+span*h,d))return -1;
        y+=h*(gy*(q+eq)+by+cross*dq)+noise(ny)+drift(y,19);
        if(states){
            states[4*i]=readY0;
            states[4*i+1]=readQ0;
            states[4*i+2]=dY;
            states[4*i+3]=dQ;
            if(pump){
                states[4*102*N+2*i]=ty[slot];
                states[4*102*N+2*i+1]=tq[slot];
            }
        }
        if(!std::isfinite(y) || std::abs(y)>20)return -2;
    }
    return count;
}
