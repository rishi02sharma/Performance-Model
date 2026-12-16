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

Review outliers on the scatter chart
Click blue dots to mark reports. Click a purple diamond to deselect one report,
click its × Row button for overlapping points, or use Deselect all. Marked reports remain part of the fit until you click
Remove selected. Click an orange cross to restore a removed report and refit.
Undo reverses the last exclusion or restoration. Restore all returns all
currently qualifying excluded reports. For one-click removal, switch on
Remove immediately on click with no points selected.
Use Observations to review or change exclusion flags for overlapping dots.
Selections are separate per file, worksheet, vessel, condition, speed basis
and engine. Filtering clears pending selections outside the current view.
Refresh clears session edits. Export before leaving.
Below five reports or two distinct speeds, fitting and exports pause for that
condition. Automatic selection still requires the checks described above.

Passage dashboard
Use Python 3.11 or 3.12. From the project root run
python -m pip install -r requirements.txt
python -m streamlit run app.py

For Streamlit Cloud place app.py, engine.py, export.py and requirements.txt
in the repository root and config.toml inside the .streamlit folder.
Keep app.py as the main file. Do not upload your noon reports to GitHub.
Use the top-right three-dot menu to select Light or Dark.
The four KPI cards describe the included sample and automatic recommendation.
Manual models and coloured overlays can include models rejected by validation.
Review Model Comparison before using estimates. Chart settings controls
the two 95% intervals and immediate removal. The prediction grid is in
the sidebar. Prepare Report opens a preview with both download options.
Export Excel & PDF opens the downloads directly. Both include all selected
conditions with enough points. PDF and Excel keep the print-friendly chart
style without the interactive interval shading. Predictions include intervals.
