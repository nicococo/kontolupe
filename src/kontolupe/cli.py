"""`kontolupe` command: starts the Streamlit app.

    kontolupe                     # reads ./data
    kontolupe --data ~/finance    # reads another folder
    kontolupe --demo              # made-up data, to look around first
    kontolupe --port 8600         # any other option goes to Streamlit
"""

from __future__ import annotations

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
    app = Path(__file__).with_name("app.py")
    sys.argv = ["streamlit", "run", str(app), *theirs, "--", *ours]
    sys.exit(streamlit.main())
