"""Minimal example of using scansheet to update a google sheet with scan metadata."""

import sys
sys.path.append('<path-to-scansheet>')
from scansheet import autoupdate

folderpath  = '<path-to-scansheet>/examples/dummy'
attributes  = '<path-to-scansheet>/examples/default.csv'
sheet_url   = 'https://docs.google.com/spreadsheets/d/1IAwG-fake-url-nA2vE/edit?gid=0#gid=0'
credentials = '<path-to-credentials-file>/credentials.json'

autoupdate(folderpath, sheet_url, credentials, default=attributes, refresh_time=10, verbose=True)