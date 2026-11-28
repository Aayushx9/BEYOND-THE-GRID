"""Run the whole pipeline end to end: data -> features -> analyses -> figures -> site data -> website -> deck numbers."""
import subprocess, sys, pathlib
SRC = pathlib.Path(__file__).resolve().parent
STEPS = ["download_data.py", "build_dataset.py", "verify_data.py", "analysis_a_expected_vs_actual.py", "analysis_a_residuals.py", "analysis_b_teammates.py",
         "analysis_c_circuits.py", "analysis_d_chaos.py", "make_figures.py", "export_site_data.py", "build_site.py", "build_presentation_assets.py", "build_audit_report.py", "build_readme.py"]
if __name__ == "__main__":
    skip = {"download_data.py"} if "--skip-download" in sys.argv else set()
    for s in STEPS:
        if s in skip or not (SRC / s).exists(): continue
        print(">>", s); subprocess.run([sys.executable, str(SRC / s)], check=True, cwd=SRC)
