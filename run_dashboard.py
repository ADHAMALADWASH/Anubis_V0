"""
run_dashboard.py
─────────────────
Production entry point for the Streamlit dashboard.
Usage:
    python run_dashboard.py
    # or directly:
    streamlit run app/ui/dashboard.py --server.port 8501
"""
import subprocess
import sys
import os

if __name__ == "__main__":
    port = os.environ.get("PORT", "8501")
    cmd = [
        sys.executable, "-m", "streamlit", "run",
        "app/ui/dashboard.py",
        "--server.port", port,
        "--server.headless", "true",
        "--server.enableCORS", "false",
        "--server.enableXsrfProtection", "true",
        "--browser.gatherUsageStats", "false",
    ]
    subprocess.run(cmd)
