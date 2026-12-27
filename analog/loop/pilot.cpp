// One fixed-step realization. Matrices and disturbances are supplied by loop.py.
// Valve switching times are fractional, including in the plant state update.
#include <cmath>
#include <algorithm>
#include <random>
#include <vector>
#ifdef _WIN32
#define API extern "C" __declspec(dllexport)
#else
#define API extern "C"
#endif

// Forward-mode derivative on the active branch. Discrete decisions use values.
struct Dual {
    double val, grad;
    Dual(double v=0, double g=0):val(v),grad(g){}
    Dual& operator+=(Dual r){ val+=r.val; grad+=r.grad; return *this; }
};
static_assert(sizeof(Dual)==2*sizeof(double));
inline Dual operator+(Dual a,Dual b){return {a.val+b.val,a.grad+b.grad};}
inline Dual operator-(Dual a,Dual b){return {a.val-b.val,a.grad-b.grad};}
inline Dual operator-(Dual a){return {-a.val,-a.grad};}
inline Dual operator*(Dual a,Dual b){return {a.val*b.val,a.val*b.grad+a.grad*b.val};}
inline Dual operator/(Dual a,Dual b){return {a.val/b.val,(a.grad-a.val/b.val*b.grad)/b.val};}
inline bool operator<(Dual a,Dual b){return a.val<b.val;}
inline bool operator>(Dual a,Dual b){return a.val>b.val;}
inline bool operator<=(Dual a,Dual b){return a.val<=b.val;}
inline bool operator>=(Dual a,Dual b){return a.val>=b.val;}
inline double value(double x){return x;}
inline double value(Dual x){return x.val;}

template<class T> static T stick(T a, T b) {
    if (a>b) std::swap(a,b);
    if (a>.2 || b<-.2) return .5*(a+b);
    if (a>=-.2 && b<=.2) return 0;
    const T p=std::max(T(0.),b-.2), n=std::max(T(0.),-a-.2);
    return (p-n)*(.2+.5*(p+n))/(b-a);
}
template<class T> static int relay(T x) {return (x>.2)-(x<-.2);}

// Pure transport comparison only. Cubic interpolation of the ideal states
// with zero prehistory and the original normalized controller.
struct History {
    double x[128]={}, w[4]={};
    int lag;
    explicit History(double d):lag(int(d)) {
        double u=d-lag;
        for(int j=0;j<4;j++) {
            w[j]=1;
            for(int k=0;k<4;k++) if(j!=k) w[j]*=(u-k)/(j-k);
        }
    }
    double sample(int i,double v){
        x[i%128]=v;
        double result=0;
        for(int j=0;j<4;j++) result+=w[j]*x[(i+128-lag-j)%128];
        return result;
    }
};

