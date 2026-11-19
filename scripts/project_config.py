"""Validate project metadata and contain all scientific outputs."""
from pathlib import Path
from datetime import date,datetime
import json,re
from pyproj import CRS
from shapely.geometry import shape

def confined(root,value):
    p=Path(value)
    if not p.is_absolute(): p=root/p
    p=p.resolve()
    if not p.is_relative_to(root): raise ValueError("Path escapes project")
    return p

def load(path,require_inputs=True):
    path=Path(path).resolve()
    cfg=json.loads(path.read_text(encoding="utf-8"))
    if cfg.get("schema_version")!=1: raise ValueError("Unsupported config schema")
    raw=cfg.get("project_root")
    if not raw or not Path(raw).is_absolute(): raise ValueError("Set an absolute project_root")
    root=Path(raw).resolve()
    if root==Path(root.anchor): raise ValueError("Use a dedicated project directory")
    if not cfg.get("metric_crs"): raise ValueError("Specify a suitable projected metric CRS")
    crs=CRS.from_user_input(cfg["metric_crs"])
    if not crs.is_projected or any(abs(ax.unit_conversion_factor-1)>1e-9 for ax in crs.axis_info):
        raise ValueError("Use a projected CRS with metre axes")
    if not cfg.get("dem_vertical_datum"): raise ValueError("Declare DEM vertical datum")
    bounds=cfg.get("height_bounds_m",[])
    if len(bounds)!=2 or bounds[0]>=bounds[1]: raise ValueError("Invalid height bounds")
    period=cfg.get("period_utc",{})
    a=datetime.fromisoformat(period["start"].replace("Z","+00:00"))
    b=datetime.fromisoformat(period["end"].replace("Z","+00:00"))
    if a.tzinfo is None or b.tzinfo is None or a.utcoffset().total_seconds()!=0 or b.utcoffset().total_seconds()!=0 or a>=b: raise ValueError("Use ordered timezone-aware UTC endpoints")
    tracks=cfg.get("tracks",[])
    if not tracks: raise ValueError("Set tracks and independent date partitions")
    identifiers=set()
    for track in tracks:
        ident=track["id"]
        if not re.fullmatch(r"[A-Za-z0-9_-]+",ident) or ident in identifiers: raise ValueError("Invalid/duplicate track id")
        identifiers.add(ident)
        train=track.get("training_dates",[]);test=track.get("holdout_dates",[])
        if len(train)<4 or not test: raise ValueError("At least four training dates and independent dates required")
        if len(set(train))!=len(train) or len(set(test))!=len(test) or set(train)&set(test): raise ValueError("Overlapping/duplicate partitions")
        for d in train+test:
            day=date.fromisoformat(d)
            if not a.date()<=day<=b.date(): raise ValueError("Acquisition outside configured interval")
        if track.get("reference_date") not in train: raise ValueError("Reference must belong to training")
    if not cfg.get("reference_groups"): raise ValueError("Declare relative reference groups")
    aoi=confined(root,cfg.get("aoi_geojson") or "")
    if require_inputs and (not aoi.is_file() or aoi.suffix.lower() not in (".json",".geojson")): raise ValueError("Provide project-local AOI GeoJSON")
    if require_inputs:
        content=json.loads(aoi.read_text())
        features=content.get("features",[]) if content.get("type")=="FeatureCollection" else [content]
        if not features:raise ValueError("Empty AOI")
        for f in features:
            geom=shape(f.get("geometry",f))
            if geom.geom_type not in ("Polygon","MultiPolygon") or geom.is_empty or not geom.is_valid:
                raise ValueError("AOI requires valid polygon geometry")
            west,south,east,north=geom.bounds
            if not (-180<=west<=east<=180 and -90<=south<=north<=90) or east-west>180:
                raise ValueError("Partition dateline/invalid geographic AOI before processing")
    private=cfg.get("private_credentials_dir")
    if not private or not Path(private).is_absolute(): raise ValueError("Specify private credentials directory")
    private=Path(private).resolve()
    repo=Path(__file__).resolve().parents[1]
    if root.is_relative_to(repo) or repo.is_relative_to(root): raise ValueError("Keep scientific project separate from repository")
    if private.is_relative_to(root) or private.is_relative_to(repo): raise ValueError("Credentials must be outside project and repository")
    p=cfg["parameters"]
    if not 0<p["coherence_control"]<=p["coherence_primary"]<=1: raise ValueError("Invalid coherence thresholds")
    if p["closure_rad"]<=0 or p["anchor_radius_m"]<=0 or p["anchor_min_paths"]<2 or p["anchor_min_separation_m"]<=0: raise ValueError("Invalid phase/anchor constraints")
    return cfg,root
