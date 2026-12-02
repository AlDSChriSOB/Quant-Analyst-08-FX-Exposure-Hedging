"""EUR corporate FX exposure and reference-rate offset sensitivity; no trade values."""
import argparse,math,statistics
from datetime import date
from pathlib import Path
from common import market,rows,write,dump,provenance,number,chart,dashboard,evidence_table
HERE=Path(__file__).resolve().parent
ECB='https://data-api.ecb.europa.eu/service/data/EXR/D.USD+GBP+JPY.EUR.SP00.A?startPeriod=2023-01-01&endPeriod=2024-12-31&format=csvdata'
PAGE='https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.eu.html'
CCY=('USD','GBP','JPY'); FIXINGS={'near':20,'far':60}
OFFSETS=[0,.5,.75,1.]
DAY='2024-12-31'

def extract(raw):
    d={}
    for r in rows(raw):
        c=r['CURRENCY']; dt=date.fromisoformat(r['TIME_PERIOD']).isoformat()
        if c not in CCY or r['CURRENCY_DENOM']!='EUR' or r['FREQ']!='D' or r['OBS_STATUS']!='A' or r['UNIT_MULT']!='0':raise ValueError('Unsupported source unit, series, or observation status')
        value=number(r['OBS_VALUE'])
        if value<=0 or c in d.setdefault(dt,{}):raise ValueError('Invalid quote or duplicate')
        d[dt][c]=value
    complete=[dict(date=dt,**{c:d[dt][c] for c in CCY}) for dt in sorted(d) if len(d[dt])==len(CCY)]
    if len(d)!=len(complete):raise ValueError('Incomplete fixings: inspect source rather than forward fill')
    return complete

def net_positions(in_):
    d={}
    for r in in_:
        k=(r['currency'],r['bucket']);a=number(r['amount_local'])
        if k[0] not in CCY or k[1] not in FIXINGS or not a:raise ValueError('Bad position')
        b=d.setdefault(k,[0,0])
        b[int(a<0)]+=a
    return d

def after_shock(net,base,shocked,offset):
    if not 0<=offset<=1 or set(base)!=set(shocked) or min(shocked.values())<=0 or min(base.values())<=0:raise ValueError('Bad offset or quote')
    return sum((1-offset)*(pay[0]+pay[1])*(1/shocked[c,b]-1/base[c,b]) for (c,b),pay in net.items())

def spot_book(net,fix):
    return {(c,b):fix[c] for c,b in net}

def case_shocks(net,base,hist):
    for i in range(len(hist)-max(FIXINGS.values())):
        moved={}
        for c,b in net:
            q1,q2=hist[i][c],hist[i+FIXINGS[b]][c]
            moved[c,b]=base[c,b]*(q2/q1)
        yield moved

def pctl(x,q):
    return sorted(x)[math.ceil(len(x)*q)-1]

