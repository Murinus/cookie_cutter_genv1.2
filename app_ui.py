import gradio as gr
from generator import CookieCutterGenerator
import os
import shutil

def process_svg(file_obj, cutter_height, thickness):
    if file_obj is None:
        return None
    
    # file_obj.name is the path to the uploaded file
    input_path = file_obj.name
    output_path = input_path + ".stl"
    
    gen = CookieCutterGenerator()
    try:
        # We can pass more parameters here if we update generator.py to accept them in process_file
        # For now, we update generator to accept them or just pass them to generate_mesh
        # But wait, logic is inside process_file
        
        # We need to instantiate generator and call logic.
        polygons = gen.load_svg(input_path)
        meshes = []
        for poly in polygons:
            # Pass the slider values
            mesh = gen.generate_mesh(poly, 
                                     cutter_height=float(cutter_height), 
                                     cutter_thickness=float(thickness))
            meshes.append(mesh)
            
        import trimesh
        if len(meshes) > 1:
            final_mesh = trimesh.util.concatenate(meshes)
        else:
            final_mesh = meshes[0]
            
        final_mesh.export(output_path)
        return output_path
    except Exception as e:
        return f"Error: {str(e)}"

iface = gr.Interface(
    fn=process_svg,
    inputs=[
        gr.File(label="Upload SVG", file_types=[".svg"]),
        gr.Slider(minimum=5, maximum=50, value=15, label="Cutter Height (mm)"),
        gr.Slider(minimum=0.4, maximum=2.0, value=0.8, step=0.2, label="Wall Thickness (mm)"),
    ],
    outputs=gr.File(label="Download STL"),
    title="Cookie Cutter Generator",
    description="Upload an SVG file to generate a 3D printable cookie cutter."
)

if __name__ == "__main__":
    iface.launch()
