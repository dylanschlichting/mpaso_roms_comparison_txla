# Makes toy riverTransport data needed for testing custom riverRunoffFlux simulations
# Note - ChatGPT used to generate functions and clean up syntax. 
import numpy as np
from netCDF4 import Dataset
from datetime import datetime, timedelta

# Set the dimensions. nCells determined from QU240 mesh size.
nCells = 7153 # Number of cells in QU240 mesh. 
Time = 365
StrLen = 64

def remove_spaces_keep_dimension(text, placeholder=' '):
    """
    Replaces all spaces in a string with a specified placeholder character, 
    maintaining the original length of the string.

    Args:
        text (str): The input string.
        placeholder (str, optional): The character to use as a placeholder. Defaults to a space.

    Returns:
        str: The modified string with spaces replaced by placeholders.
    """
    return text.replace(' ', placeholder)

def process_list_of_strings(string_list, placeholder=' '):
    """
    Applies `remove_spaces_keep_dimension` to a list of strings.

    Args:
        string_list (list): List of input strings.
        placeholder (str, optional): The character to use as a placeholder. Defaults to a space.

    Returns:
        list: A list of modified strings with spaces replaced by placeholders.
    """
    return [remove_spaces_keep_dimension(text, placeholder) for text in string_list]

# Create the NetCDF file
with Dataset('river_forcing.nc', 'w', format='NETCDF4') as f:
    # Define dimensions
    f.createDimension('Time', None)
    f.createDimension('nCells', nCells)
    f.createDimension('StrLen', StrLen)

    time_var = f.createVariable('TIME', 'f8', ('Time',))
    time_var[:] = np.arange(Time)  # Set time values to 0, 1, ..., 364
    time_var.setncattr('units', "DAYS")
    time_var.setncattr('time_origin', "01-JAN-0001 00:00:00")
    time_var.setncattr('calendar', "NOLEAP")
    time_var.setncattr('modulo', 365.0)
    time_var.setncattr('axis', "T")

    # Starting date: 0001-01-01 00:00:00
    start_date = datetime(1, 1, 1, 0, 0, 0)
    # Create the xtime variable (character array)
    xtime = f.createVariable('xtime', 'S1', ('Time', 'StrLen'))  # 'S1' is the dtype for string
    # Generate xtime values (strings in format: YYYY-MM-DD HH:MM:SS)
    xtime[:] = np.array([list((start_date + timedelta(days=i)).strftime('%04Y-%m-%d_%H:%M:%S').ljust(StrLen)) for i in range(Time)], dtype='S1')

    # Create variables
    fill_value=1.0e30
    riverTransport = f.createVariable('riverTransport', 'f8', 
                                      ('Time', 'nCells'),
                                      fill_value=fill_value)
    riverTransport[:,:] = 1  # Set all values to 1 for all nCells
    # Increase slightly w.r.t. time so we can see temporal variability in the log file
    for j in range(Time):
        riverTransport[j,:] = j+0.8  # integer day +0.8
    riverTransport.setncattr('long_name', "River volume fluxes")
    riverTransport.setncattr('units', "m^3 s^-1")