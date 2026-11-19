"""Jointly fit velocity/height to measured epoch phase; retain nonlinear displacement."""
from pathlib import Path
import argparse,numpy as np
from ps_math import fit_epoch_model

def solve(phase,height_response,time_years,signed_m_per_rad):
    phase=np.asarray(phase,dtype=float);height_response=np.asarray(height_response,dtype=float);time_years=np.asarray(time_years,dtype=float)
    if phase.ndim!=2 or height_response.shape!=phase.shape or len(time_years)!=phase.shape[0] or len(time_years)<4:
        raise ValueError("Use >=4 epochs by points and matching height response/time arrays")
    if not np.isfinite(phase).all() or not np.isfinite(height_response).all() or not np.isfinite(time_years).all():
        raise ValueError("Mask incomplete observations explicitly before fitting")
    if np.any(np.diff(time_years)<=0) or not np.isfinite(signed_m_per_rad) or signed_m_per_rad==0:
        raise ValueError("Require increasing native UTC times and a nonzero signed conversion")
    v,h,se,corrected=fit_epoch_model(phase,height_response,time_years,signed_m_per_rad)
    return {"velocity_m_year":v,"residual_height_m":h,"conditional_velocity_se_m_year":se,
            "displacement_toward_m":(corrected-corrected[0])*signed_m_per_rad,
            "identifiable":np.isfinite(v)&np.isfinite(h)}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("observations",type=Path);p.add_argument("output",type=Path)
    a=p.parse_args()
    if a.output.exists():raise FileExistsError("Refuse overwriting a previous fit")
    with np.load(a.observations,allow_pickle=False) as data:
        result=solve(data["epoch_phase"],data["epoch_height_response"],data["time_years"],float(data["signed_m_per_rad"].item()))
        for key in ["point_index","epochs"]:
            if key in data:result[key]=data[key]
    a.output.parent.mkdir(parents=True,exist_ok=True);np.savez_compressed(a.output,**result)
if __name__=="__main__":main()
