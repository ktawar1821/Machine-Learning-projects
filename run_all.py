# run_all.py
import subprocess
import sys
import os

steps = [
    "steps/step1_load_overview.py",
    "steps/step2_clean_and_types.py",
    "steps/step3_feature_engineering.py",
    "steps/step4_summaries.py",
    "steps/step5_visualizations.py",
    "steps/step6_insights.py",
    "steps/step7_forecast.py",
    "steps/step8_plot_history_vs_forecast.py"
]

python_path = sys.executable  # uses the same Python from your venv

for step in steps:
    print(f"\n[RUNNING] {step}")
    result = subprocess.run([python_path, step], cwd=os.getcwd())
    if result.returncode != 0:
        print(f"[ERROR] {step} failed. Stopping.")
        sys.exit(1)

print("\n[OK] All steps completed successfully.")
