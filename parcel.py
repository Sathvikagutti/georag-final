"""Parcel geometry comparison, in EPSG:32644. Works with Shapely/pyproj or GDAL/OGR."""
import json, math
from itertools import combinations
try:
    from shapely.geometry import shape, Point
    from shapely.ops import transform
    from pyproj import Transformer
    tr=Transformer.from_crs(4326,32644,always_xy=True)
    def geom(g): return transform(tr.transform,shape(g))
    def valid(g): return g.is_valid and not g.is_empty
    def area(g): return g.area
    def intersect(a,b): return a.intersection(b)
    def union(a,b): return a.union(b)
    def shared(a,b): return a.boundary.intersection(b.boundary).length
    def center(a,b): return a.centroid.distance(b.centroid)
    def vertices(g):
        parts=list(g.geoms) if g.geom_type=='MultiPolygon' else [g]
        return [Point(x,y) for p in parts for r in [p.exterior,*p.interiors] for x,y,*_ in r.coords]
    def displacement(a,b): return max(max(v.distance(b.boundary) for v in vertices(a)),max(v.distance(a.boundary) for v in vertices(b)))
except ImportError:
    from osgeo import ogr,osr
    s=osr.SpatialReference();s.ImportFromEPSG(4326);s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    t=osr.SpatialReference();t.ImportFromEPSG(32644);t.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    tr=osr.CoordinateTransformation(s,t)
    def geom(g):
        o=ogr.CreateGeometryFromJson(json.dumps(g));o.Transform(tr);return o
    def valid(g): return g is not None and g.IsValid() and not g.IsEmpty()
    def area(g): return g.GetArea()
    def intersect(a,b): return a.Intersection(b)
    def union(a,b): return a.Union(b)
    def shared(a,b): return a.Boundary().Intersection(b.Boundary()).Length()
    def center(a,b): return a.Centroid().Distance(b.Centroid())
    def vertices(g):
        if g.GetGeometryCount():
            return [v for n in range(g.GetGeometryCount()) for v in vertices(g.GetGeometryRef(n))]
        pts=[]
        for i in range(g.GetPointCount()):
            p=ogr.Geometry(ogr.wkbPoint);p.AddPoint_2D(g.GetX(i),g.GetY(i));pts.append(p)
        return pts
    def displacement(a,b):
        ab,bb=a.Boundary(),b.Boundary()
        return max(max(v.Distance(bb) for v in vertices(a)),max(v.Distance(ab) for v in vertices(b)))
def number(x):
    try:
        n=float(x)
        return n if math.isfinite(n) and n>=0 else None
    except (ValueError,TypeError):return None
def features(fc):
    if not isinstance(fc,dict) or fc.get('type')!='FeatureCollection':raise ValueError('Provide a WGS84 GeoJSON FeatureCollection.')
    if len(fc['features'])>300:raise ValueError('Maximum 300 parcels per file.')
    out={}
    for f in fc['features']:
        p=f.get('properties') or {};key=str(p.get('parcel_id','')).strip()
        if not key or key in out:raise ValueError('Each parcel needs a unique parcel_id.')
        g=f.get('geometry') or {}
        if g.get('type') not in ('Polygon','MultiPolygon'):raise ValueError(f'{key}: polygon required.')
        # Only local WGS84 coordinate data; no silent assumptions about projected inputs.
        def validate_coords(c):
            if isinstance(c,list) and len(c)>=2 and isinstance(c[0],(int,float)):
                if not all(math.isfinite(float(x)) for x in c[:2]) or not (79<=c[0]<=82 and 15<=c[1]<=18):raise ValueError('Coordinates must be WGS84 lon/lat in the Vijayawada region.')
            else:
                for x in c:validate_coords(x)
        validate_coords(g['coordinates'])
        q=geom(g)
        if not valid(q) or area(q)<=0:raise ValueError(f'{key}: invalid or empty polygon. Correct its geometry first.')
        out[key]=(q,p)
    return out
def graph(d):
    edges=set(); overlaps=[]
    for a,b in combinations(sorted(d),2):
        x,y=d[a][0],d[b][0];over=area(intersect(x,y))
        if over>0.1:overlaps.append({'parcels':[a,b],'overlap_m2':round(over,2)})
        if shared(x,y)>0.5:edges.add((a,b))
    return edges,overlaps
