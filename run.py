"""Install any missing dependencies, then launch the Streamlit app.

Usage: python run.py
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent

subprocess.check_call(
    [sys.executable, "-m", "pip", "install", "--quiet", "--disable-pip-version-check", "-r", str(ROOT / "requirements.txt")]
)
subprocess.call([sys.executable, "-m", "streamlit", "run", str(ROOT / "ui.py")] + sys.argv[1:], cwd=ROOT)  # cwd: so .streamlit/config.toml is found
