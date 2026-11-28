"""CLI smoke test."""
import argparse,json
from .core import IshanMehraEngine,TaskRequest
def main():
    p=argparse.ArgumentParser(); p.add_argument("task",nargs="?",default="Run system self-check")
    a=p.parse_args(); print(json.dumps(IshanMehraEngine().process(TaskRequest(a.task)),ensure_ascii=False,indent=2)); return 0
if __name__=="__main__": raise SystemExit(main())
