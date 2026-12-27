// Independent 2-D Boussinesq finite-volume reconstruction. SI, temperature in deg C.
// Each cell owns its east (U) and north (V) velocity. All internal walls have zero thickness.
#include "control.hpp"
#include <iterator>
#include <vector>
#include <map>
#include <cmath>
#include <iostream>
#include <fstream>
#include <iomanip>
#include <algorithm>
#include <stdexcept>
#include <string>
using namespace std;
using Vec=vector<double>;
const double W=0.80,H=1.71;
int nx,ny;
int id(int x,int y){return x+nx*y;}
struct Link {int to; double w;};
// Symmetric factorization of -div(M grad) with a pressure gauge. Nested dissection
// limits fill. One solve per time step because reference viscosity and dt are fixed.
struct Project {
    vector<int> order,perm;
    vector<map<int,double>> A;
    vector<int> ptr;
    vector<Link> links;
    Vec dinv,b;
    void split(int x,int y,int w,int h){
        if(!w||!h)return;
        if(w*h<=16){for(int j=y;j<y+h;j++)for(int i=x;i<x+w;i++)order.push_back(id(i,j));}
        else if(w>=h){
            split(x,y,w/2,h);split(x+w/2+1,y,w-1-w/2,h);
            for(int j=y;j<y+h;j++)order.push_back(id(x+w/2,j));
        }else{
            split(x,y,w,h/2);split(x,y+h/2+1,w,h-1-h/2);
            for(int i=x;i<x+w;i++)order.push_back(id(i,y+h/2));
        }
    }
    void build(const Vec& mx,const Vec& my,const Vec& dx,const Vec& dy){
        int n=nx*ny;split(0,0,nx,ny);perm.resize(n);b.resize(n);dinv.resize(n);A.resize(n);
        for(int i=0;i<n;i++)perm[order[i]]=i;
        auto edge=[&](int k,int l,double w){int i=perm[k],j=perm[l];if(i>j)swap(i,j);A[i][i]+=w;A[j][j]+=w;A[i][j]-=w;};
        for(int i=0;i<n;i++){int x=i%nx,y=i/nx; if(mx[i])edge(i,i+1,2*mx[i]*dy[y]/(dx[x]+dx[x+1]));if(my[i])edge(i,i+nx,2*my[i]*dx[x]/(dy[y]+dy[y+1]));}
        A[n-1][n-1]+=1;
        for(int i=0;i<n;i++){
            double pivot=A[i][i];if(!(pivot>0))throw runtime_error("disconnected gauge");
            dinv[i]=1/pivot;ptr.push_back(links.size());
            for(auto it=next(A[i].begin());it!=A[i].end();++it){
                double w=it->second/pivot;links.push_back({it->first,w});
                for(auto jt=it;jt!=A[i].end();++jt)A[it->first][jt->first]-=w*jt->second;
            }
        }
        ptr.push_back(links.size()); A.clear();
    }
    void solve(Vec &rhs){
        int n=b.size();
        for(int i=0;i<n;i++)b[i]=rhs[order[i]];
        for(int i=0;i<n;i++){double t=b[i];for(int j=ptr[i];j<ptr[i+1];j++)b[links[j].to]-=links[j].w*t;}
        for(int i=n-1;i>=0;i--){
            double t=b[i]*dinv[i];for(int j=ptr[i];j<ptr[i+1];j++)t-=links[j].w*b[links[j].to];
            b[i]=t;rhs[order[i]]=t;
        }
    }
};
double mm(double a,double b){return a*b<=0?0:(a>0?min(a,b):max(a,b));}

// Grid intervals in m. All geometry endpoints are faces at every resolution.
struct Axis {
    Vec f={0},d,inv,cd;
    Axis(initializer_list<double> knots, int level){
        for(double end:knots){
            double a=f.back();
            int count=max(1,int(lround((end-a)*level/.80+1e-8)));
            for(int i=1;i<=count;i++){d.push_back((end-a)/count);inv.push_back(count/(end-a));f.push_back(a+(end-a)*i/count);}
        }
        for(size_t i=0;i<d.size();i++)cd.push_back(i+1==d.size()?inv[i]:2/(d[i]+d[i+1]));
        d.push_back(d.back());inv.push_back(inv.back());cd.push_back(inv.back());
    }
    int size(){return int(f.size())-1;}
    double center(int i){return .5*(f[i]+f[i+1]);}
};

