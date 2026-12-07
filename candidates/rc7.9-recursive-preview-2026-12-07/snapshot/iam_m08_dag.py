#!/usr/bin/env python3
"""Explicit supervised experimental DAG entry point. Other IAMath contracts unchanged."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent/'m08_dag'/'src'))
from supervisor import main
if __name__=='__main__':raise SystemExit(main())
