# scansheet

Python script that automatically updates a **Google Spreadsheet** with scan 
metadata extracted from experimental data files.

---

## Features

- Monitors a folder for new scan files
- Reads metadata from HDF5 files
- Automatically updates a Google Sheet
- Customizable metadata definitions via CSV


---

## Required dependencies

```bash
pip install h5py numpy
pip install --upgrade google-api-python-client google-auth-httplib2 google-auth-oauthlib gspread
pip install gspread-formatting
```


## Usage TLDR

```python
autoupdate(
    folderpath="<path/to/hdf5/datafiles>",
    default="attributes.csv",
    sheet_url='https://docs.google.com/spreadsheets/d/1IAwG-fake-url-nA2vE/edit?gid=0#gid=0',
    credentials="credentials.json",
    refresh_time=10,
    verbose=True
)
```

| Argument | Description |
|--------|------------|
| `folderpath` | Folder path where hdf5 files are stored |
| `default` | CSV defining metadata fields |
| `sheet_url` | Google Sheet URL |
| `credentials_filepath` | File path to service account JSON file [Link Text](#sample-section)|
| `refresh_time` | Time (seconds) between checks (default: 10 s) |
| `verbose` | if True, prints runtime information |

---

# Usage (detailed)

1. Make sure you have an active **Google service account**, the email address 
of the service account (this is not a personal email. The service account email
it represents your application or script. You must share your Google Sheet 
with this email address). You also need the credentials of this service aacount
in a json file. [See below](#tips-on-how-to-setup-a-new-google-service-account-2026)

2. Create a new empty Google sheet and share it with the service account email.

3. Start a python console and run the `autoupdate()` function. Make sure to have 
all the dependencies installed. The autoupdate requires the 

    - The autoupdate() function will check `folderpath` for new scans (files) 
every `refresh_time` seconds.

When runing autoupdate on an empty sheet, it will create a tab called `attributes`.
This tab is created based on a csv file. Alternatively, you can create the `attributes` 
tab manually and fill it with the metadata you want to get from the hdf5 files. 
The csv file must be comma separated and it accepts empty lines and comment lines
which must be flaged with a starting `#`. The first line of the csv file must be
a header with the following entries: `Name`, `Processing`, `Address`. See the 
[example/default.csv](example/default.csv) for an example.

> [!NOTE]
> Names of metadata entris must be unique. Otherwise, only the last one 
> defined is going to be used.

> [!WARNING] 
> hdf5 filenames must contain the scan number. The function 
> support/filename2scan() must be able to return an integer (scan number)
> from the filename. Currently, filename2scan() expects the filenames to be like, `prefix-1234.nxs` 
> where 1234 is the scan number. This function must be adapted to the 
<!-- [!IMPORTANT]
[!NOTE] -->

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



## DEFAULT ATTRIBUTES FILE 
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



## Tips on how to setup a new Google service account (2026)
Reference: https://www.youtube.com/watch?v=zCEJurLGFRk

1. Create a new GOOGLE CLOUD PROJECT
    - Go to Google Cloud Console https://cloud.google.com/ and click on "Console" on the top left corner (make sure to be logged in with a google account)
    - Type in the search bar "new project" and click on "Create a project"
    - Call this new project "ScanMetadataSync" or whatever.
    - Set as "No organisation" or whatever.
    - Click on create. 
    - After the project is created, click on the project picker and select the project. 

2. Enable APIs and Services
    - Go to menu -> APIs and services -> Enable APIs and services
    - Click on "+ Enable APIs and services"
    - On the search bar look for "Sheets" and select "Google Sheets API"
    - Click on "Enable"

3. Generate a service account
    - After Enabling the API, the Google Sheets API page will give you the option to see the Credentials and to create new credentials. 
    - Click on "Create credentials"
    - The "Select an API" field should be: "Google Sheets API"
    - The "What data will you be accessing?" should be "Application data"
    - Click on "Next"
    - Type a "Service account name", which can be "python-api" or whatever.
    - Click on "Create and continue"
    - Select the role as "Editor" and click on "Continue"
    - Finally, click on "Done"

4. Copy the service account email
    - Go to "Credentials" on the Google Sheets API page 
    - Copy the email associated with the service account name, eg. python-api@scanmetadatasync.iam.gserviceaccount.com

5. Download the credentials
    - Still on the "Credentials" tab of the Google Sheets API page 
    - Click on the "python-api" email account and go to "Keys"
    - Click on "Add key" -> "Create new key" and select JSON and click on "Create"
    - Download the JSON file.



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








