"""Offline extract, audit trail and static portfolio views; standard library."""
import csv, hashlib, html, io, json, math, time, urllib.request
from datetime import datetime,timezone
from pathlib import Path
TREASURY='https://home.treasury.gov/system/files/276/yield-curve-rates-1990-2024.csv'
TREASURY_PAGE='https://home.treasury.gov/interest-rates-data-csv-archive/'
def market(path,url):
    if path:return Path(path).read_bytes()
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Portfolio-Data-Replay/1.0'}),timeout=60) as r:return r.read()
        except (TimeoutError,OSError):
            if i==2:raise
            time.sleep(2**i)
def rows(d):return csv.DictReader(io.StringIO(d.decode('utf-8-sig'),newline=''))
def write(path,r):
    if not r:raise ValueError('Empty output')
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(r[0]));w.writeheader();w.writerows(r)
def dump(path,s):path.write_text(json.dumps(s,indent=2,allow_nan=False)+'\n',encoding='utf-8')
def provenance(path,url,raw,method):
    dump(path,{'source':url,'raw_bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'processed_at_utc':datetime.now(timezone.utc).isoformat(),'method':method,'positions_and_scenarios':'Fictional demonstration inputs; not market data.'})
def number(v):
    a=float(v)
    if not math.isfinite(a):raise ValueError('Non-finite numeric cell')
    return a
def yields(raw,cols,start,end):
    data=[];seen=set()
    for r in rows(raw):
        d=datetime.strptime(r['Date'],'%m/%d/%y').date().isoformat()
        if not start<=d<=end:continue
        if d in seen:raise ValueError('Duplicate published observation')
        seen.add(d)
        if any(not r[k].strip() for k in cols):raise ValueError(f'Unexpected missing observation {d}')
        y={k:number(r[k]) for k in cols}
        if any(not -10<a<20 for a in y.values()):raise ValueError('Yield schema or units invalid')
        data.append({'date':d,**y})
    if not data:raise ValueError('No yield observations')
    return sorted(data,key=lambda r:r['date'])
def chart(title,series):
    palette=['#43b8b2','#ffb45e','#d0a8ff','#e7e8ea']
    data=[float(v) for _,arr in series for v in arr]
    lo=min(0,min(data));hi=max(0,max(data));sp=max(1e-10,hi-lo)
    x=lambda i,n:44+690*i/max(1,n-1)
    y=lambda v:181-(v-lo)/sp*156
    legend=[];paths=[]
    for i,(name,arr) in enumerate(series):
        col=palette[i%len(palette)]
        legend.append(f'<span style="color:{col}">{html.escape(name)}</span>')
        points=' '.join(f'{x(j,len(arr)):.1f},{y(v):.1f}' for j,v in enumerate(arr))
        paths.append(f'<polyline points="{points}" fill="none" stroke="{col}" stroke-width="1.8" vector-effect="non-scaling-stroke"/>')
    return f'<section><h2>{html.escape(title)}</h2><div class="legend">{"".join(legend)}</div><svg viewBox="0 0 760 204" role="img" aria-label="{html.escape(title)}"><line x1="44" y1="{y(0):.1f}" x2="734" y2="{y(0):.1f}" stroke="#526687"/><text x="3" y="26" fill="#c0cde4" font-size="11">{hi:,.2f}</text><text x="3" y="181" fill="#c0cde4" font-size="11">{lo:,.2f}</text>{"".join(paths)}</svg></section>'
def dashboard(path,title,sub,kpis,fields,data,notes,link,download,svg=""):
    E=lambda t:html.escape(str(t))
    cards=''.join(f'<div><strong>{E(v)}</strong><small>{E(k)}</small></div>' for k,v in kpis)
    hdr=''.join(f"<th scope='col'>{E(l)}</th>" for _,l in fields)
    heads=''.join('<li>'+E(t)+'</li>' for t in notes)
    J=lambda x:json.dumps(x,ensure_ascii=False,allow_nan=False).replace('<','\\u003c')
    path.write_text(f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{E(title)}</title>
<style>body{{margin:0;background:#0a1324;color:#eaf1ff;font:1rem system-ui}}main{{max-width:64rem;margin:auto;padding:1rem}}header,section,.cards div{{background:#111e34;border:1px solid #2a3954;border-radius:1rem;padding:1.15rem}}header p:first-child{{color:#82dfd5;font-size:.88rem;letter-spacing:.14em;font-weight:700}}h1{{font-size:clamp(2rem,5vw,3.5rem);line-height:1.08}}a{{color:#86e4dc}}.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(10rem,1fr));gap:.65rem;margin:.7rem 0}}strong{{font-size:1.6rem;color:#8ee6d8;display:block}}small,.legend{{color:#c2cde3}}section{{margin:.7rem 0}}.table{{overflow:auto}}table{{border-collapse:collapse;width:100%;white-space:nowrap;text-align:left}}td,th{{padding:.55rem;border-bottom:1px solid #2a3954}}th{{color:#91e2d8}}input{{font:inherit;background:#0c1526;color:white;padding:.45rem;border-radius:.4rem;max-width:92%}}.legend span{{margin-right:1rem}}svg{{width:100%;height:auto}}li{{margin:.45rem 0}}</style>
<main><header><p>QUANT ANALYST / PORTFOLIO LAB</p><h1>{E(title)}</h1><p>{E(sub)}</p></header><div class="cards">{cards}</div>{svg}<section><h2>Explore the data</h2><label>Search <input id="filter" type="search" aria-label="Filter table"></label><p id="count" aria-live="polite"></p><div class="table"><table><thead><tr>{hdr}</tr></thead><tbody id="body"></tbody></table></div><p><a href="{E(download)}" download>Download CSV</a> · <a href="{E(link)}">Official data source</a></p></section><section><h2>Model and use boundaries</h2><ul>{heads}</ul></section></main>
<script>const R={J(data)},F={J([k for k,l in fields])},el=id=>document.getElementById(id);function show(){{const q=el("filter").value.toLowerCase().trim();const r=R.filter(x=>F.some(k=>String(x[k]).toLowerCase().includes(q)));el("count").textContent=r.length+" rows";el("body").replaceChildren(...r.map(x=>{{const tr=document.createElement("tr");F.forEach(k=>{{const t=document.createElement("td");t.textContent=x[k]??"—";tr.append(t)}});return tr}}))}}el("filter").addEventListener("input",show);show()</script></html>''',encoding='utf-8')

def evidence_table(title,fields,data,download):
    E=lambda t:html.escape(str(t))
    head=''.join(f"<th scope='col'>{E(label)}</th>" for k,label in fields)
    body=''.join("<tr>"+''.join(f"<td>{E(r[k])}</td>" for k,label in fields)+"</tr>" for r in data)
    return f'<section><h2>{E(title)}</h2><div class="table"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div><p><a href="{E(download)}" download>Download {E(title)} CSV</a></p></section>'
