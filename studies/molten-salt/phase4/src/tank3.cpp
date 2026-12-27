// Finite-depth tank, straight channels. Report all extensive quantities per
// metre by dividing the slice integrals by the simulated 0.24 m depth.
#include "flow.hpp"
#include "../../src/control.hpp"
#include <fstream>
#include <sstream>

using namespace flow;
using namespace study;
constexpr double rho=salt_density, cp=salt_cp, depth=.24, base=295.;
const double nu_s=salt_mu*std::pow(base,-2.072)/rho;

struct Tank {
    Flow f;
    std::vector<int> zone;
    int bins,per;
    double K,bank;
    std::vector<std::pair<int,double>> walls;

    // Illustrative transfer of a cold-standby cooling rate, not a measurement
    // of this geometry. Use all six exterior faces, including the ends.
    void enable_losses() {
        constexpr double ambient=25.,reference=240.;
        constexpr double cooling=.0103*reference-1.8665;
        double surface=2*(.80+1.71)+2*1.368/depth;
        double U=(1.368*rho*cp*cooling/3600)/(surface*(reference-ambient));
        double area=0;
        for (int p=0;p<f.n;++p) {
            int i=p%f.nx,j=p/f.nx%f.nz,k=p/f.slice;
            double av=(i==0 || i+1==f.nx?1./f.h[0][p]:0.)
                     +(j==0 || j+1==f.nz?1./f.h[1][p]:0.)
                     +(k==0 || k+1==f.ny?1./f.h[2][p]:0.);
            if (av>0) walls.emplace_back(p,U*av*f.dt/(rho*cp));
            area+=av*f.area[p]/f.ny;
        }
        require(std::abs(area-surface)<1.e-8,"external area");
    }
    std::ostream& meter;
    std::ostream& snapshots;
    Tank(double spacing,int ny,double dt,double ua,int seconds,std::ostream& log,std::ostream& fields)
        : f(widths({.03,.14,.17,.27,.30,.39,.41,.52,.55,.61,.64,.77,.80},spacing),
            widths({.13,.21,.33,1.38,1.50,1.58,1.71},spacing),
            ny,depth,dt,nu_s,.519/(rho*cp),9.81*.827/rho,false),
          zone(f.n),bins(seconds/5),per(int(std::lround(5/dt))),
          K(conductance(ua)),bank(ua),meter(log),snapshots(fields) {
        for (int p=0;p<f.n;++p) {
            f.theta[p]=290.-base;
            double x=f.x[p%f.nx], z=f.z[p/f.nx%f.nz];
            for (int s:{-1,1}) {
                double t=s>0 ? z : 1.71-z;
                double r=std::abs(x-(s>0?.58:.22));
                if (t>.13 && t<.21 && r<.19) zone[p]=s;
                if (t>.21 && t<1.38 && r<(s>0?.03:.05)) zone[p]=2*s;
            }
        }
        double volume=std::accumulate(f.area.begin(),f.area.end(),0.)/f.ny;
        require(std::abs(volume-1.368)<1.e-10,"domain volume");
        meter<<"policy,leg,t_s,request_W_m,actual_W_m,oil_C,salt_in_C,salt_out_C,flow_kg_s_m,"
             <<"mean_C,min_C,max_C,limited_s,heat_MJ_m,error_J_m,peak_cfl,max_div_s_inv,"
             <<"peak_depth_m_s,depth_span_K,flow_error_kg_s_m\n";
        snapshots<<"policy,leg,t_s,x_m,z_m,y_m,zone,salt_C,u_m_s,w_m_s,v_m_s\n";
        std::cerr<<"mesh "<<f.nx<<" x "<<f.nz<<" x "<<f.ny<<"\n";
    }
    double mean() const {
        return base+std::inner_product(f.area.begin(),f.area.end(),f.theta.begin(),0.)/(1.368*f.ny);
    }
    void leg(int sign,const std::string& name,const Vec& plan,bool stress=false) {
        const bool charge=sign>0;
        const char mode=charge?'C':'D';
        const double supply=charge?320.:(stress?269.8:270.),start=mean();
        const double capacity=stress?1.03*oil_capacity:oil_capacity;
        const double conduct=stress?-capacity*std::expm1(-bank/capacity):K;
        std::vector<int> block, inlet, throat;
        Vec damping(f.n);
        std::vector<int> port(f.n);
        double volume=0,width=0;
        for (int p=0;p<f.n;++p) {
            if (zone[p]==sign) {
                damping[p]=nu_s*drag;
                block.push_back(p);
                volume+=f.area[p]/f.ny;
            }
        }
        auto open=[&](int p,int d) {
            int a=zone[p],b=zone[p+f.stride[d]];
            if (a==b) return true;
            if (d!=1) return false;
            double z=f.z[p/f.nx%f.nz]+.5*f.h[1][p];
            bool intake=(charge && a==0 && b==1 && std::abs(z-.13)<1.e-8) ||
                        (!charge && a==-1 && b==0 && std::abs(z-1.58)<1.e-8);
            bool exit=(a==1 && b==2) || (a==-2 && b==-1);
            bool mouth=(a==0 && b==-2 && std::abs(z-.33)<1.e-8) ||
                       (a==2 && b==0 && std::abs(z-1.38)<1.e-8);
            if (intake) { port[p]=1; inlet.push_back(p); }
            if (exit && (a==sign || b==sign)) {
                port[p]=2;
                throat.push_back(p);
                width+=f.h[0][p]/f.ny;
            }
            return intake || exit || mouth;
        };
        f.prepare(open,damping);
        require(std::abs(volume-.0304)<1.e-10 && !inlet.empty() && !throat.empty() &&
                std::abs(width-(charge?.06:.10))<1.e-10,"exchanger geometry");
        double delivered=0,limited=0,lift=NAN,loss=0;
        for (int bin=0;bin<bins;++bin) {
            double request_W=(name=="chosen" || name=="guarded")?plan.at(bin):request(name,5.*bin,delivered,lift,1200.);
            require(request_W>=0 && request_W<=peak,"requested power");
            double from=0,to=0,hfrom=0,hto=0,qbin=0;
            auto sample=[&](int p,double v,double temp) {
                if (!port[p]) return;
                double dm=sign*f.dt*v*f.h[0][p]*rho/f.ny;
                if (port[p]==1) { from+=dm; hfrom+=dm*temp; }
                else { to+=dm; hto+=dm*temp; }
            };
            for (int i=0;i<per;++i) {
                f.momentum();
                f.transport(sample);
                double difference=0;
                for (int p:block) difference+=f.area[p]*(supply-base-f.theta[p]);
                double avail=std::max(0.,sign*conduct*difference/(volume*f.ny));
                double power=std::min(request_W,avail);
                if (power+1.e-6<request_W) limited+=f.dt;
                double factor=avail>0 ? (power/avail)*conduct*f.dt/(volume*rho*cp):0;
                for (int p:block) f.theta[p]+=factor*(supply-base-f.theta[p]);
                for (const auto& wall:walls) {
                    int p=wall.first;
                    double cooling=wall.second*(base+f.theta[p]-25.);
                    f.theta[p]-=cooling;
                    loss+=f.area[p]*rho*cp*cooling/f.ny;
                }
                qbin+=power*f.dt;
            }
            delivered+=qbin;
            require(std::abs(to-from)<5.e-7,"cut flow");
            double tin=from>1.e-9?base+hfrom/from:NAN;
            double tout=to>1.e-9?base+hto/to:NAN;
            lift=sign*(tout-tin);
            double mean_T=mean();
            double err=(mean_T-start)*1.368*rho*cp-sign*delivered+loss;
            auto mm=std::minmax_element(f.theta.begin(),f.theta.end());
            require(std::abs(err)<.01 && base+*mm.first>125 && base+*mm.second<425,"salt inventory");
            double spread=0;
            for (int p=0;p<f.slice;++p) {
                double lo=f.theta[p],hi=lo;
                for (int j=p+f.slice;j<f.n;j+=f.slice) {
                    lo=std::min(lo,f.theta[j]); hi=std::max(hi,f.theta[j]);
                }
                spread=std::max(spread,hi-lo);
            }
            int t=(bin+1)*5;
            double oil=supply-sign*qbin/(5*capacity);
            meter<<name<<','<<mode<<','<<t<<','<<request_W<<','<<qbin/5<<','<<oil<<','
                 <<tin<<','<<tout<<','<<to/5<<','<<mean_T<<','<<base+*mm.first<<','
                 <<base+*mm.second<<','<<limited<<','<<delivered/1.e6<<','<<err<<','
                 <<f.max_cfl<<','<<f.divergence<<','<<f.max_transverse<<','<<spread<<','
                 <<std::abs(to-from)/5<<'\n';
            if (t==480 || t==960 || (t<480 && bin==bins-1)) {
                for (int p=0;p<f.n;++p) {
                    snapshots<<name<<','<<mode<<','<<t<<','<<f.x[p%f.nx]<<','
                             <<f.z[p/f.nx%f.nz]<<','<<f.dy*(p/f.slice+.5)<<','
                             <<zone[p]<<','<<base+f.theta[p];
                    for (int d=0;d<3;++d) {
                        double back=f.minus[d][p]?f.u[d][p-f.stride[d]]:0.;
                        snapshots<<','<<.5*(f.u[d][p]+back);
                    }
                    snapshots<<'\n';
                }
            }
            if (t%120==0) meter.flush();
        }
        meter.flush();
        std::cerr<<name<<" "<<mode<<" "<<delivered/1e6<<" MJ/m, peak CFL "<<f.max_cfl<<"\n";
    }
};

