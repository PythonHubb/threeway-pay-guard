"""Start the web app:  python run_web.py   then open http://127.0.0.1:5000"""
import argparse
import sys

from app.exceptions import PayGuardError
from app.web import create_app

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the ThreeWay Pay Guard web app.")
    parser.add_argument("--db", help="database file (default: data/threeway.db)")
    parser.add_argument("--port", type=int, default=5000)
    args = parser.parse_args()
    try:
        app = create_app(args.db)
    except PayGuardError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)
    print("Open the link below in your browser. Each person logs in there with their own account.")
    print(f"ThreeWay Pay Guard running at http://127.0.0.1:{args.port}  (Ctrl+C to stop)")
    app.run(host="127.0.0.1", port=args.port, debug=False)
