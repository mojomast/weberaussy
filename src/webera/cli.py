from __future__ import annotations
import argparse, json
import uvicorn
from .app import app, api_sample

def build_parser():
    p=argparse.ArgumentParser(description="Webera household comfort calibration web app")
    sub=p.add_subparsers(dest="command")
    serve=sub.add_parser("serve", help="run the local web app")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)
    sub.add_parser("sample", help="print sample calibration JSON")
    return p

def main(argv=None):
    args=build_parser().parse_args(argv)
    if args.command == "sample":
        print(json.dumps(api_sample(), indent=2))
        return 0
    if args.command in {None, "serve"}:
        uvicorn.run(app, host=getattr(args,"host","127.0.0.1"), port=getattr(args,"port",8000))
        return 0
    return 1
