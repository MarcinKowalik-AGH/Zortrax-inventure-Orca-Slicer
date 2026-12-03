"""Load only pure R30 parser definitions from the pinned host source snapshots.
Never import the hardware modules or execute their class constructors.
"""
import ast,dataclasses,math,re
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
def parser():
    scope={'__name__':__name__,'dataclass':dataclasses.dataclass,'math':math,'re':re}
    definitions('inventure_preflight_core.py',{'MAX_LINE','NUMBER','PARAM','PreflightError','finite','_parameters'},scope)
    definitions('inventure_print_start.py',{'PrintPlan','PRELUDE','SETUP_MODES','START_COMMANDS','TOOLS','RESET_E','NOZZLE_TEMP','END_PROGRESS','gcode_line','find_marker','prepare_file'},scope)
    return scope['prepare_file']
