# freshwater_thickness_export.py

import xroms
import glob
import warnings
from pathlib import Path
warnings.filterwarnings("ignore")

def open_mfroms(path_pattern):
    """Open multiple ROMS netCDF files using xroms."""
    chunk = {"xi": -1, "eta": -1, "ocean_time": -1}
    chunks = {f"{k}_{sub}": v for sub in ["rho", "u", "v", "psi"] for k, v in chunk.items()}
    chunks["ocean_time"] = chunk["ocean_time"]

    path = glob.glob(path_pattern)
    ds = xroms.open_mfnetcdf(path, chunks=chunks)
    ds, grid = xroms.roms_dataset(ds, include_cell_volume=True)
    ds.xroms.set_grid(grid)
    return ds, grid


def is_season(months, season):
    if season.lower() == "djf":
        return months.isin([12, 1, 2])
    elif season.lower() == "jja":
        return months.isin([6, 7, 8])
    raise ValueError("Season must be 'djf' or 'jja'")


def calc_fwthickness(ds, grid, season):
    u_rho = xroms.to_rho(ds.u, grid)
    v_rho = xroms.to_rho(ds.v, grid)

    results = {}
    for dye, river in zip(["dye_01", "dye_02"], ["miss", "atch"]):
        ft = (ds[dye] * ds.dz).sum("s_rho")
        uthick = (ds[dye] * ds.dz * u_rho).sum("s_rho")
        vthick = (ds[dye] * ds.dz * v_rho).sum("s_rho")

        for var, suffix, units in zip([ft, uthick, vthick],
                                      ["ft", "u_fwthick", "v_fwthick"],
                                      ["meter", "meter^2/s", "meter^2/s"]):
            var = var.sel(ocean_time=slice("2005-01-01", "2008-12-31"))
            var = var.sel(ocean_time=is_season(var["ocean_time.month"], season)).mean("ocean_time")
            var.name = f"{river}_{suffix}"
            var.attrs["units"] = units
            results[var.name] = var

    return results


def save_vars_to_netcdf(var_dict, output_dir, scheme, season):
    """Save variables to NetCDF files with structured filenames."""
    Path(output_dir).mkdir(parents=True, exist_ok=True)

    for name, data in var_dict.items():
        filename = f"{name}_{scheme}_{season}.nc"
        path = Path(output_dir) / filename
        data.to_netcdf(path)


def main():
    output_dir = "freshwater_thick"

    # Define datasets and output prefixes
    runs = {
        "gls": "/pscratch/sd/d/dylan617/txla_roms/runs/RYF0304/gls_fixed_dyes/txla_ocn_avg_RYF0304_*.nc",
        # Add other schemes like "kpp" here if needed
    }

    seasons = ["summer", "winter"]
    season_map = {"summer": "jja", "winter": "djf"}

    for scheme, path_pattern in runs.items():
        ds, grid = open_mfroms(path_pattern)
        for season in seasons:
            season_key = season_map[season]
            vars_out = calc_fwthickness(ds, grid, season_key)
            save_vars_to_netcdf(vars_out, output_dir, scheme, season)


if __name__ == "__main__":
    main()
