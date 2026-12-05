"""Load only pure R30 parser definitions from the pinned host source snapshots.
Never import the hardware modules or execute their class constructors.
"""
import ast,dataclasses,math,re
from array import array
from bisect import bisect_right
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def definitions(file, wanted, scope):
    source=(ROOT/'sources'/'klipper'/file).read_text()
    tree=ast.parse(source)
    chosen=[]
    for node in tree.body:
        if isinstance(node,(ast.ClassDef,ast.FunctionDef)) and node.name in wanted:chosen.append(node)
        elif isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id in wanted for t in node.targets):chosen.append(node)
    exec(compile(ast.Module(body=chosen,type_ignores=[]),file,'exec'),scope)
def lifecycle():
    scope={'__name__':__name__,'dataclass':dataclasses.dataclass,'math':math,'re':re,'array':array,'bisect_right':bisect_right}
    definitions('inventure_preflight_core.py',{'MAX_LINE','NUMBER','PARAM','PreflightError','finite','_parameters'},scope)
    definitions('inventure_print_start.py',{'PrintPlan','PRELUDE','SETUP_MODES','START_COMMANDS','TOOLS','RESET_E','NOZZLE_TEMP','END_PROGRESS','CHAMBER_COMMAND','LINE_NUMBER','LINE_CHECKSUM','LINEAR_MOVE','CURVED_MOVE','PRIME_LANES','PRIME_Y','PRIME_MARGIN','TOOL_PURGE_MM','SHORT_CHANGE','FULL_CHANGE','DEFAULT_STANDBY_DROP','STOCK_MOVES','NUMBERED_COMMAND','STOCK_PASSIVE','ToolChangeProfile','TOOL_CHANGE_PROFILES','gcode_line','without_line_number','parse_chamber_target','chamber_command_target','find_marker','prepare_file','schedule_dual_heat','stock_requirements','clear_prime_lane'},scope)
    return scope

def parser():return lifecycle()['prepare_file']
