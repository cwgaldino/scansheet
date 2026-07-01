"""Main module for watcher

Carlos Galdino

Diamond public PVS
CS-CS-MSTAT-01:TIME
SR-CS-FILL-01:ENDTIMESTR
CS-CS-MSTAT-01:MODE        Storage ring mode
SR-DI-DCCT-01:SIGNAL       Storage ring current (mA)
SR-DI-DCCT-01:LIFETIME     Storage ring lifetime
CS-CS-MSTAT-01:FBSTAT      Storage ring Feedback Status
CS-CS-MSTAT-01:FILLPATNAM  Storage ring fill pattern (bunches)
CS-CS-MSTAT-01:TOPUPSTATE  Storage ring Top-up status
CS-CS-MSTAT-01:OPS         Operator
CS-CS-MSTAT-01:COORDS      Coordinator
CS-CS-MSTAT-01:MESS01      Message 1
CS-CS-MSTAT-01:MESS02      Message 2
"""

# default imports
from pathlib import Path
import datetime
import asyncio

# google sheets imports
try:
    import gspread
    from google.oauth2.service_account import Credentials
    from gspread_formatting import cellFormat, color, textFormat
    from gspread_formatting import batch_updater, set_column_widths
    from gspread.utils import rowcol_to_a1, convert_hex_to_colors_dict, ValidationConditionType
except:
    pass

# support functions
from support import get_ring_current, get_last_scan_from_directory, get_last_scan_from_spreadsheet, trigger_browser_alarm


