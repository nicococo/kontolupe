"""`kontolupe` command: starts the Streamlit app.

    kontolupe                     # reads ./data
    kontolupe --data ~/finance    # reads another folder
    kontolupe --demo              # made-up data, to look around first
    kontolupe --lan               # open it from other devices on your network
    kontolupe --port 8600         # any other option goes to Streamlit
"""

from __future__ import annotations

import os
import sys
from pathlib import Path


def main() -> None:
    from streamlit.web import cli as streamlit

    args = sys.argv[1:]
    if "--demo" in args:
        import tempfile

        from kontolupe.demo import write_demo

        args.remove("--demo")
        folder = Path(tempfile.mkdtemp(prefix="kontolupe-demo-"))
        write_demo(folder)
        args += ["--data", str(folder)]
    if "--lan" in args:
        from streamlit import net_util

        args.remove("--lan")
        # listen on every interface but show (and open) the network address; setting it also
        # keeps Streamlit from looking up the public IP, which would contact an outside server
        ip = net_util.get_internal_ip() or "localhost"
        args = ["--server.address", "0.0.0.0", "--browser.serverAddress", ip, *args]
    ours, theirs = [], []
    while args:
        arg = args.pop(0)
        if arg == "--data" and args:
            ours += [arg, str(Path(args.pop(0)).expanduser().resolve())]
        elif arg.startswith("--data="):
            ours.append("--data=" + str(Path(arg.split("=", 1)[1]).expanduser().resolve()))
        elif arg.startswith("--") and "=" not in arg and args and not args[0].startswith("--"):
            theirs += [f"--server.{arg[2:]}" if arg[2:] in ("port", "address") else arg, args.pop(0)]
        else:
            theirs.append(arg)
    if not ours:  # without a folder the app keeps everything in memory, as it does online
        ours = ["--data", str(Path(os.environ.get("KONTOLUPE_DATA", "data")).expanduser().resolve())]
    app = Path(__file__).with_name("app.py")
    sys.argv = ["streamlit", "run", str(app), *theirs, "--", *ours]
    sys.exit(streamlit.main())
