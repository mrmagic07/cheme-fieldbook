// Repeated reversals with a single persistent three-dimensional salt field.
#include "../phase4/src/tank.hpp"

struct Sink : std::streambuf {
    int_type overflow(int_type c) override { return traits_type::not_eof(c); }
};

constexpr double heat_capacity = 1.368*rho*cp;  // J/(K m)
constexpr double reference_C = 290.;
constexpr double max_boost = 3500.;             // W/m added to the taper before peak clipping

int main(int argc,char** argv) try {
    require(argc==12,"cycles prefix cycles policy plan stress wall_factor control UA ny dt seconds");
    const std::string path=argv[1],policy=argv[3];
    const int cycles=std::stoi(argv[2]),stress=std::stoi(argv[5]),control=std::stoi(argv[7]);
    const double wall=std::stod(argv[6]),ua=std::stod(argv[8]),dt=std::stod(argv[10]);
    const int ny=std::stoi(argv[9]),seconds=std::stoi(argv[11]);
    require(cycles>=1 && cycles<=100 && (policy=="guarded" || policy=="taper"),"schedule");
    require((stress==0 || stress==1) && (control==0 || control==1),"switches");
    require(wall>=0. && wall<=2. && ua>=500 && ua<=10000,"physical inputs");
    require(ny>=2 && ny<=12 && (dt==.05 || dt==.10) && seconds>=5 && seconds<=960
            && seconds%5==0 && (!control || seconds==960),"mesh or duration");
    std::ifstream input(argv[4]);
    Vec plan;
    double q;
    while (input>>q) {
        require(q>=6000. && q<=peak,"plan bounds");
        plan.push_back(q);
    }
    require(plan.size()==192 && std::abs(std::accumulate(plan.begin(),plan.end(),0.)*5-budget)<.01,
            "invalid plan");
    std::ofstream trace(path+".csv"),book(path+"_inventory.csv");
    trace.exceptions(std::ios::badbit|std::ios::failbit);
    book.exceptions(std::ios::badbit|std::ios::failbit);
    trace<<std::setprecision(15);
    book<<std::setprecision(15)
        <<"cycle,start_C,charged_C,end_C,boost_W_m,absorbed_J_m,delivered_J_m,wall_C_J_m,wall_D_J_m,"
        <<"field_rms_change_K,field_max_change_K,mean_top_C,mean_bottom_C\n";
    Sink buffer;
    std::ostream sink(&buffer);
    Tank tank(.035,ny,dt,ua,seconds,trace,sink);
    if (wall>0.) tank.enable_losses(wall);
    double previous_loss=0.,previous_gap=0.;
    for (int cycle=1;cycle<=cycles;++cycle) {
        const Vec before=tank.f.theta;
        double start=tank.mean();
        // Past-only estimate. The previous charge gap includes peak clipping.
        double deficit=(reference_C-start)*heat_capacity;
        double boost=control?std::clamp((deficit+previous_loss+previous_gap)/duration,0.,max_boost):0.;
        auto charge=tank.leg(1,"taper",plan,false,boost);
        double hot=tank.mean();
        auto discharge=tank.leg(-1,policy,plan,stress==1);
        double finish=tank.mean();
        previous_loss=charge.wall_J_m+discharge.wall_J_m;
        previous_gap=std::max(0.,budget+boost*duration-charge.energy_J_m);
        const double residual=charge.energy_J_m-discharge.energy_J_m-previous_loss-(finish-start)*heat_capacity;
        require(std::abs(residual)<.02,"cycle balance");
        double diff2=0.,mx=0.,top=0.,bottom=0.,vt=0.,vb=0.;
        const auto& f=tank.f;
        for (int p=0;p<f.n;++p) {
            double diff=f.theta[p]-before[p],vol=f.area[p]/ny;
            diff2+=diff*diff*vol;
            mx=std::max(mx,std::abs(diff));
            double z=f.z[p/f.nx%f.nz];
            if (z>1.38) { top+=vol*(base+f.theta[p]); vt+=vol; }
            if (z<.33) { bottom+=vol*(base+f.theta[p]); vb+=vol; }
        }
        book<<cycle<<','<<start<<','<<hot<<','<<finish<<','<<boost<<','<<charge.energy_J_m
            <<','<<discharge.energy_J_m<<','<<charge.wall_J_m<<','<<discharge.wall_J_m
            <<','<<std::sqrt(diff2/1.368)<<','<<mx<<','<<top/vt<<','<<bottom/vb<<'\n';
        book.flush();
    }
} catch (const std::exception& e) {
    std::cerr<<e.what()<<'\n';
    return 1;
}