template<class T, bool delayed=false, bool per_step=false> int simulate_impl(int steps, int hz, int stride, int seed, int capacity,
                      const T* F, const T* pulse, const double* noise,
                      const T* initial, const T* force, const T* gains,
                      T* out, T* edges, double* peaks, double lagQ=0, double lagTheta=0) {
    History qhist(lagQ), thist(lagTheta);
    double pastQ=0, pastTheta=0;
    const int rp=hz/10, rv=hz/25, block=per_step ? 1 : hz/200;
    const double dt=1./hz, beta=-std::expm1(-dt/.04);
    std::vector<T> pilot(rp), valve(rv+1);
    std::mt19937_64 gen(seed);
    std::normal_distribution<double> gauss;
    T x[9]={}, f=0;
    std::copy(initial,initial+9,x);
    int count=0, previous=0;
    auto record=[&](T t,int state) {
        if (previous!=state) {
            if(count>=capacity) return false;
            edges[2*count]=t; edges[2*count+1]=state;
            ++count; previous=state;
        }
        return true;
    };
    for(int i=0;i<=steps;++i) {
        const T q=delayed?T(pastQ):(x[2]+x[3])*gains[1];
        const T theta=delayed?T(pastTheta):(x[6]+x[7])*gains[3];
        for(int k=0;k<4;++k) peaks[k]=std::max(peaks[k],std::abs(value(x[2*k]+x[2*k+1])));
        if(i%stride==0) {
            T* row=out+3*(i/stride);
            row[0]=theta; row[1]=q; row[2]=x[8];
        }
        const int pos=i%(rv+1);
        const T a=valve[pos], b=valve[(pos+1)%(rv+1)];
        // A crossing exactly at the terminal sample belongs to the next interval.
        if(i==steps) break;
        const int va=relay(a), vb=relay(b);
        if(!record(i*dt,va)) return -1;
        T y[9]; double rnd[8];
        const T* offset=force+(i/block)*9;
        if(seed) for(auto& z:rnd) z=gauss(gen);
        for(int k=0;k<9;++k) {
            T v=offset[k]+pulse[512*9+k]*va;
            for(int j=0;j<9;++j) v+=F[k*9+j]*x[j];
            if(seed && k<8) for(int j=0;j<=k;++j) v+=noise[k*8+j]*rnd[j];
            y[k]=v;
        }
        if(va!=vb) {
            const int sign=b>a?1:-1;
            for(int u=va;u!=vb;u+=sign) {
                const T level=(u+u+sign)*.2;
                const T r=std::clamp((level-a)/(b-a),T(0.),T(1.));
                if(!record((i+r)*dt,u+sign)) return -1;
                const T ix=(1-r)*512;
                const int j=std::min(511,int(value(ix)));
                const T frac=ix-j;
                for(int k=0;k<9;++k)
                    y[k]+=sign*((1-frac)*pulse[j*9+k]+frac*pulse[(j+1)*9+k]);
            }
        }
        T q2=(y[2]+y[3])*gains[1], theta2=(y[6]+y[7])*gains[3];
        if constexpr(delayed) {
            q2=pastQ=qhist.sample(i+1,q2);
            theta2=pastTheta=thist.sample(i+1,theta2);
        }
        const T demand=pilot[i%rp], target=(i>=hz)?1.:0.;
        pilot[i%rp]=stick(2*(target-theta-2*q),2*(target-theta2-2*q2));
        f+=beta*(demand-.5*(q+q2)-f);
        valve[pos]=f;
        std::copy(y,y+9,x);
    }
    return count;
}

API int simulate_loop(int steps,int hz,int stride,int seed,int capacity,
             const double* F,const double* pulse,const double* noise,const double* initial,
             const double* force,const double* gains,double* out,double* edges,double* peaks) {
    return simulate_impl(steps,hz,stride,seed,capacity,F,pulse,noise,initial,force,gains,out,edges,peaks);
}

// External noise synthesized from circuit spectra. Each increment has its own row.
API int forced_loop(int steps,int hz,int stride,int seed,int capacity,
             const double* F,const double* pulse,const double* noise,const double* initial,
             const double* force,const double* gains,double* out,double* edges,double* peaks) {
    return simulate_impl<double,false,true>(steps,hz,stride,0,capacity,F,pulse,noise,initial,
                                           force,gains,out,edges,peaks);
}

API int delayed_loop(int steps,int hz,int stride,int seed,int capacity,
             const double* F,const double* pulse,const double* noise,const double* initial,
             const double* force,const double* gains,double* out,double* edges,double* peaks) {
    if (noise[0]<0 || noise[1]<0 || noise[0]>=124 || noise[1]>=124) return -1;
    return simulate_impl<double,true>(steps,hz,stride,0,capacity,F,pulse,noise,initial,force,
                                      gains,out,edges,peaks,noise[0],noise[1]);
}

API int differentiate_loop(int steps,int hz,int stride,int seed,int capacity,
             const Dual* F,const Dual* pulse,const double* noise,const Dual* initial,
             const Dual* force,const Dual* gains,Dual* out,Dual* edges,double* peaks) {
    return simulate_impl(steps,hz,stride,seed,capacity,F,pulse,noise,initial,force,gains,out,edges,peaks);
}
