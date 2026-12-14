PASSAGE | Vessel speed and consumption
Extract the whole ZIP. Install Python 3.11 or 3.12 with the Windows py launcher.
Double-click Start.bat. Internet is needed for package installation. Keep the console open.
Alternatively run python -m pip install -r requirements.txt then python -m streamlit run app.py
The browser connects to your local Python process. Refreshing loses edits. Export before leaving.

Check column mapping for every new layout. Use one header row, Laden/Ballast labels,
decimal quantities and report-period fuel masses. Confirm Speed (knots) represents SOG.
Water distance divided by steaming hours supplies STW. Use elapsed hours for concurrent
auxiliaries, not summed generator hours. Missing partial grades are assumed unused.
Enter LNG density when applicable. Verify alternative fuel units and avoid double counting.
Default weather maxima are BF4 and Douglas 3. Clear either to remove it.
MCR enables load filtering. Enter a known daily consumption ceiling separately.
No automatic conversion from rated power to fuel is assumed.

Screening rules are editable in engine.py. At least 12 reports, five distinct speeds and
0.5 kn spread are required for automatic selection. Validation must beat a training-mean
baseline and stay within 25% of mean consumption. Maximum fold drift is 40%.
Extrapolation beyond 30% of observed span triggers a flag, beyond one span blocks selection.
These are design defaults, not vessel guarantees. Manual overrides can display rejected fits.
AE demand may be independent of speed. Review residuals and operating conditions before use.
PDF splits wide tables into repeated sections keyed by the first column. Excluded rows
remain identified in exports. Intervals are pointwise and may be unreliable for related reports.
