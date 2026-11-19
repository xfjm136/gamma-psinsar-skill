"""Fit prepared native spatial-arc observations with the user's licensed GAMMA."""
from pathlib import Path
import argparse,hashlib,json,shutil,subprocess
import numpy as np

def validate_fit(unwrapped,residual,rate,height,rate_to_phase,height_response,tolerance,mask=None):
    predicted=np.asarray(rate_to_phase)*np.asarray(rate)[None,:]+np.asarray(height_response)*np.asarray(height)[None,:]
    if predicted.shape!=np.asarray(unwrapped).shape:raise ValueError("Model coefficients do not match measured phase shape")
    error=np.abs(np.asarray(unwrapped)-np.asarray(residual)-predicted)
    if mask is not None:error=error[:,np.asarray(mask,dtype=bool)]
    if not error.size:raise ValueError("No accepted arcs available for model reconstruction")
    if not np.isfinite(error).all():raise ValueError("Nonfinite model reconstruction")
    p95=float(np.quantile(error,.95))
    if p95>tolerance:raise ValueError("Native phase-model reconstruction failed")
    return {"reconstruction_p95_rad":p95,"tolerance_rad":tolerance,
            "model_coherence":np.abs(np.exp(1j*residual).mean(axis=0)).tolist()}

def file_digest(path):
    digest=hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda:f.read(4*1024**2),b""):digest.update(block)
    return digest.hexdigest()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ["slc_parameters","itab","pbase","arc_points","wrapped_complex","coefficients","output"]:
        p.add_argument(name,type=Path)
    p.add_argument("--max-height-m",type=float,required=True);p.add_argument("--min-rate-m-year",type=float,required=True)
    p.add_argument("--max-rate-m-year",type=float,required=True);p.add_argument("--max-sigma",type=float,required=True)
    p.add_argument("--reconstruction-tolerance-rad",type=float,required=True);p.add_argument("--coherence-min",type=float,required=True)
    p.add_argument("--model",type=int,default=4,choices=[4,6]);a=p.parse_args()
    if a.max_height_m<=0 or a.min_rate_m_year>=a.max_rate_m_year or a.max_sigma<=0 or a.reconstruction_tolerance_rad<=0 or not 0<a.coherence_min<=1:
        raise ValueError("Invalid calibrated fit limits")
    executable=shutil.which("def_mod_pt")
    if not executable:raise RuntimeError("User must install licensed GAMMA and set module PATH")
    for name in ["slc_parameters","itab","pbase","arc_points","wrapped_complex","coefficients"]:
        if not getattr(a,name).is_file():raise FileNotFoundError("Missing native arc input: "+name)
    records=[line.split() for line in a.itab.read_text().splitlines() if line.strip()]
    if not records or any(len(row)!=4 for row in records):raise ValueError("Expect native four-column ITAB")
    n=a.arc_points.stat().st_size//8;k=len(records)
    if n==0 or a.arc_points.stat().st_size%8 or a.wrapped_complex.stat().st_size!=k*n*8:raise ValueError("Native point/phase dimensions differ")
    if a.output.exists():raise FileExistsError("Use a fresh fit output directory")
    a.output.mkdir(parents=True)
    fields={key:a.output/key for key in ["residual","height","rate","unwrapped","sigma","accepted","height_error","rate_error"]}
    command=[executable,str(a.arc_points),"-",str(a.slc_parameters),"-",str(a.itab),str(a.pbase),"0",
        str(a.wrapped_complex),"1","-",*[str(fields[x]) for x in ["residual","height","rate","unwrapped","sigma","accepted"]],
        str(a.max_height_m),str(a.min_rate_m_year),str(a.max_rate_m_year),str(a.max_sigma),str(a.model),
        str(fields["height_error"]),str(fields["rate_error"])]
    with (a.output/"gamma_fit.log").open("wb") as f:subprocess.run(command,stdout=f,stderr=subprocess.STDOUT,check=True)
    def read(name,shape,dtype=">f4"):
        if fields[name].stat().st_size!=np.prod(shape)*np.dtype(dtype).itemsize:raise ValueError("Invalid GAMMA output shape")
        return np.fromfile(fields[name],dtype=dtype).reshape(shape)
    residual=read("residual",(k,n));unwrapped=read("unwrapped",(k,n))
    rate=read("rate",(n,));height=read("height",(n,));accepted=read("accepted",(n,),"u1")==1
    with np.load(a.coefficients,allow_pickle=False) as coeff:
        report=validate_fit(unwrapped,residual,rate,height,coeff["rate_to_phase"],coeff["height_response"],a.reconstruction_tolerance_rad,mask=accepted)
    coherence=np.asarray(report.pop("model_coherence"))
    keep=accepted & (coherence>=a.coherence_min) & (np.abs(height)<=a.max_height_m) & (rate>=a.min_rate_m_year) & (rate<=a.max_rate_m_year)
    keep.astype("u1").tofile(a.output/"accepted_quality.u1")
    report.update(arcs=n,pairs=k,accepted_arcs=int(keep.sum()),coherence_min=a.coherence_min,
                  note="Local fit only; temporal/spatial closure and redundant-path screening are still required.",
                  input_hashes={name:file_digest(getattr(a,name)) for name in ["slc_parameters","itab","pbase","arc_points","wrapped_complex","coefficients"]})
    (a.output/"fit_measurements.json").write_text(json.dumps(report,indent=2)+"\n")
    if not keep.any():raise RuntimeError("No measured arc meets calibrated model requirements")
if __name__=="__main__":main()
