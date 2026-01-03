import trimesh
import numpy as np
import traceback
from generator import CookieCutterGenerator

try:
    gen = CookieCutterGenerator()
    print("Attempting to load SVG...")
    polygons = gen.load_svg("complex_test.svg")
    print(f"Successfully loaded {len(polygons)} polygons.")
except Exception:
    traceback.print_exc()

print("-" * 20)
print("Direct Trimesh Check:")
try:
    path = trimesh.load_path("complex_test.svg")
    print(f"Path loaded via trimesh: {type(path)}")
    print("Checking is_empty...")
    # This might be the culprit
    if path.is_empty: 
        print("Path is empty")
    else:
        print("Path is not empty")
        
    print("Checking polygons_closed...")
    pc = path.polygons_closed
    print(f"polygons_closed type: {type(pc)}")
    
    if len(pc) == 0:
        print("Length is 0")
    else:
        print(f"Length is {len(pc)}")

except Exception:
    traceback.print_exc()
