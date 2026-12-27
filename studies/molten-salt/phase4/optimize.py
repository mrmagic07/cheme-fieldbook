"""Enumerate discrete high/ramp/low requests against heat delivery and oil span."""
from dataclasses import dataclass
from pathlib import Path
import csv

ROOT = Path(__file__).resolve().parent
BINS, SEC, C = 192, 5, 2640.
TARGET = 17977344.
MEAN = TARGET/(BINS*SEC)
RETURN = 270.
QUALIFY = 278.25
STRESS_POWER = (QUALIFY - 269.8)*C*1.03
HIGH = (8.30,8.50,8.75,9.,9.5,10.,10.5,11.)


@dataclass(frozen=True)
class Plan:
    high: float
    hold: int
    ramp: int

    @property
    def low(self):
        fraction = (self.hold + .5*self.ramp)/BINS
        return (MEAN-self.high*fraction)/(1.-fraction)

    def powers(self):
        delta = (self.high-self.low)/(self.ramp+1)
        return ([self.high]*self.hold +
                [self.high-j*delta for j in range(1,self.ramp+1)] +
                [self.low]*(BINS-self.hold-self.ramp))

    def score(self,threshold=C*(QUALIFY-RETURN)):
        # Arithmetic progression. Only the initial part of the ramp may qualify.
        drop = self.high-self.low
        step = drop/(self.ramp+1)
        r = max(0,min(self.ramp,int((self.high-threshold+1e-7)/step))) if step else 0
        count = (self.hold+r) if self.high>=threshold else 0
        energy = SEC*(count*self.high - step*r*(r+1)/2.)
        return dict(high_W_m=self.high, hold_bins=self.hold, ramp_bins=self.ramp,
                    low_W_m=self.low, span_K=drop/C, max_change_W_m=step,
                    service_s=count*SEC, service_MJ_m=energy/1e6)


def search(threshold=C*(QUALIFY-RETURN)):
    # One constant plan plus 8 high levels. A positive low dwell is required.
    valid = [Plan(MEAN,1,0).score(threshold)]
    for rise in HIGH:
        for hold in range(1,BINS):
            for ramp in range(0,BINS-hold):
                p = Plan(C*rise,hold,ramp)
                if p.low<6000-1e-6:
                    break
                if (p.high-p.low)/(ramp+1)<=500+1e-6:
                    valid.append(p.score(threshold))
    return valid


def frontier(rows):
    # Two objectives, maximum credited heat and minimum full-leg oil range.
    # Break equal outcomes by the smaller largest single-bin duty change.
    best = -1
    for row in sorted(rows,key=lambda r:(round(r['span_K'],9),-round(r['service_MJ_m'],9),
                                         r['max_change_W_m'])):
        if row['service_MJ_m']>best+1e-9:
            yield row
            best = row['service_MJ_m']


def choose(front, cap=4.):
    r = max((r for r in front if r['span_K']<=cap+1e-10),key=lambda r:r['service_MJ_m'])
    return Plan(r['high_W_m'],r['hold_bins'],r['ramp_bins'])


def write_csv(file,rows):
    with file.open('w',newline='') as f:
        w = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        for row in rows:
            w.writerow({k:format(v,'.11g') if isinstance(v,float) else v for k,v in row.items()})


if __name__=='__main__':
    rows = search()
    front = list(frontier(rows))
    write_csv(ROOT/'results/frontier.csv',front)
    guarded = list(frontier(search(STRESS_POWER)))
    write_csv(ROOT/'results/guarded_frontier.csv',guarded)
    print('Guarded',len(guarded),choose(guarded).score(STRESS_POWER))
    print(len(rows),'feasible,',len(front),'nondominated')
    for cap in (2,3,4,5,6,9):
        print(cap,choose(front,cap).score())
