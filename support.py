
"""Support functions for scansheet.py"""
from pathlib import Path
import platform
import datetime
import fnmatch
import h5py
import csv
import re
import os


PROCESSORS = {
    'raw':       lambda x: x,
    'string':    lambda x: x.decode("utf-8"),
    'int':       lambda x: int(x),
    'round0':    lambda x: int(round(float(x), 0)),
    'round1':    lambda x: round(float(x), 1),
    'round2':    lambda x: round(float(x), 2),
    'round3':    lambda x: round(float(x), 3),
    'round4':    lambda x: round(float(x), 4),
    'float':     lambda x: float(x),
    'datetime':  lambda x: str(str2datetime_2(x.decode("utf-8"))),
    'bool':      lambda x: bool(x[0] == 1),
    'list_int':  lambda x: str([int(_) for _ in x]),
    'list_float':lambda x: str([float(_) for _ in x]),
    'list_bool': lambda x: str([bool(_ == 1) for _ in x]),
}

def operating_system():
    """Return string with name of operating system (windows, linux, or mac)."""
    system = platform.system().lower()
    is_windows = system == 'windows'
    is_linux = system == 'linux'
    is_mac = system == 'darwin'
    if is_windows:
        return 'windows'
    elif is_linux:
        return 'linux'
    elif is_mac:
        return 'mac'
    else:
        raise ValueError('OS not recognized')
is_windows = operating_system() == 'windows'
is_linux   = operating_system() == 'linux'
is_mac     = operating_system() == 'mac'

def load_attrs(filepath, attrsdict, verbose=False):
    """Open a hdf5 file and read metadata.
    
    Args:
        filepath (str or Path): path to hdf5 file.
        attrsdict (dict): dictionary with the following format:
            {
                'name1': {'Processing': 'type1', 'Address': 'address1'},
                'name2': {'Processing': 'type2', 'Address': 'address2'},
                ...
            }
            where type can be one of the following:
                - raw: no processing, return the value as it is in the hdf5 file
                - string: decode bytes to string using utf-8 encoding
                - int: convert to integer
                - float: convert to float
                - round0, round1, round2, round3, round4: round to X decimal places (e.g. round2 rounds to 2 decimal places)
                - datetime: convert this string pattern 'year-month-dayThour:minute:second.millisecond'
                    (eg. '2022-07-20T21:08:36.921') to datetime object
                - bool: convert to boolean (True if value is 1, False otherwise)
                - list_int: convert to list of integers
                - list_float: convert to list of floats
                - list_bool: convert to list of booleans (True if value is 1, 
                False otherwise)
        verbose (bool, optional): If True, print error messages when processing
            fails for an attribute. Default is False.
    
    Returns:
        dict: dictionary with the same keys as attrsdict and values processed 
        according to the specified type. If processing fails for an attribute, 
        its value will be set to None.
    """
    # open the hdf5 file and load the metadata according to the addresses in attrsdict
    final = {}
    with h5py.File(Path(filepath), 'r') as f:
        for name in attrsdict:
            type_ = attrsdict[name]['Processing']
            address = attrsdict[name]['Address']
            try: 
                final[name] = PROCESSORS[type_](f[address][()])
            except Exception as e:
                if verbose: print(name+': ', e)
                final[name] = None
    return final

def read_csv(filepath, delimiter=',', comments='#', strip=True):
    """Return a dictionary 

    Args:
        filepath (string or Path): csv filepath.
        delimiter (string, optional): Delimiter string. Default is ','
        comments (string, optional): string that signals comment lines.
            Default is '#'.
        strip (bool, optional): If True, trailling spaces in each item are 
            removed. In practice, this allows for column aligned csv files.
            Default is True.

    Returns:
        dict
    """
    with open(Path(filepath)) as csv_file:
        csv_reader = csv.reader(csv_file, delimiter=delimiter)
        values = []
        for row in csv_reader:
            if len(row) > 0:  # remove empty lines
                if row[0].startswith(comments) == False: # remove comments
                    if strip:
                        values.append([_.strip() for _ in row])
                    else:
                        values.append(row)

    return {_[0]: _[1:] for _ in values}

def filelist(dirpath='.', string='*', case_sensitive=True):
    """Returns a list with all the files containing `string` in its name.

    Note:
        List is sorted by the filename.

    Args:
        dirpath (str or pathlib.Path, optional): list with full file directory
            paths.
        string (str, optional): pattern. only filenames with this string will be considered.
            Use '*' for matching anything. Default is '*'.
        case_sensitive (bool or None, optional): Default is True. If None, 
            case_sensitive will matches paths using platform-specific casing rules.
            Typically, case-sensitive on POSIX, and case-insensitive on Windows.

    Return:
        list
    """
    dirpath = Path(dirpath)

    if '*' not in string:
        string = '*' + string + '*'

    # on linux and mac, glob is naturally case sensitive
    if (is_linux or is_mac) and case_sensitive == False:
        rule = re.compile(fnmatch.translate(string), re.IGNORECASE)
        temp = [dirpath/name for name in os.listdir(dirpath) if rule.match(name)]
    # on windows, glob is naturally case INsensitive
    elif is_windows and case_sensitive:
        temp = list(dirpath.glob(pattern=string))
        match = re.compile(fnmatch.translate(str(dirpath/string))).match
        temp  = [path for path in temp if match(str(path))]
    else:
        temp = list(dirpath.glob(pattern=string))

    # sort and return
    temp2 = [filepath.name for filepath in temp]
    return [x for _,x in sorted(zip(temp2, temp))]

def str2datetime(string):
    """Converts string "year-month-day hour:minute:second" to datetime.datetime object

    Args:
        string (str): string with the pattern "year-month-day hour:minute:second"

    Returns:
        datetime.datetime object
    """
    return datetime.datetime.strptime(string, '%Y-%m-%d %H:%M:%S')

def str2datetime_2(string):
    """convert string '2022-07-20T21:08:36.921' to datetime.datetime object

    Args:
        string (str): string with the pattern 
            'year-month-dayThour:minute:second.millisecond' 
            (eg. '2022-07-20T21:08:36.921')

    Returns:
        datetime.datetime object
    """
    date, time = string.split('T')
    year, month, day = (int(_) for _ in date.split('-'))
    hour, minute, seconds = time.split(':')

    hour    = int(hour)
    minute  = int(minute)
    seconds = int(round(float(seconds)))

    if seconds >= 60:
        minute  = minute + 1
        seconds = 0
    if minute >= 60:
        hour   = hour + 1
        minute = 0
    return datetime.datetime(year=year, month=month, day=day, hour=hour, minute=minute, second=seconds)

def filename2scan(filename):
    """Convert filename to scan number. The filename must have the format 
    '.../i21-1234.nxs' where 1234 is the scan number.

    Args:
        filename (string): name of the hdf5 file.
    
    Returns:
        int: scan number
    """
    return int(filename.split('-')[1].split('.')[0])
