#include "tank.hpp"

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
