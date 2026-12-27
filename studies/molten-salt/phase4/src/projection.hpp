// Pressure projection for a tank with an extruded cross section.
// Divide the integrated balance by the uniform slice depth. A cosine transform
// across the depth leaves independent 2-D sparse Helmholtz systems.
#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <iostream>
#include <iomanip>
#include <limits>
#include <map>
#include <numeric>
#include <stdexcept>
#include <string>
#include <vector>

namespace flow {
using Vec = std::vector<double>;
using Field = std::array<Vec,3>;
constexpr double pi = 3.141592653589793;
inline void require(bool test, const std::string& why) {
    if (!test) throw std::runtime_error(why);
}

// Symmetric sparse LDL^T elimination. Separate the longest dimension last.
struct Factor {
    struct Entry { int col; double scale; };
    std::vector<int> order, begin;
    Vec inverse, tmp;
    std::vector<Entry> entries;

    void visit(int nx, int origin, int w, int h) {
        if (!w || !h) return;
        if (w*h<=16) {
            for (int y=0;y<h;++y) for (int x=0;x<w;++x)
                order.push_back(origin+y*nx+x);
        } else if (w>=h) {
            visit(nx,origin,w/2,h);
            visit(nx,origin+w/2+1,w-1-w/2,h);
            for (int y=0;y<h;++y) order.push_back(origin+y*nx+w/2);
        } else {
            visit(nx,origin,w,h/2);
            visit(nx,origin+(h/2+1)*nx,w,h-1-h/2);
            for (int x=0;x<w;++x) order.push_back(origin+h/2*nx+x);
        }
    }

    Factor(int nx,int nz,const Vec& x,const Vec& z,const Vec& diag,bool gauge) {
        const int n=nx*nz;
        visit(nx,0,nx,nz);
        tmp.resize(n);
        std::vector<int> perm(n);
        for (int i=0;i<n;++i) perm[order[i]]=i;
        std::vector<std::map<int,double>> a(n);
        auto edge=[&](int p,int q,double weight) {
            if (!weight) return;
            int i=perm[p], j=perm[q];
            if (i>j) std::swap(i,j);
            a[i][i]+=weight;
            a[j][j]+=weight;
            a[i][j]-=weight;
        };
        for (int p=0;p<n;++p) {
            a[perm[p]][perm[p]]+=diag[p];
            edge(p,p+1,x[p]);
            edge(p,p+nx,z[p]);
        }
        if (gauge) a[n-1][n-1]+=1.;
        for (int i=0;i<n;++i) {
            const double pivot=a[i][i];
            require(pivot>0,"singular projection");
            inverse.push_back(1./pivot);
            begin.push_back(int(entries.size()));
            for (auto u=std::next(a[i].begin());u!=a[i].end();++u) {
                double b=u->second/pivot;
                entries.push_back({u->first,b});
                for (auto v=u;v!=a[i].end();++v) a[u->first][v->first]-=b*v->second;
            }
        }
        begin.push_back(int(entries.size()));
    }
    void solve(double* rhs) {
        const int n=int(order.size());
        for (int i=0;i<n;++i) tmp[i]=rhs[order[i]];
        for (int i=0;i<n;++i) {
            const double b=tmp[i];
            for (int e=begin[i];e<begin[i+1];++e)
                tmp[entries[e].col]-=b*entries[e].scale;
        }
        for (int i=n-1;i>=0;--i) {
            double b=tmp[i]*inverse[i];
            for (int e=begin[i];e<begin[i+1];++e)
                b-=entries[e].scale*tmp[entries[e].col];
            rhs[order[i]]=tmp[i]=b;
        }
    }
};

struct Modes {
    int n, layers;
    Vec basis, work;
    std::vector<Factor> systems;
    Modes(int nx,int nz,int ny,double dy,const Vec& x,const Vec& z,const Vec& depth)
        :n(nx*nz),layers(ny),basis(ny*ny),work(n*ny) {
        for (int m=0;m<ny;++m) {
            for (int k=0;k<ny;++k)
                basis[m*ny+k]=std::sqrt((m?2.:1.)/ny)*std::cos(pi*m*(k+.5)/ny);
            Vec diag(depth);
            for (auto &v:diag) v*=2*(1-std::cos(pi*m/ny))/(dy*dy);
            systems.emplace_back(nx,nz,x,z,diag,m==0);
        }
    }
    void solve(Vec& rhs) {
        std::fill(work.begin(),work.end(),0.);
        for (int m=0;m<layers;++m) {
            double* b=work.data()+m*n;
            for (int k=0;k<layers;++k) {
                const double a=basis[m*layers+k];
                const double* v=rhs.data()+k*n;
                for (int i=0;i<n;++i) b[i]+=a*v[i];
            }
            systems[m].solve(b);
        }
        std::fill(rhs.begin(),rhs.end(),0.);
        for (int k=0;k<layers;++k) {
            double* v=rhs.data()+k*n;
            for (int m=0;m<layers;++m) {
                const double a=basis[m*layers+k];
                const double* b=work.data()+m*n;
                for (int i=0;i<n;++i) v[i]+=a*b[i];
            }
        }
    }
};
}
