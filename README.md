# scansheet

Python tool that automatically updates a **Google Spreadsheet** with scan metadata extracted from experimental HDF5/Nexus data files.

---

## Features

- Monitors a folder for new scan files
- Extracts metadata from HDF5/Nexus files
- Automatically updates a Google Sheet
- Fully configurable metadata via CSV
- Resumes automatically (no duplicate scans)
- Extensible processing system


---

## Required dependencies

```bash
pip install h5py numpy
pip install --upgrade google-api-python-client google-auth-httplib2 google-auth-oauthlib gspread
pip install gspread-formatting
```


## Quick Start

```python
from scansheet import autoupdate

autoupdate(
    folderpath="path/to/hdf5/datafiles",
    sheet_url="https://docs.google.com/spreadsheets/d/1IAwG-fake-url-nA2vE/edit?gid=0#gid=0",
    credentials="credentials.json",
    default="attributes.csv",
    refresh_time=10,
    verbose=True
)
```

| Argument | Description |
|----------|-------------|
| `folderpath` | Path to folder containing hdf5 files |
| `sheet_url` | Google Sheet URL |
| `credentials` | Path to service account JSON file |
| `default` | Path to CSV defining metadata attributes |
| `refresh_time` | Time in seconds between checks (default: 10) |
| `verbose` | If `True`, prints runtime information |


---


# Usage and comments

1. Make sure you have an active **Google service account**.  
   You will need:
   - The **service account email address**  
   - The **JSON credentials file**

   The service account email is **not a personal email** — it represents your application or script.  You must share your Google Sheet with this email address. [See below some tips on how to setup a service account](#tips-on-how-to-setup-a-new-google-service-account-2026)

---

2. Create a new empty Google Sheet and share it with the service account email.

---

3. Start a Python session and run the `autoupdate()` function. See [Quick start](#quick-start) and [examples](examples/). Make sure all dependencies are installed.

---

### attributes tab

When running `autoupdate()` on an empty sheet, it will create a tab called `attributes`. 
This tab is generated from a CSV file. Use the `default` argument to specify the path to this file. 
This CSV is only used when the `attributes` tab needs to be created from scratch. 

Alternatively, you can manually create the `attributes` tab and define which metadata should be extracted from the HDF5 files. 

The `attributes` tab must contain a header with the following entries: `Name`, `Processing`, `Address`.

- `Name` defines the name that will appear as a column header in the `scanlist` sheet. It can contain spaces.
- `Processing` defines how the metadata is interpreted and processed after being read from the HDF5 file (e.g. `string`, `int`, `float`, `round2`).
- `Address` defines the path to the metadata entry within the HDF5/Nexus file.

> [!NOTE]
> Each row defines a metadata field to be extracted. Names must be unique; 
> otherwise, only the last occurrence will be used.
``


### default attributes csv file

- Must be comma-separated
- Can include empty lines
- Can include comments starting with `#`
- The first line must be the header: `Name`, `Processing`, `Address`
- See [example/default.csv](example/default.csv) for a reference.

### Processing types

The processing types are defined in the [support.py](support.py). They determine how metadata values are interpreted. 

For example:
- `int`: converts to integer (`int(f[address][()])`)
- `float`: converts to float
- `round2`: rounds to 2 decimal places

Please, refer to the variable `PROCESSORS` in [support.py](support.py) for all
avaible proessing types. This should be very flexible and can be addapted to 
different needs.


---

### scanlist tab

If the `scanlist` tab does not exist, it will also be created automatically.  
The header will contain all entries from the `Name` column in the `attributes` tab.

The `autoupdate()` function checks `folderpath` for new scan files every
`refresh_time` seconds.

> [!WARNING]
> HDF5 filenames must contain a scan number.
>  
> The function `filename2scan()` must be able to extract an integer from the filename.
>  
> By default, filenames are expected to follow:
> ```
> prefix-1234.nxs
> ```
> where `1234` is the scan number.  
> You may need to adapt this function for your needs.

If the `scanlist` sheet already exists:

- The first row must be a header matching the `attributes` tab
- A column named **`Scan`** (capital `S`) must exist

If these conditions are not met, the script will raise an error.

Recommended: when in doubt, delete the the `scanlist` tab and let the script recreate it.

---

The header names (attribute names) must match exactly the names in the `attributes` tab.

You may:
- Add, remove, or reorder columns and rows

You must not:
- Delete the `Scan` column, otherwise the script will raise an error.

> [!IMPORTANT]
> The script only modifies rows below the last recorded scan.  
> Existing data above this point is always preserved.

### Updating behaviour

When new scan files are found in folderpath, it reads the new hdf5 files and get the value of all entries defined in the `attributes` tab and populates the `scanlist` tab.

--- 

If new entries are added to the `attributes` tab:

- New columns are appended to `scanlist`
- Data is populated retroactively

> [!WARNING]
> Adding new attributes may overwrite annotations placed after the last column.

---

The script can be stopped and restarted at any time. It will automatically resume from where it left off by reading the spreadsheet and identifying the last processed scan.


## Customisation and Configuration

The behaviour of the script can be adapted to different setups.  
The following components are the most likely to require modification for specific applications:

- Modify the function `filename2scan()` to match your file naming convention and correctly extract scan numbers.

- Adjust the `PROCESSORS` dictionary in [`support.py`](support.py) to control how metadata values are processed (e.g. adding new types or modifying existing ones).

- Update the initial definitions at the beginning of the `autoupdate()` function to match your needs, such as file extension and spreadsheet formatting:

```python
extension = '.nxs'
header_color      = list(convert_hex_to_colors_dict('#999999').values())
alternating_color = list(convert_hex_to_colors_dict('#AFE1AF').values())
```




## Known Errors and Limitations

> [!WARNING]
> The following issues may occur during normal operation.

### Google API errors

- The Google Sheets API may occasionally return errors such as:

```
APIError: APIError: [503]: The service is currently unavailable.
```

- These errors are temporary and caused by Google server-side issues.
- Recommendation: Restart the script or retry after a short delay. 


## Future Improvements

- Implement automatic retry logic to handle transient Google API errors (e.g. 503 responses).
- Improve verbosity control by updating existing entries instead of creating new lines.




## Tips on how to setup a new Google service account (2026)
Reference: https://www.youtube.com/watch?v=zCEJurLGFRk

> [!WARNING]
> This guide is provided for reference only and may become outdated.  
> Always follow the latest official instructions from Google.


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








