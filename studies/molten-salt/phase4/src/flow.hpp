#pragma once
#include "projection.hpp"
#include <memory>

namespace flow {
// Components are ordered x (width), z (up), y (depth). Each unknown velocity
// lives on the positive face of its cell. The depth spacing is uniform.
inline Vec widths(std::initializer_list<double> knots,double step) {
    Vec d;
    double start=0;
    for (double end:knots) {
        int n=std::max(1,int(std::lround((end-start)/step)));
        d.insert(d.end(),n,(end-start)/n);
        start=end;
    }
    return d;
}
inline Vec centers(const Vec& d) {
    Vec r;
    double x=0;
    for (double w:d) { r.push_back(x+w*.5); x+=w; }
    return r;
}
inline double minmod(double l,double r) {
    return l*r<=0 ? 0 : std::copysign(std::min(std::abs(l),std::abs(r)),l);
}

struct Flow {
    int nx,nz,ny,slice,n;
    std::array<int,3> stride;
    double dt,nu,alpha,buoy,dy;
    bool cube;
    Vec x,z,theta,next,area,correction,pressure;
    Field h,inv,grad,mob,u,pred,slope;
    std::array<std::vector<unsigned char>,3> minus;
    std::unique_ptr<Modes> projection;
    double divergence=0,max_cfl=0,max_transverse=0;
    Flow(Vec dx,Vec dz,int depth_cells,double depth,double dt_,double viscosity,
         double thermal,double gb,bool is_cube)
        : nx(int(dx.size())),nz(int(dz.size())),ny(depth_cells),slice(nx*nz),n(slice*ny),
          stride{1,nx,slice},dt(dt_),nu(viscosity),alpha(thermal),buoy(gb),dy(depth/ny),
          cube(is_cube),x(centers(dx)),z(centers(dz)),theta(n),next(n),area(n),
          correction(n),pressure(n) {
        for (int d=0;d<3;++d) {
            for (Field* f:{&h,&inv,&grad,&mob,&u,&pred,&slope}) (*f)[d].resize(n);
            minus[d].resize(n);
        }
        for (int p=0;p<n;++p) {
            h[0][p]=dx[p%nx]; h[1][p]=dz[(p/nx)%nz]; h[2][p]=dy;
            area[p]=h[0][p]*h[1][p];
        }
    }

    // open(p,d) is queried only on internal faces. Damping has units of 1/s.
    template<class Open>
    void prepare(Open open,const Vec& damping) {
        Vec wx(slice),wz(slice),depth(slice);
        std::fill(pressure.begin(),pressure.end(),0.);
        for (int d=0;d<3;++d) {
            std::fill(u[d].begin(),u[d].end(),0.);
            std::fill(pred[d].begin(),pred[d].end(),0.);
            int s=stride[d];
            int count=d==0?nx:(d==1?nz:ny);
            for (int p=0;p<n;++p) {
                int coord=(p/s)%count;
                minus[d][p]=(coord>0 && mob[d][p-s]>0);
                inv[d][p]=1./h[d][p];
                grad[d][p]=mob[d][p]=0;
                if (coord+1>=count || !open(p,d)) continue;
                int q=p+s;
                double w=h[d][p]+h[d][q];
                grad[d][p]=2./w;
                double rate=(h[d][p]*damping[p]+h[d][q]*damping[q])/w;
                mob[d][p]=1./(1.+dt*rate);
            }
        }
        for (int p=0;p<slice;++p) {
            wx[p]=h[1][p]*grad[0][p]*mob[0][p];
            wz[p]=h[0][p]*grad[1][p]*mob[1][p];
            depth[p]=area[p]/(1.+dt*damping[p]);
        }
        projection=std::make_unique<Modes>(nx,nz,ny,dy,wx,wz,depth);
        max_cfl=divergence=max_transverse=0;
    }

