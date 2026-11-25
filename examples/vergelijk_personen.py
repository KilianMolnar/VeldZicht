"""Gepaarde statische en dynamische SAR-missies. Start vanuit de projectmap."""
import argparse
import json
from pathlib import Path
import sys
from statistics import mean, median, stdev
from time import perf_counter

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from sim.mission import Simulation


def summary(values):
    values=sorted(values)
    def percentile(p):
        position=p*(len(values)-1)
        lo=int(position)
        return values[lo]+(position-lo)*(values[min(lo+1,len(values)-1)]-values[lo])
    return {k:round(v,3) for k,v in dict(mean=mean(values),median=median(values),
            sd=stdev(values),p10=percentile(.1),p90=percentile(.9)).items()}


def experiment(seeds,settings):
    rows=[]
    statistics={}
    for strategy in ('baseline','cooperative'):
        start=len(rows)
        for seed in seeds:
            metrics={}
            initial=None
            for mode in ('static','dynamic'):
                sim=Simulation(dict(settings,seed=seed,strategy=strategy,person_dynamics=mode))
                truth=sim.truth()
                if initial is not None and truth!=initial:raise RuntimeError('Beginverdeling verschilt.')
                initial=truth
                while sim.status!='finished':sim.step()
                metrics[mode]=sim.metrics()
            rows.append(dict(seed=seed,strategy=strategy,**metrics))
        statistics[strategy]={}
        for field in ('found','first_contacts','redetections','lost_contacts','visible_person_time_pct'):
            paired=rows[start:]
            statistics[strategy][field]={mode:summary([r[mode][field] for r in paired]) for mode in ('static','dynamic')}
            statistics[strategy][field]['dynamic_minus_static']=summary([r['dynamic'][field]-r['static'][field] for r in paired])
    return dict(model_version=sim.model_version,settings=sim.initial_config,seeds=seeds,runs=rows,statistics=statistics)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seeds',nargs='+',type=int,default=[41,42,43,44,45])
    parser.add_argument('--seconds',type=int,default=30)
    parser.add_argument('--config',type=Path)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if len(set(args.seeds))!=len(args.seeds) or len(args.seeds)<2:parser.error('Kies minstens twee verschillende seeds.')
    settings=json.loads(args.config.read_text(encoding='utf-8-sig')) if args.config else {}
    settings=settings.get('initial_config',settings)
    start=perf_counter()
    data=experiment(args.seeds,dict(settings,time_limit=args.seconds))
    args.output.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'{len(data["runs"])*2} missies afgerond in {perf_counter()-start:.1f} s.')
