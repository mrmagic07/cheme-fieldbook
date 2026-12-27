// Dimensionless side-heated air cube. Scale time by L^2/alpha.
#include "flow.hpp"
using namespace flow;
int main(int argc,char** argv) try {
    require(argc==5,"cube N Ra diffusion_step final_time");
    int m=std::stoi(argv[1]);
    double ra=std::stod(argv[2]),step=std::stod(argv[3]),end=std::stod(argv[4]);
    require(m>=4 && m<=64 && ra>=0 && ra<=1.e5 && step>=.01 && step<=.10 &&
            end>0 && end<=2,"unsafe numerical inputs");
    const double pr=.71,dt=step/(m*m);
    Flow f(Vec(m,1./m),Vec(m,1./m),m,1.,dt,pr,1.,pr*ra,true);
    f.prepare([](int,int){return true;},Vec(f.n));
    for (int p=0;p<f.n;++p) f.theta[p]=.5-f.x[p%m];
    int total=int(std::ceil(end/dt));
    double last=1,nu=1,hot=1,change=0;
    for (int i=1;i<=total;++i) {
        f.momentum();
        f.transport([](int,double,double){});
        if (i==total || i%std::max(1,int(std::round(.02/dt)))==0) {
            hot=nu=0;
            for (int p=0;p<f.n;p+=m) {
                nu+=2*(f.theta[p+m-1]+.5)/m;
                hot+=2*(.5-f.theta[p])/m;
            }
            if (i==total) change=std::abs(nu-last);
            if ((total-i)*dt>=.0199) last=nu;
        }
    }
    // Temperatures approach a steady state. Check symmetry independently.
    require(std::isfinite(nu) && std::abs(nu-hot)<1.e-6,"cube face imbalance");
    std::cout<<std::setprecision(12)<<m<<','<<ra<<','<<step<<','<<total*dt<<','
             <<nu<<','<<hot<<','<<change<<','<<f.max_transverse<<','
             <<f.max_cfl<<','<<f.divergence<<'\n';
    return 0;
} catch (const std::exception& e) {
    std::cerr<<e.what()<<'\n';
    return 1;
}