    // Use centered advection in the low-Re cube and donor-cell advection in
    // the salt. Missing tangential neighbors use odd reflection (no slip).
    void momentum() {
        for (int d=0;d<3;++d) {
            int s=stride[d];
            for (int p=0;p<n;++p) {
                if (!mob[d][p]) continue;
                int q=p+s;
                double a=u[d][p], adv=0,diff=0;
                for (int e=0;e<3;++e) {
                    int t=stride[e];
                    double v,dl,dr,scale;
                    if (e==d) {
                        v=a;
                        dl=(a-(minus[d][p]?u[d][p-s]:0.))*inv[d][p];
                        dr=(u[d][q]-a)*inv[d][q];
                        scale=grad[d][p];
                    } else {
                        bool l=minus[e][p]&&minus[e][q]&&mob[d][p-t];
                        bool r=mob[e][p]&&mob[e][q]&&mob[d][p+t];
                        dl=l?(a-u[d][p-t])*grad[e][p-t]:2*a*inv[e][p];
                        dr=r?(u[d][p+t]-a)*grad[e][p]:-2*a*inv[e][p];
                        scale=inv[e][p];
                        double v0=u[e][p]+(minus[e][p]?u[e][p-t]:0.);
                        double v1=u[e][q]+(minus[e][q]?u[e][q-t]:0.);
                        v=.25*grad[d][p]*(h[d][q]*v0+h[d][p]*v1);
                    }
                    adv+=v*(cube?.5*(dl+dr):(v>=0?dl:dr));
                    diff+=(dr-dl)*scale;
                }
                double source=d==1 ? .5*buoy*grad[d][p]*(theta[p]*h[d][q]+theta[q]*h[d][p]):0;
                double dp=(pressure[q]-pressure[p])*grad[d][p];
                pred[d][p]=mob[d][p]*(a+dt*(nu*diff-adv+source)-dp);
            }
        }
        for (int p=0;p<n;++p) {
            double div=0;
            for (int d=0;d<3;++d)
                div+=(pred[d][p]-(minus[d][p]?pred[d][p-stride[d]]:0.))*inv[d][p];
            correction[p]=-div*area[p];
        }
        projection->solve(correction);
        for (int p=0;p<n;++p) {
            pressure[p]+=correction[p];
            double div=0,cfl=0;
            for (int d=0;d<3;++d) {
                int t=stride[d];
                if (mob[d][p]) u[d][p]=pred[d][p]-
                    mob[d][p]*grad[d][p]*(correction[p+t]-correction[p]);
                double back=minus[d][p]?u[d][p-t]:0.;
                div+=(u[d][p]-back)*inv[d][p];
                cfl+=(std::max(0.,u[d][p])+std::max(0.,-back))*inv[d][p];
            }
            require(std::isfinite(div),"velocity diverged");
            divergence=std::max(divergence,std::abs(div));
            max_cfl=std::max(max_cfl,dt*cfl);
            max_transverse=std::max(max_transverse,std::abs(u[2][p]));
        }
        require(max_cfl<.85 && divergence<1.e-7,"CFL or continuity guard");
    }

    // The callback meters the same signed advective flux used for transport.
    template<class Meter>
    void transport(Meter meter) {
        next=theta;
        for (int d=0;d<3;++d) {
            int t=stride[d];
            if (!cube) for (int p=0;p<n;++p) {
                slope[d][p]=minus[d][p]&&mob[d][p] ?
                    minmod((theta[p]-theta[p-t])*grad[d][p-t],
                           (theta[p+t]-theta[p])*grad[d][p]):0.;
            }
            for (int p=0;p<n;++p) {
                if (mob[d][p]) {
                    int q=p+t;
                    double v=u[d][p];
                    double face=.5*(theta[p]+theta[q]);
                    if (!cube) face=v>0 ? theta[p]+.5*(h[d][p]-dt*v)*slope[d][p]
                                          :theta[q]-.5*(h[d][q]+dt*v)*slope[d][q];
                    double f=dt*(v*face-alpha*(theta[q]-theta[p])*grad[d][p]);
                    next[p]-=f*inv[d][p];
                    next[q]+=f*inv[d][q];
                    if (d==1) meter(p,v,face);
                }
                if (cube) {
                    int i=p%nx;
                    if (!minus[d][p])
                        next[p]+=2*dt*alpha*((d==0?.5:.5-x[i])-theta[p])*inv[d][p]*inv[d][p];
                    if (!mob[d][p])
                        next[p]+=2*dt*alpha*((d==0?-.5:.5-x[i])-theta[p])*inv[d][p]*inv[d][p];
                }
            }
        }
        theta.swap(next);
    }
};
}
