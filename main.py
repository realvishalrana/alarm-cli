import utils.http_session
import utils.transport
import utils.session
import sys
import os

# Add local libs directory to python path for external dependencies
LIBS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "libs")
if os.path.exists(LIBS_DIR) and LIBS_DIR not in sys.path:
    sys.path.insert(0, LIBS_DIR)

from alarm_clock.cli import main

if __name__ == "__main__":
    main()
