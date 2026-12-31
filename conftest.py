"""Creates the folder that pytest.ini uses, which a fresh copy does not have."""
from pathlib import Path

Path(__file__).with_name("build").mkdir(exist_ok=True)
