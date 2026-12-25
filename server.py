"""Local GeoRAG-X portal. No external APIs or secret keys needed."""
import json,math,sqlite3,re,urllib.parse,os
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
import numpy as np
from parcel import audit
ROOT=Path(__file__).resolve().parent
META=json.loads((ROOT/'static/map_meta.json').read_text())
METRICS=json.loads((ROOT/'results/metrics.json').read_text())
D=dict(np.load(ROOT/'data/portal_arrays.npz'))
YEARS=META['years'];C=['Built-up','Vegetation','Water','Open land']
def finite_stat(a,func=np.mean):
    a=a[np.isfinite(a)];return round(float(func(a)),3) if a.size else None
def retrieve(query):
    tokens=re.findall(r'[a-zA-Z]{3,}',query.lower())[:18]
    stop={'the','and','for','are','what','with','from','can','this','land','about','show','please','planning'}
    tokens=list(dict.fromkeys(t for t in tokens if t not in stop))
    if not tokens:tokens=['building','development','wetland']
    match=' OR '.join('"'+t+'"' for t in tokens)
    with sqlite3.connect(ROOT/'data/knowledge_base.sqlite3') as db:
        db.row_factory=sqlite3.Row
        rows=db.execute('SELECT c.file,c.title,c.authority,c.date,c.page,c.url,c.text FROM chunks_fts JOIN chunks c ON c.id=chunks_fts.rowid WHERE chunks_fts MATCH ? ORDER BY bm25(chunks_fts) LIMIT 20',(match,)).fetchall()
    out=[];seen=set()
    for x in rows:
        k=(x['file'],x['page'])
        if k in seen:continue
        seen.add(k);z=dict(x);z['excerpt']=re.sub(r'\s+',' ',z.pop('text')).strip()[:620];z['local_pdf']='/documents/'+urllib.parse.quote(z['file'])+'#page='+str(z['page']);out.append(z)
        if len(out)==4:break
    return out
