@echo off
setlocal

REM --- Paths ---
set PROJ="D:\Machine Learning\Weather_Data_Analysis_2"
set PY=%PROJ%\.venv\Scripts\python.exe

cd %PROJ%

echo.
echo ===== Weather Data Analysis: Run All =====

REM Step 1: Load & Overview
%PY% "steps\step1_load_overview.py" || goto :error

REM Step 2: Clean & Types
%PY% "steps\step2_clean_and_types.py" || goto :error

REM Step 3: Feature Engineering
%PY% "steps\step3_feature_engineering.py" || goto :error

REM Step 4: Summaries
%PY% "steps\step4_summaries.py" || goto :error

REM Step 5: Visualizations
%PY% "steps\step5_visualizations.py" || goto :error

REM Step 6: Insights
%PY% "steps\step6_insights.py" || goto :error

REM Step 7: Forecasts
%PY% "steps\step7_forecast.py" || goto :error

REM Step 8: History vs Forecast (default city: Mumbai)
%PY% "steps\step8_plot_history_vs_forecast.py" "Mumbai" || goto :error

echo.
echo ===============================================
echo   All steps completed successfully 🎉
echo   Outputs:   %PROJ%\outputs
echo   Figures:   %PROJ%\figures
echo ===============================================
start "" "%PROJ%\outputs"
start "" "%PROJ%\figures"
pause
endlocal
exit /b 0

:error
echo.
echo !!! A step failed. See the error above. !!!
pause
endlocal
exit /b 1
