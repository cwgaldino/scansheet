"""Main module for scansheet. Contains the `autoupdate` function.

Carlos Galdino
"""

# default imports
from pathlib import Path
import numpy as np
import time

# google sheets imports
import gspread
from google.oauth2.service_account import Credentials
from gspread_formatting import cellFormat, color, textFormat
from gspread_formatting import batch_updater, set_column_widths
from gspread.utils import rowcol_to_a1, convert_hex_to_colors_dict, ValidationConditionType

# support functions
from support import read_csv, load_attrs, filelist, filename2scan, PROCESSORS


def autoupdate(folderpath, sheet_url, credentials, default=None, refresh_time=10, verbose=True):
    """Continuously monitor a folder for new HDF5/Nexus files and update a Google
    Spreadsheet with metadata extracted from each scan.

    The function checks the specified folder at regular intervals and appends
    new scan entries to the `scanlist` tab of the spreadsheet.

    Args:
        folderpath (string or Path): path to the folder where the hdf5 files 
            are saved. The function will watch this folder for new files and 
            update the google sheet with the metadata of the new scans.
        sheet_url (string): url of the google sheet to be updated.
        credentials (string or Path): Path to the Google service account JSON credentials file used to
            authenticate and access the spreadsheet.
        default (string or Path): path to the default attributes csv file. This
            is necessary when runing autoupdate for the first time to create 
            the `attributes` tab in the google sheet. Alternatively, you can 
            create the `attributes` tab manually and fill it with the metadata
            you want to get from the hdf5 files. Default is None.
        refresh_time (int, optional): Time in seconds between checks for new scan files. Default is 10.
            A minimum value of 5 seconds is recommended to avoid exceeding
            Google Sheets API rate limits.
        verbose (bool, optional): If True, print messages about the progress of
            the function. Default is True.
    
    Returns:
        None
    """
    # initial definitions
    extension = '.nxs'
    header_color      = list(convert_hex_to_colors_dict('#999999').values())
    alternating_color = list(convert_hex_to_colors_dict('#AFE1AF').values())

    # initial verbose
    if verbose: print("Initializing...")
    
    # connect to google sheets
    if verbose: print("Connecting to Google sheets...")
    scopes       = ['https://www.googleapis.com/auth/spreadsheets']
    credentials_ = Credentials.from_service_account_file(Path(credentials), scopes=scopes)
    client       = gspread.authorize(credentials_)
    sheet_id     = sheet_url.split("/d/")[1].split("/edit")[0]
    sheet        = client.open_by_key(sheet_id)
    worksheets   = sheet.worksheets()
    if verbose: print("Connection sucessful!")
  
    # check if the "attributes" worksheet already exists, if not create it and format it
    if verbose: print("Detecting `attributes` tab...")
    if "attributes" not in [_.title for _ in worksheets]:
        if verbose: print("`attributes` tab not detected. Creating new `attributes`...")

        # check if default attributes file is provided, if not raise error
        if default is None:
            raise ValueError("Default attributes file must be provided to create the `attributes` tab for the first time. Please provide a default attributes csv file or create the `attributes` tab manually and fill it with the metadata you want to get from the hdf5 files.")
        
        # getting default attrs
        _values = read_csv(default)
        values = []
        for name in _values:
            values.append([name] + _values[name])
        nrows  = len(values) + 20 
        ncols  = len(values[0])
        
        # create new worksheet
        sheet.add_worksheet(title="attributes", rows=nrows, cols=ncols)
        attrsws = sheet.worksheet("attributes")

        # set the tab color to red to indicate that the sheet is being updated
        _ = attrsws.update_tab_color("#000000")

        # set header names according to the attributes json file
        attrsws.update(values, f"A1")
        
        with batch_updater(attrsws.spreadsheet) as batch:
            # freeze the first row and column
            batch.set_frozen(attrsws, rows=1, cols=1)

            # format the header row
            fmt = cellFormat(
                backgroundColor=color(*header_color),
                textFormat=textFormat(bold=True),
                # horizontalAlignment='LEFT'
                horizontalAlignment='CENTER'
                )
            batch.format_cell_range(attrsws, '1:1', fmt)

        
        # get header from attributes tab
        header_ = attrsws.row_values(1)
        
        # set widths
        a1 = rowcol_to_a1(1, header_.index('Address')+1)
        widths = [[a1[:-1], 500]]
        set_column_widths(attrsws, widths)
    
        # drop-down menus       
        col = rowcol_to_a1(1, values[0].index('Processing')+1)[:-1]
        attrsws.add_validation(f"{col}2:{col}", condition_type=ValidationConditionType('ONE_OF_LIST'), values=list(PROCESSORS.keys()), strict=True)
        
        # col = rowcol_to_a1(1, values[0].index('Alignment')+1)[:-1]
        # attrsws.add_validation(f"{col}2:{col}", condition_type=ValidationConditionType('ONE_OF_LIST'), values=['LEFT', 'CENTER', 'RIGHT'], strict=True)
    else:
        if verbose: print("Tab 'attributes' found!")
        attrsws = sheet.worksheet("attributes")


    # check if the "scanlist" worksheet already exists, if not create it and format it
    if verbose: print("Detecting `scanlist` tab...")
    if "scanlist" not in [_.title for _ in worksheets]:
        if verbose: print("`scanlist` tab not detected. Creating new `scanlist`...")
        
        # build attributes dict
        _attrsws_values = sheet.worksheet("attributes").get_all_values()
        _attrs_header = _attrsws_values[0]
        _name_idx  = _attrs_header.index('Name')
        _proc_idx  = _attrs_header.index('Processing')
        _addr_idx  = _attrs_header.index('Address')
        _names        = [row[_name_idx] for row in _attrsws_values[1:] if row[_name_idx]]
        _processing   = [row[_proc_idx] for row in _attrsws_values[1:] if row[_proc_idx]]
        _addresses    = [row[_addr_idx] for row in _attrsws_values[1:] if row[_addr_idx]]
        attrsdict = {_: {'Processing': _processing[i], 'Address': _addresses[i]} for i, _ in enumerate(_names) if _ != ''}
        if 'Scan' not in attrsdict:# and 'scan' not in attrsdict:
            raise ValueError('Scan number must be included in the attributes as `Scan`')                     
        
        # defining number of row and columns
        header = ["Scan", "Notes"] + [_ for _ in attrsdict if _ not in ['Scan', 'scan']]
        nrows = 1500
        ncols = len(header) + 1
        
        # create new worksheet
        sheet.add_worksheet(title="scanlist", rows=nrows, cols=ncols)
        ws = sheet.worksheet("scanlist")

        # set the tab color to red to indicate that the sheet is being updated
        _ = ws.update_tab_color("#FF0000")

        # set header names according to the attributes json file
        ws.update([header], f"1:1")
        
        with batch_updater(ws.spreadsheet) as batch:
            # freeze the first row and column
            batch.set_frozen(ws, rows=1, cols=1)

            # format the header row
            fmt = cellFormat(
                backgroundColor=color(*header_color),
                textFormat=textFormat(bold=True),
                horizontalAlignment='LEFT'
                # horizontalAlignment='CENTER'
                )
            batch.format_cell_range(ws, '1:1', fmt)

            # alternating row colors
            fmt = cellFormat()
            for row in range(2, nrows+1):
                if row%2 == 0:
                    fmt.backgroundColor = color(*alternating_color)
                    batch.format_cell_range(ws, f"{row}:{row}", fmt)
                else:
                    fmt.backgroundColor = color(1, 1, 1)
                    batch.format_cell_range(ws, f"{row}:{row}", fmt)

            # set alignments
            for name in attrsdict: 
                fmt = cellFormat(horizontalAlignment='LEFT')
                col = header.index(name)
                a1 = rowcol_to_a1(2, col+1) 
                batch.format_cell_range(ws, f'{a1}:{a1[:-1]}', fmt)
            
            # set widths
            widths = []
            for name in attrsdict:
                col = header.index(name)
                a1 = rowcol_to_a1(2, col+1) 
                widths.append((f'{a1[:-1]}', 150))
            set_column_widths(ws, widths)

        # update the tab color to green to indicate that the sheet is ready
        _ = ws.update_tab_color("#04FF00")
        if verbose: print("New spreadsheet created succefuly!")
    else:
        if verbose: print("Tab 'scanlist' found!")
        ws = sheet.worksheet("scanlist")


    # watch folder and update sheet
    starttime = time.monotonic()

    folderpath = Path(folderpath)
    last_scan_from_sheets = None
    if verbose: print("Watching for new scans...")
    while True:
        try:
            # get header from scanlist
            scanlist_header = ws.row_values(1)

            # build attributes dict
            _attrsws_values = attrsws.get_all_values()
            _attrs_header = _attrsws_values[0]
            _name_idx = _attrs_header.index('Name')
            _proc_idx = _attrs_header.index('Processing')
            _addr_idx = _attrs_header.index('Address')
            _names        = [row[_name_idx] for row in _attrsws_values[1:] if row[_name_idx]]
            _processing   = [row[_proc_idx] for row in _attrsws_values[1:] if row[_proc_idx]]
            _addresses    = [row[_addr_idx] for row in _attrsws_values[1:] if row[_addr_idx]]
            attrsdict = {_: {'Processing': _processing[i], 'Address': _addresses[i]} for i, _ in enumerate(_names) if _ != ''}
            
            # if scanlist header is different from names defined in the attributes tab, append names to scanlist header
            names_not_in_header = [name for name in attrsdict if name not in scanlist_header]
            if len(names_not_in_header) > 0:
                if verbose: print("New attributes detected, updating google sheet...")

                # set the tab color to red to indicate that the sheet is being updated
                _ = ws.update_tab_color("#FF0000")

                temp_attrsdict = {name: attrsdict[name] for name in names_not_in_header}
                temp_attrs = [_ for _ in temp_attrsdict]

                # get scan sequence from sheet
                scan_column = ws.row_values(1).index('Scan') + 1
                scan_sequence = [_ for _ in ws.col_values(scan_column)[1:]]

                # get last column
                col_letter = rowcol_to_a1(1, len(scanlist_header)+1)[:-1]
                
                row = 2
                temp_values = [temp_attrs, ]
                for _scan in scan_sequence:
                    if _scan.isdigit():
                        try:
                            attrs_ = load_attrs(folderpath/f'i21-{_scan}.nxs', temp_attrsdict, verbose=False)
                        except OSError:
                            break
                        except:
                            if verbose: print(f"Error updating attributes for scan {_scan}. Skipping this scan...")
                            continue
                        temp_values.append([attrs_[name] if name in attrs_ else '' for name in temp_attrs])
                    else:
                        temp_values.append(['' for _ in temp_attrs])
                    row += 1     
                # add columns and update values
                ws.add_cols(len(temp_attrs))          
                _ = ws.update(temp_values, f'{col_letter}1')

                # update the tab color to green to indicate that the sheet is ready
                _ = ws.update_tab_color("#04FF00")
                if verbose: print("Watching for new scans...")

            # get last scan number from data directory    
            fl = filelist(folderpath, string=f'*{extension}')
            scan_numbers_from_directory = np.sort([filename2scan(_.name) for _ in fl])
            if len(scan_numbers_from_directory) == 0:
                last_scan_from_directory = 0
            else:
                last_scan_from_directory = max(scan_numbers_from_directory)

            # get last scan number from google sheet
            if last_scan_from_sheets is None:
                scan_column = scanlist_header.index('Scan') + 1
                scan_numbers_from_sheets = [int(_) for _ in ws.col_values(scan_column)[1:] if _.isdigit()]
                last_scan_from_sheets    = max(scan_numbers_from_sheets) if scan_numbers_from_sheets else 0

            # check if there are new scans in the directory that are not in the google sheet
            # if so update the google sheet with the new scans
            if last_scan_from_directory > last_scan_from_sheets:
                # if verbose: print("New scan detected, updating google sheet...")

                # set the tab color to red to indicate that the sheet is being updated
                _ = ws.update_tab_color("#FF0000")

                # get header from scanlist
                scanlist_header = ws.row_values(1)

                # data to be updated
                values = []
                for scan_index in np.where(scan_numbers_from_directory > last_scan_from_sheets)[0]:
                    scan_tentative = scan_numbers_from_directory[scan_index]
                    try:
                        attrs_ = load_attrs(folderpath/f'i21-{scan_tentative}.nxs', attrsdict, verbose=False)
                        # scan = scan_tentative  # only save scan number if can read the file
                    except OSError:
                        # _ = ws.update_tab_color("#04FF00")  # update the tab color to green to indicate that the sheet is ready
                        # last_scan_from_directory = scan  # Last scan from directory could not be loaded, get last loaded scan number
                        break
                    except Exception as e:
                        if verbose: print(e)
                        if verbose: print(f"Error loading attributes for scan {scan_tentative}. Skipping this scan...")
                        if verbose: print("Watching for new scans...")
                        continue
                    values.append([attrs_[name] if name in attrs_ else '' for name in scanlist_header])

                # if scans were loaded successfully, update the sheet
                if len(values) > 0:
                    try:
                        # update the google sheet with the new data
                        row = ws.find(str(last_scan_from_sheets)).row + 1 if last_scan_from_sheets != 0 else 2  # erases anything below the last scan

                        # add more rows if necessary
                        row_count = ws.row_count
                        # return values  # for testing only
                        if row + len(values) > row_count - 20:
                            if verbose: print("Adding more rows to 'scanlist'...")
                            nrows2add = int(len(values)+50)
                            ws.add_rows(nrows2add)
                            with batch_updater(ws.spreadsheet) as batch:
                                # alternating row colors
                                fmt = cellFormat()
                                for row_ in range(row_count, row_count+nrows2add+1):
                                    if row_%2 == 0:
                                        fmt.backgroundColor = color(*alternating_color)
                                        batch.format_cell_range(ws, f"{row_}:{row_}", fmt)
                                    else:
                                        fmt.backgroundColor = color(1, 1, 1)
                                        batch.format_cell_range(ws, f"{row_}:{row_}", fmt)
                        
                        # update row values
                        _ = ws.update(values, f'A{row}')

                        # update last scan from sheets
                        scan_column = ws.row_values(1).index('Scan') + 1
                        scan_numbers_from_sheets = [int(_) for _ in ws.col_values(scan_column)[1:] if _.isdigit()]
                        last_scan_from_sheets    = max(scan_numbers_from_sheets) if scan_numbers_from_sheets else 0
                    except Exception as e:
                        if verbose: print(e)
                        if verbose: print("Error updating google sheet. Retrying in 10 seconds...")
                        time.sleep(10)
                        if verbose: print("Watching for new scans...")
                # update the tab color to green to indicate that the sheet is ready
                _ = ws.update_tab_color("#04FF00")
        except gspread.exceptions.APIError as e:
            # _ = ws.update_tab_color("#000000")
            if verbose:
                print(f"Google API error: {e}")
                print("Retrying in 30 seconds...")
            time.sleep(30)
            continue
        except Exception as e:
            # _ = ws.update_tab_color("#000000")
            if verbose:
                print(f"Unexpected error: {e}")
                print("Retrying in 30 seconds...")
            time.sleep(30)
            continue

        # sleep
        time.sleep(float(refresh_time) - ((time.monotonic() - starttime) % float(refresh_time)))
    return

