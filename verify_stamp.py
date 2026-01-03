import trimesh
from generator import CookieCutterGenerator
import numpy as np

def verify_stamp():
    print("Verifying Stamp Mode...")
    gen = CookieCutterGenerator()
    
    # complex_test.svg was created by reproduce_issue.py
    # It has 3 circles: one large (outline), two small (details)
    
    polygons = gen.load_svg("complex_test.svg")
    print(f"Loaded {len(polygons)} polygons.")
    
    # Generate Stamp
    mesh = gen.generate_stamp_mesh(polygons, 
                                   cutter_height=15.0, 
                                   cutter_thickness=1.0, 
                                   base_height=2.0, 
                                   base_width=2.0, 
                                   stamp_offset=3.0)
    
    if mesh is None:
        print("Error: Mesh is None")
        return

    print(f"Mesh generated: {len(mesh.vertices)} vertices, {len(mesh.faces)} faces" if hasattr(mesh, 'vertices') else "Mesh object created")
    
    # Check bounds
    bounds = mesh.bounds
    z_min, z_max = bounds[0][2], bounds[1][2]
    print(f"Mesh Z bounds: {z_min:.2f} to {z_max:.2f}")
    
    expected_height = 2.0 + 15.0 # Base + Cutter height
    if np.isclose(z_max, expected_height, atol=0.1):
        print("SUCCESS: Max Z height matches expected cutter height.")
    else:
        print(f"WARNING: Max Z height {z_max} != {expected_height}")
        
    mesh.export("stamp_test_output.stl")
    print("Exported stamp_test_output.stl")

if __name__ == "__main__":
    verify_stamp()
