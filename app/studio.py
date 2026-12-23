"""Start and dispose of one local editor session."""

import os
import sys
import webbrowser
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from typereel import model
from typereel.server import LocalServer
from typereel.session import Session


def main():
    print("Checking speech model and CPU...", flush=True)
    model.load()
    model.emissions(np.zeros(16000, dtype="f") + 0.001, lambda message: None)
    print("Speech model ready on CPU.", flush=True)
    with TemporaryDirectory(prefix="TypeReel-") as tmp, LocalServer(Session(Path(tmp))) as server:
        print(
            "TypeReel is running on your PC. Keep this window open.\n"
            "Open in Chrome or Edge if needed:\n" + server.url,
            flush=True,
        )
        if "--test" not in sys.argv:
            if os.name == "nt":
                os.startfile(server.url)
            else:
                webbrowser.open(server.url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