def audit(body):
    o=features(body['official']);f=features(body['field'])
    records=body.get('records',[])
    if not isinstance(records,list):raise ValueError('Registration records must be an array.')
    r={}
    for rec in records:
        k=str(rec.get('parcel_id','')).strip()
        if not k or k in r:raise ValueError('Each registration record needs a unique parcel_id.')
        r[k]=rec
    og,oo=graph(o);fg,fo=graph(f);rows=[];splits=[]
    for k in sorted(set(o)|set(f)|set(r)):
        op=o.get(k);fp=f.get(k);rec=r.get(k,{});props=op[1] if op else {};flags=[]
        row={'parcel_id':k,'survey_number':props.get('survey_number'),'registration_evidence':bool(rec.get('evidence_ref')),'official_evidence_ref':props.get('evidence_ref'),'field_evidence_ref':fp[1].get('evidence_ref') if fp else None,'registration_ref':rec.get('evidence_ref'),'official_area_m2':None,'field_area_m2':None,'recorded_extent_m2':number(props.get('recorded_extent_m2')),'registered_extent_m2':number(rec.get('extent_m2')),'transaction_date':rec.get('transaction_date'),'revenue_transaction_date':props.get('transaction_date'),'mutation_status':rec.get('mutation_status'),'revenue_mutation_status':props.get('mutation_status')}
        if not op:flags.append('Official polygon absent')
        if not fp:flags.append('Field polygon absent')
        if not row['registration_evidence']:flags.append('Registration evidence not supplied')
        if op:
            row['official_area_m2']=round(area(op[0]),2)
            if row['recorded_extent_m2'] is not None and abs(row['official_area_m2']-row['recorded_extent_m2'])>max(1,.02*row['recorded_extent_m2']):flags.append('Revenue recorded extent differs from cadastral geometry')
        if fp:row['field_area_m2']=round(area(fp[0]),2)
        if op and fp:
            a,b=op[0],fp[0];aa,bb=area(a),area(b);i=area(intersect(a,b));u=area(union(a,b))
            row.update(area_difference_m2=round(bb-aa,2),area_difference_pct=round(100*(bb-aa)/aa,2),iou_pct=round(100*i/u,2),centroid_displacement_m=round(center(a,b),2),boundary_vertex_displacement_m=round(displacement(a,b),2),missing_official_region_m2=round(aa-i,2),extra_field_region_m2=round(bb-i,2),symmetric_difference_m2=round(aa+bb-2*i,2))
            if abs(bb-aa)>max(1,.02*aa):flags.append('Area difference exceeds demo review threshold')
            if i/u<.95:flags.append('Boundary overlap below 95% review threshold')
            if row['recorded_extent_m2'] is not None and abs(bb-row['recorded_extent_m2'])>max(1,.02*row['recorded_extent_m2']):flags.append('Field area differs from revenue recorded extent')
        if op and rec:
            for field in ('survey_number','transaction_date','mutation_status'):
                if props.get(field) and rec.get(field) and str(props[field]).strip().casefold()!=str(rec[field]).strip().casefold():flags.append(field.replace('_',' ').title()+' mismatch')
            if row['registered_extent_m2'] is not None and row['recorded_extent_m2'] is not None and abs(row['registered_extent_m2']-row['recorded_extent_m2'])>max(1,.02*row['recorded_extent_m2']):flags.append('Registered and revenue extents differ')
        row['flags']=flags;rows.append(row)
    # Detect one-to-many spatial correspondences (not a declaration of subdivision).
    for k,(x,_) in o.items():
        match=[j for j,(y,_) in f.items() if area(intersect(x,y))>max(1,.10*area(x))]
        if len(match)>1:splits.append({'official':k,'field_candidates':match})
    return {'source':'synthetic demonstration' if body.get('demo') else 'user-supplied, not independently authenticated','parcels':rows,'graph':{'official_nodes':sorted(o),'field_nodes':sorted(f),'official_edges':sorted(og),'field_edges':sorted(fg),'lost_edges':sorted(og-fg),'new_edges':sorted(fg-og),'edit_count_fixed_id':len(set(o)^set(f))+len(og^fg),'official_overlaps':oo,'field_overlaps':fo,'one_to_many_candidates':splits,'isolated_official_nodes':[k for k in o if not any(k in e for e in og)],'isolated_field_nodes':[k for k in f if not any(k in e for e in fg)]},'method':'WGS84 polygons projected to UTM 44N; exact shared boundary >0.5 m, overlap >0.1 m²; fixed-ID graph edit count (not optimized graph edit distance). Thresholds are engineering demo flags, not official tolerances. Boundary vertex displacement is the maximum vertex-to-opposite-boundary distance in both directions (discrete approximation). It is not a certified survey tolerance.','notice':'Potential discrepancies only. Evidence references and records are not authenticated; no legal title, survey certification, or dispute determination.'}
