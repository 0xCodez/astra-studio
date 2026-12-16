"""Assemble the level in Unreal Editor 5.9. See README for build switches."""
import os
import sys
import traceback
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from hall_io import *

try:
    phases=os.environ.get('HALL_PHASES','materials,level,sequence').split(',')
    log('Build',phases)
    if 'materials' in phases:
        from look import build_finishes
        build_finishes()
    if 'level' in phases:
        from lighting import build_level
        build_level()
    if 'sequence' in phases:
        from camera import build_sequences
        build_sequences()
    log('Build finished')
except Exception:
    log(traceback.format_exc())
    raise