int main(int argc,char** argv) try {
    require(argc==12,"tank3 spacing n_depth dt UA seconds policies plan_file output_prefix guard_file stress loss");
    double spacing=std::stod(argv[1]),dt=std::stod(argv[3]),ua=std::stod(argv[4]);
    int layers=std::stoi(argv[2]),seconds=std::stoi(argv[5]);
    require(spacing>=.015 && spacing<=.06 && layers>=2 && layers<=20 &&
            dt>=.005 && dt<=.125 && std::abs(5/dt-std::round(5/dt))<1.e-8 &&
            seconds%5==0 && seconds>=5 && seconds<=960 && ua>=0 && ua<=20000,"run limits");
    Vec plan;
    double v;
    std::ifstream input(argv[7]);
    while (input>>v) plan.push_back(v);
    require(plan.size()==192 && std::abs(std::accumulate(plan.begin(),plan.end(),0.)*5-budget)<.01,
            "invalid plan file");
    Vec guarded;
    std::ifstream guardfile(argv[9]);
    while (guardfile>>v) guarded.push_back(v);
    require(guarded.size()==192 && std::abs(std::accumulate(guarded.begin(),guarded.end(),0.)*5-budget)<.01,
            "invalid guarded file");
    int stress=std::stoi(argv[10]);
    require(stress==0 || stress==1,"stress is binary");
    std::string prefix=argv[8];
    std::ofstream log(prefix+".csv"),fields(prefix+"_fields.csv");
    log.exceptions(std::ios::badbit|std::ios::failbit);
    fields.exceptions(std::ios::badbit|std::ios::failbit);
    log<<std::setprecision(13);
    fields<<std::setprecision(9);
    Tank tank(spacing,layers,dt,ua,seconds,log,fields);
    int loss=std::stoi(argv[11]);
    require(loss==0 || loss==1,"loss is binary");
    if (loss) tank.enable_losses();
    tank.leg(1,"taper",plan);
    // Restart each discharge at rest from the identical nonuniform charge field.
    Vec start=tank.f.theta;
    std::istringstream list(argv[6]);
    std::string name;
    while (std::getline(list,name,',')) {
        tank.f.theta=start;
        tank.leg(-1,name,name=="guarded"?guarded:plan,stress==1);
    }
    return 0;
} catch (const std::exception& e) {
    std::cerr<<e.what()<<'\n';
    return 1;
}
