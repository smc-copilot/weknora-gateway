"""Run this source file in a desktop debugger. The service entry remains wkg.server:app."""

import argparse
import sys
from pathlib import Path


def main():
    root = Path(__file__).resolve().parents[2]
    if (
        not (root / "scripts/local_debug.py").is_file()
        or not (root / "src/wkg/main.py").is_file()
        or not (root / "src/wkg/main.py").samefile(__file__)
    ):
        raise SystemExit(
            "Local debugging requires a source checkout. Use wkg.server:app for the wheel."
        )
    sys.path[:0] = [str(root / "src"), str(root)]
    parser = argparse.ArgumentParser(description="WeKnora Gateway local debugger")
    parser.add_argument("--init-db", action="store_true", help="Initialize an empty wkg_local once")
    args = parser.parse_args()
    from scripts.local_debug import configure, initialize, local_app

    configure(root)
    if args.init_db:
        initialize(root)
        return
    import uvicorn

    print("Local debugger | synthetic WeKnora | read-only demo | 127.0.0.1:18080", flush=True)
    uvicorn.run(
        local_app(root),
        host="127.0.0.1",
        port=18080,
        reload=False,
        workers=1,
        proxy_headers=False,
        access_log=False,
    )


if __name__ == "__main__":
    main()