async def start_watcher(minutes_of_inactivity_alarm_threshold, sheet_url=None, credentials=None, folderpath=None, 
                        seconds_between_checks=10, number_of_check_fails_before_raising_alarm=10,
                        minutes_between_checks_after_beam_drop=10, number_of_beam_check_fails_before_raising_alarm=10, beam_current_considered_beam_down=100, beam_current_considered_beam_back=299,
                        alarm_duration_seconds=20, alarm_frequency_hz=880, alarm_pulse_rate_hz=4, verbose=True):
    """Main asynchronous loop monitoring issue with data coolection.

    The code is fine, but I need to double check this docstring...

    This function monitors experimental progression by checking for incrementing file indices 
    using one of two tracking configurations:
      1. Local/Network Filesystem Mode: Monitored if `folderpath` is supplied.
      2. Cloud Google Sheets Mode: Executed if `folderpath` is None (requires `sheet_url` 
         and a service account `credentials` file path).

    If experimental progression stalls longer than the configured threshold, the watcher 
    verifies the Diamond Light Source storage ring current to suppress alerts during routine 
    beam-drops or injection windows. If the beam recovers or stalls occur due to independent 
    experimental faults, a browser-rendered audio alarm triggers and terminates the monitor loop.

    Args:
        minutes_of_inactivity_alarm_threshold (int or float): Grace period limit before an 
            inactive data stream flags a stall error.
        sheet_url (str, optional): Fully qualified web URL pointing to the shared target 
            Google Spreadsheet. Ignored if `folderpath` is defined. Defaults to None.
        credentials (str or Path, optional): Filepath pointing to the private Service Account 
            `.json` key file used to authorize Google API scopes. Defaults to None.
        folderpath (str or Path, optional): Absolute operating directory path housing incoming 
            raw experiment `.nxs` file structures. Setting this forces directory tracking mode.
            Defaults to None.
        seconds_between_checks (int): Time interval delay in seconds between consecutive data-flow 
            validations under normal operating conditions. Defaults to 10.
        number_of_check_fails_before_raising_alarm (int): Maximum consecutive structural script exception 
            failures (e.g. general code runtime errors) tolerated before escalating. Defaults to 10.
        minutes_between_checks_after_beam_drop (int or float): Sleep hold delay window in minutes 
            between consecutive EPICS WebSocket current verifications during beam-down cycles. Defaults to 10.
        number_of_beam_check_fails_before_raising_alarm (int): Maximum consecutive network or WebSocket 
            timeout response drops tolerated while trying to query live machine variables before alerting. Defaults to 10.
        beam_current_considered_beam_down (int or float): Lower machine current threshold boundary (mA) 
            under which an idle script enters an alarm-suppressed beam-drop waiting mode. Defaults to 100.
        beam_current_considered_beam_back (int or float): Upper target machine current boundary (mA) 
            representing successful beam injection/recovery to clear holding patterns. Defaults to 299.
        alarm_duration_seconds (int or float): Output playback timeline length in seconds 
            passed down to the IPython browser audio siren when an alert is fired. Defaults to 20.
        alarm_frequency_hz (int): Base audio pitch tone frequency in Hz used to construct 
            the core alert audio canvas. Defaults to 880.
        alarm_pulse_rate_hz (int or float): Temporal envelope gating modulation speed frequency 
            acting as an on/off volume trigger to create distinct clock-like beep signatures. Defaults to 4.
        verbose (bool): Toggles descriptive state logging output directly into the standard 
            Python runtime or Jupyter cell console. Defaults to True.

    Returns:
        None
    """
    # initial definitions
    extension = '.nxs'

    # initial verbose
    if verbose: print("Initializing...")
    
    # connect to google sheets
    if folderpath is None:
        if verbose: print("Connecting to Google sheets...")
        scopes       = ['https://www.googleapis.com/auth/spreadsheets']
        credentials_ = Credentials.from_service_account_file(Path(credentials), scopes=scopes)
        client       = gspread.authorize(credentials_)
        sheet_id     = sheet_url.split("/d/")[1].split("/edit")[0]
        sheet        = client.open_by_key(sheet_id)
        worksheets   = sheet.worksheets()
        if verbose: print("Connection sucessful!")

        if verbose: print("Detecting `scanlist` tab...")
        if "scanlist" not in [_.title for _ in worksheets]:
            raise ValueError('`scanlist` tab not found.')
        else:
            ws = sheet.worksheet("scanlist")
            if verbose: print("`scanlist` tab found!")
   
    # watcher initialization
    if folderpath is None:
        if verbose: print(f"Watcher initialized. Monitoring spreadsheet: {sheet_id}")
    else:
        if verbose: print(f"Watcher initialized. Monitoring directory: {folderpath}")
    if verbose: print(f"Alarm threshold set to {minutes_of_inactivity_alarm_threshold} minutes of inactivity.")
    
    # Establish initial baseline
    if folderpath is None:
        old_scan = get_last_scan_from_spreadsheet(ws=ws, scan_column=1)
    else:
        old_scan = get_last_scan_from_directory(folderpath=folderpath, extension=extension)
    last_scan_time = datetime.datetime.now()
    if verbose: print(f"[{last_scan_time.strftime('%H:%M:%S')}] Status OK. Initial scan: #{old_scan}")
    
    check_fails = 0
    check_beam_fails = 0
    while True:
        try:
            now = datetime.datetime.now()
            now_string = now.strftime('%H:%M:%S')
            
            # Check for beam drops
            beam_current = await get_ring_current()
            if beam_current is not None:
                check_beam_fails = 0
                if beam_current < beam_current_considered_beam_down:
                    # beam_was_down = True
                    if verbose: print(f"[{now_string}] Beam seems to be down ({beam_current} mA).")
                    if verbose: print(f'Checking beam every {minutes_between_checks_after_beam_drop} minutes.')

                    while beam_current < beam_current_considered_beam_back:
                        await asyncio.sleep(minutes_between_checks_after_beam_drop*60)
                        now = datetime.datetime.now()
                        now_string = now.strftime('%H:%M:%S')
                        
                        beam_current = await get_ring_current()
                        if beam_current is None:
                            check_beam_fails += 1
                            if check_beam_fails >= number_of_beam_check_fails_before_raising_alarm:
                                if verbose: print(f'[{now_string}] Failed to check beam current for {check_beam_fails} times.')
                                if verbose: print('Triggering alarm...')
                                trigger_browser_alarm(duration_seconds=alarm_duration_seconds, frequency_hz=alarm_frequency_hz, pulse_rate_hz=alarm_pulse_rate_hz)
                                break
                        else:
                            check_beam_fails = 0
                            if verbose: print(f"[{now_string}] Beam seems to still be down ({beam_current} mA).")
                            
                    # Once this loop breaks, the beam has recovered!
                    now = datetime.datetime.now()
                    now_string = now.strftime('%H:%M:%S')
                    if verbose: print(f"[{now_string}] BEAM seems to be back! Triggering alarm...")
                    trigger_browser_alarm(duration_seconds=alarm_duration_seconds, frequency_hz=alarm_frequency_hz, pulse_rate_hz=alarm_pulse_rate_hz)
                    break
            else:
                if check_beam_fails >= number_of_beam_check_fails_before_raising_alarm:
                    if verbose: print(f'[{now_string}] Failed to check beam current for {check_beam_fails} times.')
                    if verbose: print('Triggering alarm...')
                    trigger_browser_alarm(duration_seconds=alarm_duration_seconds, frequency_hz=alarm_frequency_hz, pulse_rate_hz=alarm_pulse_rate_hz)
                    break
                else:
                    check_beam_fails += 1
                    if verbose: print(f'[{now_string}] Failed to check beam current.')
                    if verbose: print(f'Number of beam chack fails = {check_beam_fails}')


            # if beam is fine, check for new scans
            # Condition 1: Everything is fine (New scan detected)
            if folderpath is None:
                current_scan = get_last_scan_from_spreadsheet(ws=ws, scan_column=1)
            else:
                current_scan = get_last_scan_from_directory(folderpath=folderpath, extension=extension)
            if current_scan > old_scan:
                old_scan = current_scan
                last_scan_time = now
                if verbose: print(f"[{now_string}] Status OK. Latest scan detected: #{current_scan}")
                await asyncio.sleep(seconds_between_checks)
                check_fails = 0
                continue

            # Condition 2: No new scan detected. Evaluate the elapsed idle time.
            minutes_idle = (now - last_scan_time).total_seconds() / 60
            if minutes_idle >= minutes_of_inactivity_alarm_threshold:
                if verbose: print(f"[{now_string}] Data stall detected! Idle for {minutes_idle:.1f} minutes.")
                if verbose: print('Triggering alarm...')
                trigger_browser_alarm(duration_seconds=alarm_duration_seconds, frequency_hz=alarm_frequency_hz, pulse_rate_hz=alarm_pulse_rate_hz)
                break
            else:
                # Idle time hasn't crossed your threshold yet
                await asyncio.sleep(seconds_between_checks)

        except Exception as e:
            if check_fails >= number_of_check_fails_before_raising_alarm:
                if verbose: print(f'Watcher seems to be stuck (number of failed checks={check_fails}). Triggering the alarm...')    
                trigger_browser_alarm(duration_seconds=alarm_duration_seconds, frequency_hz=alarm_frequency_hz, pulse_rate_hz=alarm_pulse_rate_hz)
                break
            else:
                check_fails += 1
                if verbose: print(f"Watcher loop error encountered (number of failed checks={check_fails}): {e}")
                await asyncio.sleep(seconds_between_checks)