using namespace study;
struct Tank {
    Axis X, Z;
    Vec q; // signed temperature excess over 295 °C
    vector<int> zone;
    Vec vol;
    int every;
    double dt;
    bool stepped;
    static constexpr double T0=295., rho=salt_density, cp=salt_cp;
    static constexpr double C=drag;
    const double nu=salt_mu*pow(T0,-2.072)/rho;
    const double gb=9.81*.827/rho,alpha=.519/(rho*cp);

    Tank(int level,double step, bool use_steps,double start)
        : X({.03,.14,.155,.17,.27,.285,.30,.39,.41,.52,.535,.55,.61,.625,.64,.77,.80},level),
          Z({.13,.21,.33,.375,.465,1.245,1.335,1.38,1.50,1.58,1.71},level),
          every(lround(interval/step)),dt(step),stepped(use_steps) {
        nx=X.size(); ny=Z.size();
        q.assign(nx*ny,start-T0);
        zone.resize(nx*ny); vol.resize(nx*ny);
        for(int j=0;j<ny;j++) for(int i=0;i<nx;i++) {
            int k=id(i,j);
            double x=X.center(i),z=Z.center(j);
            vol[k]=X.d[i]*Z.d[j];
            for(int sign:{-1,1}){
                double t=sign==1?z:H-z, r=abs(x-(sign==1?.58:.22)),w=sign==1?.03:.05;
                if(t>.13&&t<.21&&r<.19)zone[k]=sign;
                if(t>.21&&t<1.38&&r<w+(stepped?.015*((t>1.245)+(t>1.335)):0.))
                    zone[k]=2*sign;
            }
        }
    }
    double inventory(bool exergy, int block=0) const {
        double sum=0;
        for(size_t i=0;i<q.size();i++)
            if(!block || zone[i]==block)
                sum+=vol[i]*(exergy?thermal_exergy(q[i]+T0):q[i]);
        return rho*cp*sum;
    }
    void leg(int index,int active,const string& policy,double ua,double gain,int seconds,
             ostream& out,ostream& profile) {
        // Cap switches are idealized at rest. The full salt field persists.
        int n=nx*ny, nt=seconds*every/5;
        bool charge=active>0;
        const Vec &dx=X.d,&dz=Z.d,&rx=X.inv,&rz=Z.inv,&gx=X.cd,&gz=Z.cd;
        const double oil_in=charge?320.:270., K=conductance(ua);
        const double e_start=inventory(false),b_start=inventory(true),h_start=inventory(false,active);
        vector<int> in,throat,mouth,hex;
        Vec U(n),V(n),u(n),v(n),qn(n),pres(n),mx(n),mz(n),sx(n),sz(n),sX(n),sZ(n);
        double A=0,L=0,area=0;
        for(int k=0;k<n;k++)if(zone[k]==active){hex.push_back(k);area+=vol[k];}
        // Closed exterior, impermeable baffles, inactive intake capped.
        // The sparse projection matrix is fixed within each leg.
        for(int j=0;j<ny;j++) for(int i=0;i<nx;i++) {
            int k=id(i,j),a=zone[k];A+=vol[k];
            auto face_drag=[&](int l,double da,double db){return nu*C*(da*(a==active)+db*(zone[l]==active))/(da+db);};
            if(i<nx-1&&zone[k+1]==a){sX[k]=face_drag(k+1,dx[i],dx[i+1]);mx[k]=1/(1+dt*sX[k]);}
            if(j==ny-1)continue;
            int b=zone[k+nx];double z=Z.f[j+1];
            bool enter=(charge&&a==0&&b==1&&abs(z-.13)<1e-8)||(!charge&&a==-1&&b==0&&abs(z-1.58)<1e-8);
            bool exit=(a==1&&b==2)||(a==-2&&b==-1);
            bool end=(a==0&&b==-2&&abs(z-.33)<1e-8)||(a==2&&b==0&&abs(z-1.38)<1e-8);
            if(a==b||enter||exit||end){sZ[k]=face_drag(k+nx,dz[j],dz[j+1]);mz[k]=1/(1+dt*sZ[k]);}
            if(enter)in.push_back(k);
            if(exit&&(a==active||b==active)){throat.push_back(k);L+=dx[i];}
            if(end&&(a==active*2||b==active*2))mouth.push_back(k);
        }
        if(abs(A-W*H)>1e-11||abs(area-.0304)>1e-10||abs(L-(charge?.06:.10))>1e-10||in.empty()||mouth.empty())throw runtime_error("geometry");
        Project pr;pr.build(mx,mz,dx,dz);

        double delivered=0.,oil_ex=0.,oil_energy=0.,advective=0.,conductive=0.;
        double div=0.,cfl=0.,request_W=0.,feedback=NAN;
        double mass=0.,inmass=0.,Hin=0.,Hout=0.,reverse=0.,cut=0.;
        double bin_heat=0.,capacity_limit_s=0.,gate_integral=0.,drag_work=0.;
        for(int step=1;step<=nt;step++){
            if((step-1)%every==0){
                double clock=((step-1)/every)*interval;
                request_W=request(policy,clock,delivered,feedback,gain);
            }
            // Upwind momentum, centered diffusion and implicit block drag.
            for(int j=0;j<ny;j++) for(int i=0;i<nx;i++) {
                int k=id(i,j);double Wb=i?U[k-1]:0,Sb=j?V[k-nx]:0;
                if(mx[k]){
                    double a=U[k],L=Wb,R=U[k+1];
                    bool top=mz[k]&&mz[k+1],bot=j&&mz[k-nx]&&mz[k+1-nx];
                    double B=bot?U[k-nx]:-a,T=top?U[k+nx]:-a;
                    double dB=bot?gz[j-1]:rz[j],dT=top?gz[j]:rz[j];
                    double vz=.25*((V[k]+Sb)*dx[i+1]+(V[k+1]+(j?V[k+1-nx]:0))*dx[i])*gx[i];
                    double adv=a*(a>0?(a-L)*rx[i]:(R-a)*rx[i+1])+vz*(vz>0?(a-B)*dB:(T-a)*dT);
                    double dif=nu*(((R-a)*rx[i+1]-(a-L)*rx[i])*gx[i]+((T-a)*dT-(a-B)*dB)*rz[j]);
                    u[k]=mx[k]*(a+dt*(dif-adv));
                }
                if(mz[k]){
                    double a=V[k],B=Sb,T=V[k+nx];
                    bool right=mx[k]&&mx[k+nx],left=i&&mx[k-1]&&mx[k+nx-1];
                    double Lf=left?V[k-1]:-a,R=right?V[k+1]:-a;
                    double dL=left?gx[i-1]:rx[i],dR=right?gx[i]:rx[i];
                    double ux=.25*((U[k]+Wb)*dz[j+1]+(U[k+nx]+(i?U[k+nx-1]:0))*dz[j])*gz[j];
                    double adv=ux*(ux>0?(a-Lf)*dL:(R-a)*dR)+a*(a>0?(a-B)*rz[j]:(T-a)*rz[j+1]);
                    double dif=nu*(((T-a)*rz[j+1]-(a-B)*rz[j])*gz[j]+((R-a)*dR-(a-Lf)*dL)*rx[i]);
                    v[k]=mz[k]*(a+dt*(dif-adv+gb*(q[k]*dz[j+1]+q[k+nx]*dz[j])*.5*gz[j]));
                }
                pres[k]=((i?u[k-1]:0)-u[k])*dz[j]+((j?v[k-nx]:0)-v[k])*dx[i];
            }
            // Correct the face velocities and limit the enthalpy reconstruction.
            pr.solve(pres);
            for(int j=0;j<ny;j++) for(int i=0;i<nx;i++) {
                int k=id(i,j);
                if(mx[k])U[k]=u[k]-mx[k]*(pres[k+1]-pres[k])*gx[i];
                if(mz[k])V[k]=v[k]-mz[k]*(pres[k+nx]-pres[k])*gz[j];
                sx[k]=(i&&mx[k-1]&&mx[k])?mm((q[k]-q[k-1])*gx[i-1],(q[k+1]-q[k])*gx[i]):0;
                sz[k]=(j&&mz[k-nx]&&mz[k])?mm((q[k]-q[k-nx])*gz[j-1],(q[k+nx]-q[k])*gz[j]):0;
            }
            // Use the same shared-face enthalpy transfer in both cells and in the meters.
            qn=q;
            for(int j=0;j<ny;j++) for(int i=0;i<nx;i++) {
                int k=id(i,j); double left=i?U[k-1]:0,bottom=j?V[k-nx]:0;
                div=max(div,abs((U[k]-left)*rx[i]+(V[k]-bottom)*rz[j]));
                cfl=max(cfl,dt*((max(0.,U[k])+max(0.,-left))*rx[i]+(max(0.,V[k])+max(0.,-bottom))*rz[j]));
                if(mx[k]){
                    double f=U[k],h=f>0?q[k]+.5*(dx[i]-f*dt)*sx[k]:q[k+1]-.5*(dx[i+1]+f*dt)*sx[k+1];
                    double F=dt*(f*h-alpha*(q[k+1]-q[k])*gx[i]);qn[k]-=F*rx[i];qn[k+1]+=F*rx[i+1];
                }
                if(mz[k]){
                    double f=V[k],h=f>0?q[k]+.5*(dz[j]-f*dt)*sz[k]:q[k+nx]-.5*(dz[j+1]+f*dt)*sz[k+nx];
                    double cond=-alpha*(q[k+nx]-q[k])*gz[j],F=dt*(f*h+cond);
                    qn[k]-=F*rz[j];qn[k+nx]+=F*rz[j+1];
                    if(zone[k]!=zone[k+nx]){
                        double fac=((zone[k+nx]==active)-(zone[k]==active))*dt*dx[i]*rho*cp;
                        advective+=fac*f*h;conductive+=fac*cond;

                        if(fac!=0){
                            double dm=active*dt*dx[i]*rho*f;
                            if(abs(Z.f[j+1]-(charge?.13:1.58))<1e-9){
                                inmass+=dm; Hin+=dm*cp*h;
                            }else{
                                mass+=dm; Hout+=dm*cp*h;
                            }
                            if(dm<0)reverse-=dm;
                        }
                    }
                }
            }
            if(cfl>.55 || div>1.e-7)throw runtime_error("flow guard, reduce dt");
            double potential=0.;
            for(int k:hex){
                potential+=vol[k]*(oil_in-T0-qn[k]);
                int i=k%nx, j=k/nx;
                double uc=.5*(U[k]+(i?U[k-1]:0)),vc=.5*(V[k]+(j?V[k-nx]:0));
                drag_work+=dt*vol[k]*C*nu*rho*(uc*uc+vc*vc);
            }
            // Every engaged oil stream sees its local salt cell. Mixed outlet
            // includes the unused fraction at supply temperature.
            double available=max(0.,active*K*potential/area);
            double gate=available>0?min(1.,request_W/available):0.;
            if(available+1.e-6<request_W)capacity_limit_s+=dt;
            double oil_out=oil_in;
            for(int k:hex){
                double power=gate*K*vol[k]/area*(oil_in-T0-qn[k]);
                qn[k]+=dt*power/(vol[k]*rho*cp);
                oil_out-=power/oil_capacity;
            }
            const double actual=gate*available;
            bin_heat+=dt*actual;
            delivered+=dt*actual;
            oil_energy+=dt*oil_capacity*(oil_in-oil_out);
            oil_ex+=dt*oil_capacity*(thermal_exergy(oil_out)-thermal_exergy(oil_in));
            gate_integral+=dt*gate;
            q.swap(qn);

            if(step%every==0){
                int t=(step/every)*5;
                double tin=inmass>1.e-10?T0+Hin/(cp*inmass):NAN;
                double tout=mass>1.e-10?T0+Hout/(cp*mass):NAN;
                feedback=active*(tout-tin);
                double head=mass>1.e-10?drag_work*rho/mass:NAN;
                double heat=active*delivered;
                double energy=inventory(false), bx=inventory(true);
                double hxerr=inventory(false,active)-h_start-heat-advective-conductive;
                double f=0.,fm=0.,fin=0.;
                for(int k:throat)f+=V[k]*dx[k%nx]*rho;
                for(int k:mouth)fm+=V[k]*dx[k%nx]*rho;
                for(int k:in)fin+=V[k]*dx[k%nx]*rho;
                cut=max({cut,abs(f-fm),abs(f-fin)});
                auto [lo,hi]=minmax_element(q.begin(),q.end());
                if(!isfinite(energy)||!isfinite(bx)||abs(hxerr)>.01||abs(energy-e_start-heat)>.01||
                   abs(oil_energy-heat)>.01||cut>1e-7||T0+*lo<125||T0+*hi>425)
                    throw runtime_error("energy, temperature or mass check failed");
                out<<index<<','<<(charge?"C":"D")<<','<<t<<','<<request_W<<','<<bin_heat/interval
                   <<','<<gate_integral/interval<<','<<capacity_limit_s<<','<<oil_in
                   <<','<<oil_in-active*bin_heat/(interval*oil_capacity)<<','<<mass/interval
                   <<','<<tin<<','<<tout<<','<<feedback<<','<<reverse<<','<<head
                   <<','<<delivered<<','<<T0+energy/(W*H*rho*cp)<<','<<T0+*lo<<','<<T0+*hi
                   <<','<<bx-b_start<<','<<oil_ex<<','<<energy-e_start-heat<<','<<oil_energy-heat
                   <<','<<hxerr<<','<<cut<<','<<div<<','<<cfl<<','<<pressure_drop_pa()<<'\n';
                if(t%240==0||step==nt){
                    for(int j=0;j<ny;j++){
                        double sum=0.,width=0.;
                        for(int i=0;i<nx;i++)if(!zone[id(i,j)]){
                            width+=dx[i];sum+=dx[i]*q[id(i,j)];
                        }
                        profile<<index<<','<<t<<','<<Z.center(j)<<','<<T0+sum/width<<'\n';
                    }
                }
                mass=inmass=Hin=Hout=reverse=bin_heat=gate_integral=drag_work=0.;
            }
        }
        out.flush();profile.flush();
        cerr<<"leg "<<index<<": "<<nx<<"x"<<ny<<" "<<delivered/1.e6<<" MJ/m, limited "
            <<capacity_limit_s<<" s, CFL "<<cfl<<endl;
    }
};

