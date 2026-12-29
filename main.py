"""PawMatch 3.0 | Authors: __________ / __________ | AI-generated study prototype.
Windows, VS Code, Python 3.13: python -m venv .venv
.venv\\Scripts\\python -m pip install -r requirements.txt
.venv\\Scripts\\python main.py
"""
import os
from pathlib import Path
from model import create_state


def main():
    """Start one local session. Closing the window discards its state."""
    os.environ["KIVY_HOME"] = str(Path(__file__).resolve().parent / "__pycache__" / "kivy")
    os.environ["KIVY_NO_FILELOG"] = "1"
    os.environ["KIVY_NO_CONFIG"] = "1"
    from kivy.config import Config
    Config.set("graphics", "width", "1200")
    Config.set("graphics", "height", "800")
    Config.set("graphics", "minimum_width", "680")
    Config.set("graphics", "minimum_height", "480")
    Config.set("kivy", "exit_on_escape", "0")
    from view import PawMatchApp
    PawMatchApp(create_state()).run()


if __name__ == "__main__":
    main()
