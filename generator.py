import trimesh
import numpy as np
import shapely.geometry
import shapely.ops
from shapely.affinity import translate
# Explicit import to ensure PyInstaller bundles it and trimesh finds it
import mapbox_earcut
import lxml
import lxml.etree

class CookieCutterGenerator:
    def __init__(self):
        pass

    def load_image(self, file_path):
        """
        Loads a raster image (PNG/JPG), finds contours, and returns shapely polygons.
        Assumes a dark shape on a light background (or sufficiently contrasting).
        """
        try:
            from PIL import Image
            import skimage.measure
            
            # Load and convert to grayscale
            img = Image.open(file_path).convert('L')
            img_arr = np.array(img)
            
            # Thresholding: Assume shape is darker than background (typical drawing)
            # If the image is white-on-black, this might invert. 
            # We can try to auto-detect or just assume standard < 128 is "ink"
            # Inverting standard "ink on paper" logic: 0 (black) is shape. 255 (white) is BG.
            # So mask = text/shape
            mask = img_arr < 200 # fairly high threshold to catch light grey lines too
            
            # Find contours
            contours = skimage.measure.find_contours(mask, 0.5)
            
            polygons = []
            for contour in contours:
                # contour is (row, col) -> (y, x). Shapely wants (x, y).
                # Also image Y coordinates go DOWN. We probably want them UP or it doesn't matter for STL (just mirrored).
                # Let's flip Y to match standard Cartesian if we care, but usually for cookies it's fine.
                # However, (y,x) needs swapping to (x,y)
                
                # contour[:, 1] is x, contour[:, 0] is y
                points = np.stack([contour[:, 1], contour[:, 0]], axis=1)
                
                if len(points) < 3:
                    continue
                    
                poly = shapely.geometry.Polygon(points)
                
                # Simplify to remove pixel stain (stair-stepping)
                # Tolerance of 1.0 means we ignore wiggles smaller than 1 pixel
                poly = poly.simplify(1.0, preserve_topology=False)
                
                if poly.is_empty or poly.area < 100: # Ignore tiny noise
                    continue
                    
                polygons.append(poly)
                
            if not polygons:
                raise ValueError("No shapes found in image. Try a higher contrast image.")
                
            return polygons
            
        except Exception as e:
             raise ValueError(f"Failed to load image: {str(e)}")

    def load_svg(self, file_path):
        """
        Loads an SVG file and returns a list of shapely polygons representing the shapes.
        We use trimesh's path loading which handles parsing quite well.
        """
        # load_path returns a Path2D object
        # We explicitly assume the SVG contains closed shapes we want to cut.
        try:
            path_obj = trimesh.load_path(file_path)
        except Exception as e:
            raise ValueError(f"Failed to load SVG: {str(e)}")

        if path_obj.is_empty:
             raise ValueError("SVG file is empty or contains no valid paths.")

        # trimesh.path.polygons.paths_to_polygons gives us the filled areas
        # If the user provides just a line, this might be tricky. 
        # But let's assume standard closed shapes for now.
        polygons_closed = path_obj.polygons_closed
        
        # If no closed polygons found (e.g. just lines), we might need to handle that.
        # But for a cookie cutter, you generally want a closed shape.
        if not polygons_closed:
             # Try to see if we can close them or if they are just paths
             raise ValueError("No closed polygons found in SVG. Please ensure paths are closed.")
             
        # Combine all polygons into one or return list? 
        # Usually a file might have multiple parts (like inner holes).
        # We will process each root polygon.
        return polygons_closed

    def generate_mesh(self, polygon, 
                      cutter_height=15.0, 
                      cutter_thickness=0.8,
                      base_height=3.0, 
                      base_width=4.0):
        """
        Generates a 3D mesh for the cookie cutter.
        
        Args:
            polygon (shapely.geometry.Polygon): The 2D shape of the cookie.
            cutter_height (float): Total height of the cutting wall.
            cutter_thickness (float): Thickness of the cutting wall.
            base_height (float): Height of the reinforced base.
            base_width (float): Width of the reinforced base (flange).
        """
        
        # 1. Center the polygon (optional, but good for 3D printing)
        # We'll do this at the end or assume the user handles it? 
        # Let's center it for consistent scaling around origin.
        centroid = polygon.centroid
        polygon = translate(polygon, xoff=-centroid.x, yoff=-centroid.y)

        # 2. Create the Cutting Wall
        # The cutting wall follows the outline.
        # We assume the input polygon is the "inner" size (the cookie size).
        # So we offset OUTWARDS.
        
        # Create a ring for the wall
        wall_outer = polygon.buffer(cutter_thickness, join_style=shapely.geometry.JOIN_STYLE.round)
        wall_shape = wall_outer.difference(polygon)
        
        # Extrude the wall
        # extrude_polygon returns a mesh
        wall_mesh = trimesh.creation.extrude_polygon(wall_shape, height=cutter_height)
        
        # 3. Create the Base/Handle
        # The base is wider, providing strength and a place to press.
        # It also goes OUTWARDS from the polygon to not mar the cookie shape.
        base_outer = polygon.buffer(base_width, join_style=shapely.geometry.JOIN_STYLE.round)
        # We can either make the base solid (filling the hole? No, that would squash the dough rise)
        # Or just a wider ring. Usually a wider ring.
        # Some cutters have a "bar" across to hold center islands, but let's stick to simple outline first.
        base_shape = base_outer.difference(polygon)
        
        # Extrude the base
        base_mesh = trimesh.creation.extrude_polygon(base_shape, height=base_height)
        
        # 4. Combine
        # trimesh.boolean.union might be slow/complex. 
        # Since they are just overlapping meshes, we can just concatenate them 
        # if we trust the slicer to handle overlapping volumes (most do).
        # However, for a "pure" STL, user might want a single manifold mesh.
        # Let's try concatenation first as it's much faster and robust for this simple shape.
        combined_mesh = trimesh.util.concatenate([wall_mesh, base_mesh])
        
        return combined_mesh

    def process_file(self, input_path, output_path, **kwargs):
        polygons = self.load_svg(input_path)
        
        meshes = []
        for poly in polygons:
            mesh = self.generate_mesh(poly, **kwargs)
            meshes.append(mesh)
            
        if len(meshes) > 1:
            final_mesh = trimesh.util.concatenate(meshes)
        else:
            final_mesh = meshes[0]
            
        final_mesh.export(output_path)
        print(f"Exported cookie cutter to {output_path}")

if __name__ == "__main__":
    # Simple test
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("input", help="Input SVG file")
    parser.add_argument("output", help="Output STL file")
    args = parser.parse_args()
    
    gen = CookieCutterGenerator()
    gen.process_file(args.input, args.output)