int main(int argc,char** argv) try {
    if(argc!=10)throw invalid_argument("tank mode_sequence policy grid step seconds UA gain stepped output_prefix");
    string modes=argv[1],policy=argv[2],prefix=argv[9];
    int level=stoi(argv[3]), seconds=stoi(argv[5]),stairs=stoi(argv[8]);
    double dt=stod(argv[4]),ua=stod(argv[6]),gain=stod(argv[7]);
    if(modes.empty()||modes.size()>20||modes.find_first_not_of("CD")!=string::npos||
       level<35||level>160||!(dt>=.001&&dt<=.1)||abs(round(5/dt)*dt-5)>1.e-9||
       seconds<5||seconds>960||seconds%5||!(ua>=0&&ua<=20000)||!(gain>=0&&gain<=10000)||
       (stairs!=0&&stairs!=1))throw invalid_argument("invalid study inputs");
    Tank tank(level,dt,stairs,modes.front()=='C'?290.:300.);
    ofstream out(prefix+".csv"),prof(prefix+"_profiles.csv");
    out.exceptions(ios::badbit|ios::failbit);
    prof.exceptions(ios::badbit|ios::failbit);
    out<<setprecision(13)<<"leg,mode,t_s,requested_W_m,actual_W_m,gate,limited_s,oil_in_C,oil_out_C,"
          "flow_kg_s_m,salt_in_C,salt_out_C,lift_K,backflow_kg_m,drag_Pa,energy_J_m,mean_C,Tmin_C,Tmax_C,"
          "salt_B_change_J_m,oil_B_change_J_m,energy_error_J_m,oil_error_J_m,hx_error_J_m,"
          "flow_error_kg_s_m,div_s_inv,CFL,oil_drop_Pa\n";
    prof<<setprecision(10)<<"leg,t_s,z_m,Tbulk_C\n";
    int leg=0;
    for(char mode:modes)tank.leg(++leg,mode=='C'?1:-1,policy,ua,gain,seconds,out,prof);
    return 0;
} catch(const exception& e){
    cerr<<e.what()<<endl;
    return 1;
}
