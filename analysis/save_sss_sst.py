# Saves summer (JJA) and winter (DJF) averages of ROMS and MPAS-O output. 

#!/usr/bin/env python3

import warnings
warnings.filterwarnings("ignore")
import numpy as np
import xarray as xr
import glob
import xroms
import matplotlib.pyplot as plt

# ----------------------
# Functions
# ----------------------

def open_mfroms(path):
    """Open ROMS multiple netCDF files using xroms."""
    chunk = {"xi": -1, "eta": -1, "ocean_time": -1} 
    chunks = {f"{k}_{sub}": v for sub in ["rho", "u", "v", "psi"] for k, v in chunk.items()}
    chunks["ocean_time"] = chunk["ocean_time"]

    ds = xroms.open_mfnetcdf(path, chunks=chunks)
    ds, grid = xroms.roms_dataset(ds, include_cell_volume=True)
    ds.xroms.set_grid(grid)
    return ds, grid

def is_amj(month):
    """Return June, July, August mask."""
    return month.isin([6, 7, 8])

def is_djf(month):
    """Return December, January, February mask."""
    return month.isin([12, 1, 2])

def load_and_clean(paths):
    """Load multiple MPAS-O files and remove duplicate times."""
    ds = xr.open_mfdataset(paths, combine='nested', concat_dim='Time')
    ds = ds.sortby(ds.xtime)
    unique_xtime, unique_indices = np.unique(ds.xtime.values, return_index=True)
    ds = ds.isel(Time=unique_indices)
    ds['Time'] = ds.xtime
    return ds

def extract_roms_means(dsg, dsk, season):
    """Compute ROMS summer or winter surface salinity and temperature, and save them."""
    if season == "summer":
        mask_func = is_amj
    elif season == "winter":
        mask_func = is_djf
    else:
        raise ValueError("season must be 'summer' or 'winter'")

    # Salinity
    sss_g = dsg.salt.sel(ocean_time=mask_func(dsg['ocean_time.month'])).isel(s_rho=-1).mean('ocean_time')
    sss_k = dsk.salt.sel(ocean_time=mask_func(dsk['ocean_time.month'])).isel(s_rho=-1).mean('ocean_time')
    sss_g.to_netcdf(f'sss_gls_{season}_2005_2007.nc')
    sss_k.to_netcdf(f'sss_kpp_{season}_2005_2007.nc')

    # Temperature
    sst_g = dsg.temp.sel(ocean_time=mask_func(dsg['ocean_time.month'])).isel(s_rho=-1).mean('ocean_time')
    sst_k = dsk.temp.sel(ocean_time=mask_func(dsk['ocean_time.month'])).isel(s_rho=-1).mean('ocean_time')
    sst_g.to_netcdf(f'sst_gls_{season}_2005_2007.nc')
    sst_k.to_netcdf(f'sst_kpp_{season}_2005_2007.nc')


def extract_mpas_means(season):
    """Compute MPAS-O summer or winter mean surface salinity and temperature."""
    if season == 'summer':
        jra_paths = [
            '/pscratch/sd/d/dylan617/mpaso_gom/ryf_default_riv/...06-01_00.00.00.nc',
            '/pscratch/sd/d/dylan617/mpaso_gom/ryf_default_riv/...07-01_00.00.00.nc',
            '/pscratch/sd/d/dylan617/mpaso_gom/ryf_default_riv/...08-01_00.00.00.nc',
            # Add more as needed
        ]
        usgs_paths = [
            '/pscratch/sd/d/dylan617/mpaso_gom/usgs_rivers_z64/...06-01_00.00.00.nc',
            '/pscratch/sd/d/dylan617/mpaso_gom/usgs_rivers_z64/...07-01_00.00.00.nc',
            '/pscratch/sd/d/dylan617/mpaso_gom/usgs_rivers_z64/...08-01_00.00.00.nc',
            # Add more as needed
        ]
    else:
        raise NotImplementedError("Winter paths not defined.")

    ds_jra = load_and_clean(jra_paths)
    ds_usgs = load_and_clean(usgs_paths)

    # Surface variables
    sss_j = ds_jra.salinityAtSurface.mean('Time').load()
    sss_u = ds_usgs.salinityAtSurface.mean('Time').load()
    sst_j = ds_jra.temperatureAtSurface.mean('Time').load()
    sst_u = ds_usgs.temperatureAtSurface.mean('Time').load()

    sss_j.to_netcdf(f'sss_mpaso_jra_{season}_2005_2007.nc')
    sss_u.to_netcdf(f'sss_mpaso_usgs_{season}_2005_2007.nc')
    sst_j.to_netcdf(f'sst_mpaso_jra_{season}_2005_2007.nc')
    sst_u.to_netcdf(f'sst_mpaso_usgs_{season}_2005_2007.nc')


# ----------------------
# Main Execution
# ----------------------
if __name__ == "__main__":
    season = 'summer'  # 'summer' or 'winter'

    # ROMS paths
    path_gls = glob.glob('/pscratch/sd/d/dylan617/txla_roms/runs/RYF0304/gls_fixed_dyes/txla_ocn_his_RYF0304_*.nc')
    path_kpp = glob.glob('/pscratch/sd/d/dylan617/txla_roms/runs/RYF0304/kpp_fixed_dyes_har_rismooth_five/txla_ocn_his_RYF0304_*.nc')

    # Load ROMS datasets
    dsg, gridg = open_mfroms(path_gls)
    dsk, gridk = open_mfroms(path_kpp)

    # Subset time
    dsg = dsg.sel(ocean_time=slice('2005', '2007'))
    dsk = dsk.sel(ocean_time=slice('2005', '2007'))

    # ROMS means
    extract_roms_means(dsg, dsk, season)

    # MPAS-O means
    extract_mpas_means(season)