def analyse(fixes,positions):
    d=[]; seen=set()
    for r in fixes:
        dd=date.fromisoformat(r['date']).isoformat()
        if dd in seen or (d and date.fromisoformat(dd)<=date.fromisoformat(d[-1]['date'])):raise ValueError('Duplicate or unordered dates')
        seen.add(dd)
        cc={c:number(r[c]) for c in CCY}
        if min(cc.values())<=0:raise ValueError('Invalid quote')
        d.append(dict(date=dd,**cc))
    if len(d)<400 or d[-1]['date']!=DAY:raise ValueError('Frozen release coverage mismatch')
    net=net_positions(positions); last=d[-1]; base=spot_book(net,last); n=len(net)
    exposure=[dict(currency=c,bucket=b,gross_receivable_local=round(v[0],2),gross_payable_local=round(v[1],2),net_local=round(sum(v),2),ref_local_per_eur=base[c,b],net_eur=round(sum(v)/base[c,b],2)) for (c,b),v in sorted(net.items())]
    histor=list(case_shocks(net,base,d))
    bench=[]
    shock={'EUR strengthens 10%':1.1,'EUR weakens 10%':.9}
    for o in OFFSETS:
        pnl=[after_shock(net,base,h,o) for h in histor]
        bench.append(dict(offset=f'{int(o*100)}%',sample_count=len(pnl),historical_p95_loss_eur=round(pctl([-x for x in pnl],.95),2)+0.0,
                          historical_worst_loss_eur=round(-min(pnl),2)+0.0,
                          parallel_eur_up_pnl=round(after_shock(net,base,{k:v*shock['EUR strengthens 10%'] for k,v in base.items()},o),2),
                          parallel_eur_down_pnl=round(after_shock(net,base,{k:v*shock['EUR weakens 10%'] for k,v in base.items()},o),2)))
    total=dict(reference_date=DAY,common_fixings=len(d),historical_overlapping_joint_windows=len(histor),netting_buckets=n,
               gross_reference_eur=round(sum((r[0]-r[1])/base[k] for k,r in net.items()),2),
               net_signed_reference_eur=round(sum(sum(r)/base[k] for k,r in net.items()),2),
               stress_and_offset=bench,forward_quotes_used=False)
    return d,exposure,bench,total

def build():
    fix,ex,bench,tot=analyse(list(rows((HERE/'source.csv').read_bytes())),list(rows((HERE/'demo_positions.csv').read_bytes())))
    write(HERE/'exposure_by_bucket.csv',ex);write(HERE/'offset_scenarios.csv',bench);dump(HERE/'results.json',tot)
    normalized=[(c,[100*r[c]/fix[-90][c] for r in fix[-90:]]) for c in CCY]
    dashboard(HERE/'index.html','FX Exposure and Offset Sensitivity','EUR reporting currency; ECB reference FX rates and fictional cash flows. No executable forward quotes or settlement prices.',
              [('Matched ECB fixings',tot['common_fixings']),('Gross demo flow at reference',f"€{tot['gross_reference_eur']:,.0f}"),('Unhedged 95th-percentile scenario loss',f"€{bench[0]['historical_p95_loss_eur']:,.0f}")],
              [('offset','Theoretical offset'),('historical_p95_loss_eur','Historical p95 loss (EUR)'),('historical_worst_loss_eur','Worst case (EUR)'),('parallel_eur_up_pnl','EUR +10% P&L'),('parallel_eur_down_pnl','EUR −10% P&L')],bench,
              ['FX observation units: foreign currency per EUR; divide local notional by the quote. Payables are negative. Offset ratios are applied after natural netting within currency and bucket.',
               'Use real ECB common-start historical relative moves at 20 and 60 published fixings, applied to the frozen baseline. Windows overlap, so tail summaries are descriptive and not independent validation.',
               'A matched perfect offset is a frictionless sensitivity floor, not a forward valuation. It omits carry, basis, bid/ask, line limits, actual settlement dates and mismatched cash flows.',
               'Attribution: European Central Bank. Reference observations are unchanged in source.csv. Scenarios, rebased charts and exposure metrics are independently derived.'],PAGE,'offset_scenarios.csv',chart('Last 90 ECB fixings, rebased to 100 for comparison',normalized)+evidence_table('Demo exposure by currency and bucket',[('currency','Currency'),('bucket','Bucket'),('net_local','Signed local'),('ref_local_per_eur','Local / EUR fixing'),('net_eur','Signed EUR')],ex,'exposure_by_bucket.csv'))
    print(tot)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--refresh',action='store_true');p.add_argument('--source');a=p.parse_args()
    if a.refresh:
        data=market(a.source,ECB);write(HERE/'source.csv',extract(data));provenance(HERE/'provenance.json',ECB,data,'European Central Bank EUR reference fixings, direct unmodified values on common dates; independently rebased chart and scenarios. ECB copyright: https://www.ecb.europa.eu/services/using-our-site/disclaimer/html/index.en.html')
    build()
