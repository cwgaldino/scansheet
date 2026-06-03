```
                               __              __ 
   ______________ _____  _____/ /_  ___  ___  / /_
  / ___/ ___/ __ `/ __ \/ ___/ __ \/ _ \/ _ \/ __/
 (__  ) /__/ /_/ / / / (__  ) / / /  __/  __/ /_  
/____/\___/\__,_/_/ /_/____/_/ /_/\___/\___/\__/
by Carlos Galdino
Version 2026-05-18
```

Python script that automatically updates a **Google Spreadsheet** with scan 
metadata extracted from experimental data files.

---

## Features

- Monitors a folder for new scan files
- Reads metadata from HDF5 files
- Automatically updates a Google Sheet
- Customizable metadata definitions via CSV


---

## Installation

Install the required dependencies:

```bash
pip install h5py numpy
pip install --upgrade google-api-python-client google-auth-httplib2 google-auth-oauthlib gspread
pip install gspread-formatting
```


## Usage

```python
autoupdate(
    folderpath="path/to/data",
    attributes_filepath="attributes.csv",
    sheet_url="https://docs.google.com/...",
    credentials_filepath="credentials.json",
    refresh_time=10,
    verbose=True
)
```

| Argument | Description |
|--------|------------|
| `folderpath` | Path where scan data is stored |
| `attributes_filepath` | CSV defining metadata fields |
| `sheet_url` | Google Sheet URL |
| `credentials_filepath` | Path to service account JSON file |
| `refresh_time` | Time (seconds) between checks (default: 10) |
| `verbose` | Print runtime information |

---

===============================================================================
============================== REQUIRED ARGUMENTS =============================
===============================================================================
The autoupdate() requires the following arguments:

folderpath: 
    must point to the folder path where the data is being saved
    
attributes_filepath: 
    must point to the csv file defining the names and addresses of the metadata 
    entries to import. See Instructions down below.
    
sheet_url: 
    is the sheet url. Remenber to share this Google sheet with the service 
    account. See Instructions down below.
    
credentials_filepath: 
    must point to the credential json file downloaded from the Google service 
    account. See Instructions down below.
    
refresh_time: 
    checks for new files every x seconds, where x in the value set here.
    Default is 10 s.
   
verbose:
    If True, information about the processes are printed while the script is 
    running.
    
===============================================================================
============================= AUTOUPDATE FUNCTION =============================
===============================================================================    
The autoupdate() function will check `folderpath` for new scans (files) 
every x seconds (where x is defined by the variable `refresh_time`).

The autoupdate() function expectes that the spreadsheet have three sheets:
1) Instructions
2) Attributes
3) Scanlist
If autoupdate() does not find these sheet, it creates them.

If the sheet "scanlist" already exists, autoupdate() expects that the first
row is a header with names defined in the "attributes" tab. The function also 
expects that the first column is named "scan" or "Scan". If "scanlist" does not
follow this format, autoupdate() will raise an error. In this case, it is 
better to delete "scanlist" and let autoupdate() create a new one and populate 
it from scratch.
 
The names in the header must match exactly with the names in the "attributes"
tab.

Columns and rows can be added, reorganized, and deleted. However, the column 
named "scan" (or "Scan") cannot be deleted and must be the first column.

The autoupdate() function modifies the rows below the last written row (row 
with data from a scan). Therefore, annotations done mannually "below" the last
row with scan data may eventually be overwritten by the script. It is 
recomended that annotations are done in rows that are above the last scan.



===============================================================================
=========================== DEFAULT ATTRIBUTES FILE ===========================
===============================================================================
The default attributes file must be saved in a csv format. 

The csv file must be comma separated.

The first line must be a header. The header must contain the entries
"Name", "Processing", "Alignment", "Width", and "Address".

The column "Processing" dictates the type of processing
the metadata will receive, the options are:

raw:      no processing at all 
string:   get metadata as string
integer:  get metadata as integer
float:    get metadata as floating number
round<n>: get metadata as floating number and round to <n> decimal points
datetime: get metadata as datetime object and transforms it into a string
bool:     get metadata as True or False

These processing types can be modified in the function load_attrs(). New
Processing types can also be added. 

Under each processing type, one can define a metadata to be imported by 
defining a name for this entry and giving its address inside the nexus files.

The column "Name" will be used to define the header of the spreadsheet.

Names must be unique.

See eample file down below:

------ File starts after this line ------
Name,Processing,Alignment,Width,Address
Scan,integer,CENTER,100,entry/diamond_scan/entry_identifier

Script name,string,LEFT,100,entry/current_script_name
Command,string,LEFT,100,entry/diamond_scan/scan_command
User FEDID,string,CENTER,100,entry/user01/facility_user_id
Username,string,CENTER,100,entry/user01/name
Beamline,string,CENTER,100,entry/instrument/beamline
Pol,string,CENTER,100,entry/instrument/id/polarisation

Sample x,float,CENTER,100,entry/instrument/manipulator/x
Sample y,float,CENTER,100,entry/instrument/manipulator/y
Sample z,float,CENTER,100,entry/instrument/manipulator/z
specgamma,float,CENTER,100,entry/instrument/spectrometer/specgamma
spech,float,CENTER,100,entry/instrument/spectrometer/spech
i0,float,CENTER,100,entry/m4c1/m4c1
i0 gain,float,CENTER,100,entry/m4c1_gain/gain

E,round2,CENTER,100,entry/sample/beam/incident_energy
Exit slit,round2,CENTER,100,entry/instrument/s5/v1_gap

T,round2,CENTER,100,entry/instrument/lakeshore336/sample
T setpoint,round2,CENTER,100,entry/instrument/lakeshore336/demand

tth,round2,CENTER,100,entry/instrument/spectrometer/armtth
chi,round2,CENTER,100,entry/instrument/manipulator/chi
phi,round2,CENTER,100,entry/instrument/manipulator/phi
th,round2,CENTER,100,entry/instrument/manipulator/th

Start time,datetime,CENTER,150,entry/start_time
End time,datetime,CENTER,150,entry/end_time
Finished,bool,CENTER,100,entry/diamond_scan/scan_finished
Exposure time (andor),andor_count_time,CENTER,150,entry/instrument/andor/count_time
Checkbeam (andor),andor_checkbeam,CENTER,150,entry/andor/checkbeam
------ File ends before this line ------





===============================================================================
========== Instructions on how to setup a new Google service account ==========
===============================================================================
Reference: https://www.youtube.com/watch?v=zCEJurLGFRk

1) CREATE A NEW GOOGLE CLOUD PROJECT
    1a) Create a new project
    Go to Google Cloud Console https://cloud.google.com/ and click on "Console" on 
    the top left corner (make sure to be logged in with a google account)
    Type in the search bar "new project" and click on "Create a project"
    We can call this new project "ScanMetadataSync" or whatever. 
    Set as "No organisation" or whatever.
    Click on create. 
    After the project is created, click on the project picker and select the project. 

    1b) Enable APIs and Services
    Go to menu -> APIs and services -> Enable APIs and services
    Click on "+ Enable APIs and services"
    On the search bar look for "Sheets" and select "Google Sheets API"
    Click on "Enable"

    1c) Generate a service account
    After Enabling the API, the Google Sheets API page will give you the
    option to see the Credentials and to create new credentials. Click on 
    "Create credentials"
    The "Select an API" field should be: "Google Sheets API"
    The "What data will you be accessing?" should be "Application data"
    Click on "Next"
    Type a "Service account name", which can be "python-api" or whatever.
    Click on "Create and continue"
    Select the role as "Editor" and click on "Continue"
    Finally, click on "Done"

    1d) Copy the service account email
    Go to "Credentials" on the Google Sheets API page 
    and copy the email associated with the service account name. In this case
    python-api@scanmetadatasync.iam.gserviceaccount.com
    This will be used later.

    1e) Download the credentials
    Still on the "Credentials" tab of the Google Sheets API page 
    Click on the "python-api" email account and go to "Keys"
    Click on "Add key" -> "Create new key" and select JSON and click on "Create"
    Download the JSON file.

2) GRANT ACESS TO SHEETS
    2a) create a new sheets document
    2b) share this document with the service account using the email we saved
    from step (1d). Give it "Editor" privilegies. 

3) INSTALL REQUIRED PYTHON PACKAGES
    On your python enviroment install the following packages

    pip install --upgrade google-api-python-client google-auth-httplib2 google-auth-oauthlib gspread

    and also gspread-formatting for easy formatting (not required)

    pip install gspread-formatting

4) RUN THIS SCRIPT
    Start python and run this script. Note that to connect to the spreadsheet
    one needs to use the following piece of code

    scopes       = ['https://www.googleapis.com/auth/spreadsheets']
    credentials_ = Credentials.from_service_account_file(<Path-to_credentials.json>, scopes=scopes)
    client       = gspread.authorize(credentials_)
    sheet_id     = <spreadsheet.link.html>.split("/d/")[1].split("/edit")[0]

    Sheet id is everything between "/d" and "/edit" in the sheets url.




---

## License

MIT License

Copyright (c) 2026 galdino

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.