def assess(body):
    year=int(body.get('year',2025));i=YEARS.index(year);h,w=META['height'],META['width']
    bounds=body.get('aoi',[0,0,w,h])
    if not isinstance(bounds,list) or len(bounds)!=4:raise ValueError('AOI needs four pixel coordinates.')
    x0,y0,x1,y1=[float(x) for x in bounds]
    if not all(math.isfinite(x) for x in (x0,y0,x1,y1)):raise ValueError('Invalid coordinates.')
    x0,x1=sorted([x0,x1]);y0,y1=sorted([y0,y1])
    if x1<0 or x0>=w or y1<0 or y0>=h:raise ValueError('Selection is outside raster.')
    x0=max(0,min(w-1,math.floor(x0)));x1=max(x0+1,min(w,math.ceil(x1)));y0=max(0,min(h-1,math.floor(y0)));y1=max(y0+1,min(h,math.ceil(y1)))
    sl=np.s_[y0:y1,x0:x1];m=D['maps'][:,sl[0],sl[1]];v=m[i]!=255;dom=(D['provenance'][sl]!=255);boundary=D['boundary'][sl]==1
    if body.get('boundary_only'):dom&=boundary;v&=boundary
    valid=int((v&dom).sum());den=int(dom.sum());common=(m!=255).all(0)&dom
    def stats(k,mask):
        return [int(((m[k]==j)&mask).sum()) for j in range(1,5)]
    road=finite_stat(np.where(dom,D['roads'][sl],np.nan),np.min);water=finite_stat(np.where(dom,D['water'][sl],np.nan),np.min);slope=finite_stat(np.where(dom,D['slope'][sl],np.nan));elevation=finite_stat(np.where(dom,D['elevation'][sl],np.nan))
    indices=[finite_stat(np.where(v&dom,D['indices'][i,j][sl],np.nan)) for j in range(3)]
    counts=stats(i,dom);flags=[];terms=['development','building','planning']
    if water is not None and water<=100 or counts[2]>0:flags.append('Water proximity or mapped water — review environmental constraints.');terms=['river','water','wetland','buffer','flood']
    if slope is not None and slope>=15:flags.append('Mean slope ≥15° — terrain and engineering review needed.');terms+=['slope','terrain']
    if road is not None and road>500:flags.append('Nearest mapped road >500 m — review accessibility.');terms+=['road','access']
    if den==0 or valid==0:status='Insufficient satellite data';flags.append('No valid classified study pixels in selection.')
    elif valid/max(den,1)<.8 or None in (road,water,slope):status='Insufficient evidence';flags.append('Coverage below 80% or GIS evidence incomplete.')
    elif flags:status='Review required'
    else:status='Potentially favorable';flags.append('No screening trigger; this does not establish permission or suitability.')
    p=D['provenance'][sl];rec=int(((p==2)&v&dom).sum()) if year==2025 else 0
    if rec:flags.append('Includes alternate-image candidates. Independent QA-screened 2025 observations corroborate the recovered area; original composite dates and QA remain unverified.')
    pair=(m[0]!=255)&(m[2]!=255)&dom
    transitions={}
    for a,b in ((0,1),(1,2),(0,2)):
        comparable=(m[a]!=255)&(m[b]!=255)&dom
        transitions[f'{YEARS[a]}_{YEARS[b]}']={
            'comparable':int(comparable.sum()),
            'new_urban':int((comparable&(m[a]!=1)&(m[b]==1)).sum()),
            'lost_urban':int((comparable&(m[a]==1)&(m[b]!=1)).sum()),
            'vegetation_loss_other':int((comparable&(m[a]==2)&(m[b]!=2)&(m[b]!=1)).sum())}
    gt=META['geotransform']
    bounds_wgs84=[round(gt[0]+x0*gt[1],7),round(gt[3]+y1*gt[5],7),round(gt[0]+x1*gt[1],7),round(gt[3]+y0*gt[5],7)]
    return {'model':METRICS['model'],'benchmark_OA':METRICS['hybrid']['OA'],'benchmark_status':METRICS['status'],'probability_scope':'Uncalibrated recovery branch only; no probability supplied for archived pixels.','archived_model_pixels':int(((D['model_source'][i][sl]==1)&v&dom).sum()),'year':year,'aoi':[x0,y0,x1,y1],'bounds_wgs84':bounds_wgs84,'boundary_only':bool(body.get('boundary_only')),'transitions':transitions,'status':status,'flags':flags,'area_approx_km2':round(den*META['pixel_area_approx_m2']/1e6,3),'domain_pixels':den,'valid_pixels':valid,'recovered_pixels':rec,'coverage_pct':round(100*valid/den,2) if den else 0,'class_counts':counts,'indices':dict(zip(['NDVI','NDBI','NDWI'],indices)),'GIS':{'road_m':road,'water_m':water,'mean_slope_deg':slope,'mean_elevation_m':elevation},'mean_max_probability_uncalibrated':finite_stat(np.where(v&dom,D['confidence'][i][sl],np.nan)),'timeline':[{'year':y,'valid':sum(stats(k,dom)),'classes':stats(k,dom),'common_classes':stats(k,common)} for k,y in enumerate(YEARS)],'common_all_years_pixels':int(common.sum()),'change':{'pair_2015_2025_comparable':int(pair.sum()),'new_urban_pixels':int((pair&(m[0]!=1)&(m[2]==1)).sum()),'lost_urban_pixels':int((pair&(m[0]==1)&(m[2]!=1)).sum())},'evidence':retrieve(' '.join(terms)),'notice':'Research screening only. 100 m / 15° / 500 m are arbitrary screening thresholds, not statutory regulations. Document extracts are from an archived corpus, not current legal verification.'}
class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*a,**k):super().__init__(*a,directory=str(ROOT/'static'),**k)
    def send_json(self,data,status=200):
        payload=json.dumps(data,allow_nan=False).encode();self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(payload)));self.end_headers();self.wfile.write(payload)
    def do_GET(self):
        if self.path=='/api/metrics':return self.send_json(METRICS)
        if self.path=='/api/meta':return self.send_json(META)
        return super().do_GET()
    def do_POST(self):
        try:
            n=int(self.headers.get('Content-Length','0'))
            if n<=0 or n>15_000_000:raise ValueError('Request size invalid (maximum 15 MB).')
            body=json.loads(self.rfile.read(n))
            if self.path=='/api/assess':return self.send_json(assess(body))
            if self.path=='/api/parcels':return self.send_json(audit(body))
            if self.path=='/api/ask':return self.send_json({'evidence':retrieve(str(body.get('query',''))),'notice':'Retrieved archived extracts; confirm current applicability with competent authority.'})
            return self.send_json({'error':'Unknown route'},404)
        except (ValueError,KeyError,TypeError,IndexError) as e:return self.send_json({'error':str(e)},400)
        except Exception as e:
            print('API error:',repr(e));return self.send_json({'error':'Could not complete computation. Check input or local dependencies.'},500)
if __name__=='__main__':
    import sys,threading,webbrowser
    port=int(os.getenv('GEORAG_PORT','8765'))
    server=ThreadingHTTPServer(('127.0.0.1',port),Handler)
    url=f'http://127.0.0.1:{port}'
    print(f'GeoRAG-X research portal: {url}',flush=True)
    if '--open' in sys.argv:
        threading.Timer(.6,lambda:webbrowser.open(url)).start()
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
