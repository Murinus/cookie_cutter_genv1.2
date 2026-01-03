import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog
import os
import threading
import math
from generator import CookieCutterGenerator

ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

class CookieCutterApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Cookie Cutter Generator v1.2")
        self.geometry("600x650")

        # Layout configuration
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=0) # Header
        self.grid_rowconfigure(1, weight=1) # Tabs (Expandable)
        self.grid_rowconfigure(2, weight=0) # Settings
        self.grid_rowconfigure(3, weight=0) # Buttons
        self.grid_rowconfigure(4, weight=0) # Status

        # Variables
        self.input_file_path = None
        self.canvas_points = []
        self.control_points = []
        self.selected_point_index = None
        self.interaction_mode = None
        self.canvas_size = 300
        self.history = []
        self.temp_state = None  # Buffer for state before drag

        # UI Elements
        self.create_widgets()

    def create_widgets(self):
        # Header
        self.header_label = ctk.CTkLabel(self, text="Cookie Cutter Generator", font=ctk.CTkFont(size=20, weight="bold"))
        self.header_label.grid(row=0, column=0, padx=20, pady=(20, 10))

        # Tabs
        self.tab_view = ctk.CTkTabview(self, width=500, height=350)
        self.tab_view.grid(row=1, column=0, padx=20, pady=10, sticky="nsew")
        
        self.tab_view.add("File")
        self.tab_view.add("Draw")
        
        # --- File Tab ---
        self.setup_file_tab()
        
        # --- Draw Tab ---
        self.setup_draw_tab()

        # Settings
        self.settings_frame = ctk.CTkFrame(self)
        self.settings_frame.grid(row=2, column=0, padx=20, pady=10, sticky="ew")

        # Cutter Height
        self.height_label = ctk.CTkLabel(self.settings_frame, text="Cutter Height (mm): 15.0")
        self.height_label.grid(row=0, column=0, padx=10, pady=(10,0), sticky="w")
        
        self.height_slider = ctk.CTkSlider(self.settings_frame, from_=5, to=50, number_of_steps=45, command=self.update_height_label)
        self.height_slider.set(15)
        self.height_slider.grid(row=1, column=0, padx=10, pady=(0,10), sticky="ew")

        # Wall Thickness
        self.thick_label = ctk.CTkLabel(self.settings_frame, text="Wall Thickness (mm): 0.8")
        self.thick_label.grid(row=2, column=0, padx=10, pady=(10,0), sticky="w")
        
        self.thick_slider = ctk.CTkSlider(self.settings_frame, from_=0.4, to=3.0, number_of_steps=26, command=self.update_thick_label)
        self.thick_slider.set(0.8)
        self.thick_slider.grid(row=3, column=0, padx=10, pady=(0,10), sticky="ew")
        
        # Base Width
        self.base_label = ctk.CTkLabel(self.settings_frame, text="Base Width (mm): 4.0")
        self.base_label.grid(row=4, column=0, padx=10, pady=(10,0), sticky="w")
        
        self.base_slider = ctk.CTkSlider(self.settings_frame, from_=1.0, to=10.0, number_of_steps=18, command=self.update_base_label)
        self.base_slider.set(4.0)
        self.base_slider.grid(row=5, column=0, padx=10, pady=(0,10), sticky="ew")

        # Target Max Size (mm)
        self.size_target_label = ctk.CTkLabel(self.settings_frame, text="Target Max Size (mm): 100")
        self.size_target_label.grid(row=6, column=0, padx=10, pady=(10,0), sticky="w")
        
        self.target_size_slider = ctk.CTkSlider(self.settings_frame, from_=50, to=200, number_of_steps=150, command=self.update_target_size_label)
        self.target_size_slider.set(100)
        self.target_size_slider.grid(row=7, column=0, padx=10, pady=(0,10), sticky="ew")

        # Stamp Mode
        self.stamp_mode_var = ctk.BooleanVar(value=False)
        self.stamp_switch = ctk.CTkSwitch(self.settings_frame, text="Stamp / Imprint Mode", variable=self.stamp_mode_var)
        self.stamp_switch.grid(row=8, column=0, padx=10, pady=(10,5), sticky="w")
        
        # Invert Image Mode
        self.invert_var = ctk.BooleanVar(value=False)
        self.invert_switch = ctk.CTkSwitch(self.settings_frame, text="Invert Image (Light on Dark)", variable=self.invert_var)
        self.invert_switch.grid(row=9, column=0, padx=10, pady=(5,10), sticky="w")

        self.settings_frame.grid_columnconfigure(0, weight=1)

        # Action Buttons Frame
        self.btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.btn_frame.grid(row=3, column=0, padx=20, pady=20, sticky="ew")
        self.btn_frame.grid_columnconfigure((0, 1), weight=1)

        # Generate / Preview Button
        self.preview_btn = ctk.CTkButton(self.btn_frame, text="Generate & Preview 3D", command=self.start_preview, height=40)
        self.preview_btn.grid(row=0, column=0, padx=(0, 10), sticky="ew")

        # Save Button
        self.save_btn = ctk.CTkButton(self.btn_frame, text="Save STL", command=self.save_stl, state="disabled", height=40, fg_color="green", hover_color="darkgreen")
        self.save_btn.grid(row=0, column=1, padx=(10, 0), sticky="ew")

        # Status
        self.status_label = ctk.CTkLabel(self, text="Ready.", text_color="green")
        self.status_label.grid(row=4, column=0, padx=20, pady=10)

        self.generated_mesh = None
        
        # Init draw shape
        self.update_sides(5)

    def setup_file_tab(self):
        try:
            self.tab_view.set("File")
            
            tab = self.tab_view.tab("File")
            tab.grid_columnconfigure(0, weight=1)
            
            self.select_file_btn = ctk.CTkButton(tab, text="Select SVG/Image File", command=self.select_file)
            self.select_file_btn.grid(row=0, column=0, pady=40, padx=20)
            
            self.file_label = ctk.CTkLabel(tab, text="No file selected")
            self.file_label.grid(row=1, column=0, pady=10)
            
        except Exception as e:
            print(f"Error in setup_file_tab: {e}")

    def setup_draw_tab(self):
        tab = self.tab_view.tab("Draw")
        tab.grid_columnconfigure(0, weight=1)
        
        # Controls
        ctrl_frame = ctk.CTkFrame(tab, fg_color="transparent")
        ctrl_frame.pack(fill="x", padx=10, pady=5)
        
        # Preset Menu
        ctk.CTkLabel(ctrl_frame, text="Shape:").pack(side="left", padx=5)
        self.preset_menu = ctk.CTkOptionMenu(ctrl_frame, 
                                             values=["Triangle", "Square", "Pentagon", "Hexagon", "Octagon", 
                                                     "Circle", "Oval", "Diamond", "Heart", "Star", "Teardrop"],
                                             command=self.apply_preset)
        self.preset_menu.set("Pentagon")
        self.preset_menu.pack(side="left", padx=5)
        
        self.sides_label = ctk.CTkLabel(ctrl_frame, text="Sides: 5")
        self.sides_label.pack(side="left", padx=5)
        
        self.sides_slider = ctk.CTkSlider(ctrl_frame, from_=3, to=20, number_of_steps=17, command=self.update_sides)
        self.sides_slider.set(5)
        self.sides_slider.pack(side="left", fill="x", expand=True, padx=5)

        # Canvas Size Control
        size_frame = ctk.CTkFrame(tab, fg_color="transparent")
        size_frame.pack(fill="x", padx=10, pady=0)
        
        self.size_label = ctk.CTkLabel(size_frame, text="Size: 300px")
        self.size_label.pack(side="left", padx=5)
        
        self.size_slider = ctk.CTkSlider(size_frame, from_=300, to=800, number_of_steps=50, command=self.update_canvas_size)
        self.size_slider.set(300)
        self.size_slider.pack(side="left", fill="x", expand=True, padx=5)
        
        # Canvas
        self.canvas = tk.Canvas(tab, width=self.canvas_size, height=self.canvas_size, bg="white", highlightthickness=0)
        self.canvas.pack(pady=10)
        self.canvas.bind("<Button-1>", self.on_canvas_click)
        self.canvas.bind("<B1-Motion>", self.on_canvas_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_canvas_release)
        self.canvas.bind("<Button-3>", self.on_canvas_rclick) # Right click to reset handle
        
        self.bind_all("<Control-z>", self.undo)
        
        self.draw_polygon()

    def update_sides(self, value=None):
        if value is None:
            value = self.sides_slider.get()
        n = int(value)
        self.sides_label.configure(text=f"Sides: {n}")
        
        cx, cy = self.canvas_size/2, self.canvas_size/2
        r = 100
        points = []
        controls = []
        
        for i in range(n):
            angle = 2 * math.pi * i / n - math.pi/2 
            px = cx + r * math.cos(angle)
            py = cy + r * math.sin(angle)
            points.append([px, py])
            controls.append(None) 
            
        self.canvas_points = points
        self.control_points = controls
        self.draw_polygon()

    def apply_preset(self, choice):
        cx, cy = self.canvas_size/2, self.canvas_size/2
        r = 100
        
        if choice in ["Triangle", "Square", "Pentagon", "Hexagon", "Octagon"]:
            map_sides = {"Triangle":3, "Square":4, "Pentagon":5, "Hexagon":6, "Octagon":8}
            self.sides_slider.set(map_sides[choice])
            self.update_sides()
        
        elif choice == "Circle":
            self.sides_slider.set(12)
            self.update_sides()
            
        elif choice == "Oval":
             self.sides_slider.set(12)
             self.update_sides()
             for p in self.canvas_points:
                 p[0] = (p[0]-cx)*0.6 + cx
             self.draw_polygon()

        elif choice == "Diamond":
            self.sides_slider.set(4)
            self.update_sides()

        elif choice == "Heart":
             self.canvas_points = [
                [cx, cy - r*0.4],      
                [cx + r, cy - r*0.3],  
                [cx, cy + r],          
                [cx - r, cy - r*0.3]   
            ]
             self.control_points = [
                [cx + r*0.5, cy - r*1.2], 
                [cx + r*1.1, cy + r*0.5], 
                [cx - r*1.1, cy + r*0.5], 
                [cx - r*0.5, cy - r*1.2]  
            ]
             self.sides_slider.set(4)
             self.draw_polygon()
             
        elif choice == "Star":
            points = []
            controls = []
            inner_r = r * 0.4
            for i in range(5):
                angle = 2 * math.pi * i / 5 - math.pi/2
                points.append([cx + r*math.cos(angle), cy + r*math.sin(angle)])
                controls.append(None)
                
                angle += math.pi/5
                points.append([cx + inner_r*math.cos(angle), cy + inner_r*math.sin(angle)])
                controls.append(None)
            self.canvas_points = points
            self.control_points = controls
            self.sides_slider.set(10)
            self.draw_polygon()
            
        elif choice == "Teardrop":
             self.canvas_points = [
                [cx, cy - r],      
                [cx + r*0.8, cy + r*0.5],  
                [cx - r*0.8, cy + r*0.5]   
            ]
             self.control_points = [
                [cx + r*0.8, cy - r*0.5], 
                [cx, cy + r*1.2], 
                [cx - r*0.8, cy - r*0.5]
            ]
             self.sides_slider.set(3)
             self.draw_polygon()

    def update_canvas_size(self, value):
        new_size = int(value)
        self.size_label.configure(text=f"Size: {new_size}px")
        
        old_size = self.canvas_size
        if new_size == old_size:
            return
            
        # Calculate scale factor
        scale = new_size / old_size
        
        self.canvas_size = new_size
        self.canvas.configure(width=new_size, height=new_size)
        
        # Scale all points
        for p in self.canvas_points:
            p[0] *= scale
            p[1] *= scale
            
        for i, p in enumerate(self.control_points):
            if p is not None:
                p[0] *= scale
                p[1] *= scale
                
        self.draw_polygon()

    def capture_temp_state(self):
        import copy
        self.temp_state = {
            'canvas_points': copy.deepcopy(self.canvas_points),
            'control_points': copy.deepcopy(self.control_points)
        }

    def commit_state(self):
        if self.temp_state:
            self.history.append(self.temp_state)
            if len(self.history) > 20:
                self.history.pop(0)
            self.temp_state = None

    def undo(self, event=None):
        if not self.history:
            self.status_label.configure(text="Nothing to undo.", text_color="orange")
            return
        state = self.history.pop()
        self.canvas_points = state['canvas_points']
        self.control_points = state['control_points']
        self.draw_polygon()
        self.status_label.configure(text="Undid last action.", text_color="blue")

    def on_canvas_click(self, event):
        x, y = event.x, event.y
        self.selected_point_index = None
        self.interaction_mode = None
        
        radius = 8
        # Check Vertices
        for i, p in enumerate(self.canvas_points):
            if abs(x - p[0]) < radius and abs(y - p[1]) < radius:
                self.capture_temp_state()
                self.selected_point_index = i
                self.interaction_mode = 'vertex'
                return

        # Check Controls
        for i, p in enumerate(self.control_points):
            if p:
                if abs(x - p[0]) < radius and abs(y - p[1]) < radius:
                    self.capture_temp_state()
                    self.selected_point_index = i
                    self.interaction_mode = 'control'
                    return

        # Check midpoints
        N = len(self.canvas_points)
        for i in range(N):
            p1 = self.canvas_points[i]
            p2 = self.canvas_points[(i+1)%N]
            mid = [(p1[0]+p2[0])/2, (p1[1]+p2[1])/2]
            if abs(x - mid[0]) < radius and abs(y - mid[1]) < radius:
                self.capture_temp_state()
                self.control_points[i] = [x, y]
                self.selected_point_index = i
                self.interaction_mode = 'control'
                self.draw_polygon()
                # Commit immediately for midpoint creation as it's an action in itself
                self.commit_state()
                # Re-capture for prospective drag
                self.capture_temp_state()
                return

    def on_canvas_drag(self, event):
        if self.selected_point_index is not None:
            # If this is the start of a drag, commit the temp state
            if self.temp_state:
                self.commit_state()
                
            x, y = event.x, event.y
            x = max(0, min(self.canvas_size, x))
            y = max(0, min(self.canvas_size, y))
            
            if self.interaction_mode == 'vertex':
                self.canvas_points[self.selected_point_index] = [x, y]
            elif self.interaction_mode == 'control':
                # Shift-Snap
                if (event.state & 0x0001) or (event.state & 1):
                    i = self.selected_point_index
                    N = len(self.canvas_points)
                    p_curr = self.canvas_points[i]
                    p_next = self.canvas_points[(i + 1) % N]
                    mx, my = (p_curr[0] + p_next[0])/2, (p_curr[1] + p_next[1])/2
                    dx, dy = p_next[0] - p_curr[0], p_next[1] - p_curr[1]
                    nx, ny = -dy, dx
                    norm = math.sqrt(nx*nx + ny*ny)
                    if norm > 0:
                        nx, ny = nx/norm, ny/norm
                        vx, vy = x - mx, y - my
                        dot = vx*nx + vy*ny
                        x = mx + dot * nx
                        y = my + dot * ny
                self.control_points[self.selected_point_index] = [x, y]
            self.draw_polygon()

    def on_canvas_release(self, event):
        self.selected_point_index = None
        self.interaction_mode = None
        self.temp_state = None # Clear temp state if released without drag causing commit
        self.draw_polygon()
        
    def on_canvas_rclick(self, event):
        x, y = event.x, event.y
        min_dist = 10
        N = len(self.canvas_points)
        for i in range(N):
            ctrl = self.control_points[i]
            if ctrl:
                dist = math.sqrt((x-ctrl[0])**2 + (y-ctrl[1])**2)
                if dist < min_dist:
                    # Instant action, so capture and commit manually
                    self.capture_temp_state()
                    self.commit_state()
                    self.control_points[i] = None 
                    self.draw_polygon()
                    return

    def get_bezier_points(self, p0, p1, p2, num_points=20):
        points = []
        for i in range(num_points + 1):
            t = i / num_points
            x = (1-t)**2 * p0[0] + 2*(1-t)*t * p1[0] + t**2 * p2[0]
            y = (1-t)**2 * p0[1] + 2*(1-t)*t * p1[1] + t**2 * p2[1]
            points.append((x, y))
        return points

    def draw_polygon(self):
        self.canvas.delete("all")
        N = len(self.canvas_points)
        if N < 3: return

        for i in range(N):
            p_curr = self.canvas_points[i]
            p_next = self.canvas_points[(i+1)%N]
            ctrl = self.control_points[i]
            
            if ctrl:
                curve = self.get_bezier_points(p_curr, ctrl, p_next)
                flat_curve = [c for pt in curve for c in pt]
                self.canvas.create_line(flat_curve, fill="black", width=2)
                self.canvas.create_line(p_curr[0], p_curr[1], ctrl[0], ctrl[1], fill="gray", dash=(2,2))
                self.canvas.create_line(p_next[0], p_next[1], ctrl[0], ctrl[1], fill="gray", dash=(2,2))
                r = 4
                self.canvas.create_oval(ctrl[0]-r, ctrl[1]-r, ctrl[0]+r, ctrl[1]+r, fill="gold", outline="black")
            else:
                self.canvas.create_line(p_curr[0], p_curr[1], p_next[0], p_next[1], fill="black", width=2)
                mx, my = (p_curr[0]+p_next[0])/2, (p_curr[1]+p_next[1])/2
                r = 3
                self.canvas.create_oval(mx-r, my-r, mx+r, my+r, fill="lightgray", outline="gray")

        for p in self.canvas_points:
            r = 5
            self.canvas.create_oval(p[0]-r, p[1]-r, p[0]+r, p[1]+r, fill="#1f538d", outline="black")

    def update_height_label(self, value):
        self.height_label.configure(text=f"Cutter Height (mm): {round(value, 1)}")

    def update_thick_label(self, value):
        self.thick_label.configure(text=f"Wall Thickness (mm): {round(value, 2)}")
        
    def update_base_label(self, value):
        self.base_label.configure(text=f"Base Width (mm): {round(value, 1)}")

    def update_target_size_label(self, value):
        self.size_target_label.configure(text=f"Target Max Size (mm): {int(value)}")

    def select_file(self):
        filename = filedialog.askopenfilename(filetypes=[("Image/SVG", "*.svg;*.png;*.jpg;*.jpeg")])
        if filename:
            self.input_file_path = filename
            self.file_label.configure(text=os.path.basename(filename))
            self.status_label.configure(text="Ready to preview.")
            self.generated_mesh = None
            self.save_btn.configure(state="disabled")

    def start_preview(self):
        mode = self.tab_view.get()
        if mode == "File" and not self.input_file_path:
            self.status_label.configure(text="Please select a file first.", text_color="orange")
            return
        
        self.status_label.configure(text="Generating mesh...", text_color="blue")
        self.preview_btn.configure(state="disabled")
        
        # Run in thread
        threading.Thread(target=self.generate_and_show).start()

    def generate_and_show(self):
        try:
            gen = CookieCutterGenerator()
            polygons = []
            
            # Determine source
            mode = self.tab_view.get()
            
            if mode == "File":
                if self.input_file_path.lower().endswith('.svg'):
                    polygons = gen.load_svg(self.input_file_path)
                else:
                    polygons = gen.load_image(self.input_file_path, invert=self.invert_var.get())
            elif mode == "Draw":
                # Build Polygon from segments
                poly_points = []
                N = len(self.canvas_points)
                for i in range(N):
                    p_curr = self.canvas_points[i]
                    p_next = self.canvas_points[(i+1)%N]
                    ctrl = self.control_points[i]
                    
                    if ctrl is None:
                        # Add current point (next will be added by next iter)
                        poly_points.append(p_curr)
                    else:
                        # Add curve points (excluding last to overlap with next start)
                        curve = self.get_bezier_points(p_curr, ctrl, p_next, num_points=20)
                        poly_points.extend(curve[:-1]) # omit last point which matches p_next
                
                        # Add curve points (excluding last to overlap with next start)
                        curve = self.get_bezier_points(p_curr, ctrl, p_next, num_points=20)
                        poly_points.extend(curve[:-1]) # omit last point which matches p_next
                
                # Create Polygon and Center it
                import shapely.geometry
                import shapely.affinity
                poly = shapely.geometry.Polygon(poly_points)
                if not poly.is_valid:
                    poly = poly.buffer(0)
                
                polygons = [poly]

            # --- UNIVERSAL SCALING LOGIC ---
            # Scale ALL loaded polygons to fit the target size
            if len(polygons) > 0:
                import shapely.affinity
                
                # Calculate combined bounds
                minx, miny, maxx, maxy = float('inf'), float('inf'), float('-inf'), float('-inf')
                for p in polygons:
                    b = p.bounds
                    minx = min(minx, b[0])
                    miny = min(miny, b[1])
                    maxx = max(maxx, b[2])
                    maxy = max(maxy, b[3])
                
                width = maxx - minx
                height = maxy - miny
                max_dim = max(width, height)
                
                target_mm = self.target_size_slider.get()
                
                if max_dim > 0:
                    scale_factor = target_mm / max_dim
                    print(f"DEBUG: Scaling by {scale_factor} (Max Dim: {max_dim} -> {target_mm})")
                    
                    # Scale all polygons relative to the center of the bounding box
                    center_x, center_y = (minx + maxx) / 2, (miny + maxy) / 2
                    polygons = [shapely.affinity.scale(p, xfact=scale_factor, yfact=scale_factor, origin=(center_x, center_y)) for p in polygons]

            meshes = []
            import trimesh
            
            # Use stamp mode only if file mode and variable is checked and we have multiple shapes
            if self.stamp_mode_var.get() and len(polygons) > 1:
                mesh = gen.generate_stamp_mesh(polygons, 
                                          cutter_height=self.height_slider.get(), 
                                          cutter_thickness=self.thick_slider.get(),
                                          base_width=self.base_slider.get())
                self.generated_mesh = mesh
            else:
                for poly in polygons:
                    mesh = gen.generate_mesh(poly, 
                                             cutter_height=self.height_slider.get(), 
                                             cutter_thickness=self.thick_slider.get(),
                                             base_width=self.base_slider.get())
                    meshes.append(mesh)
                
                if len(meshes) > 1:
                    self.generated_mesh = trimesh.util.concatenate(meshes)
                else:
                    self.generated_mesh = meshes[0]
            
            # Enable save button
            self.save_btn.configure(state="normal")
            self.preview_btn.configure(state="normal")
            self.status_label.configure(text="Previewing in Browser...", text_color="blue")
            
            # Browser preview is much more reliable and looks better than stock/matplotlib
            self.show_browser_preview()
            
            self.status_label.configure(text="Mesh generated. Ready to save.", text_color="green")
            
        except Exception as e:
            self.status_label.configure(text=f"Error: {str(e)}", text_color="red")
            self.preview_btn.configure(state="normal")

    def show_browser_preview(self):
        try:
            import base64
            import tempfile
            import webbrowser
            
            # Export to GLB (Binary glTF) - widely supported
            # We export with default white/gray colors, JS will handle tinting
            glb_data = self.generated_mesh.export(file_type='glb')
            b64_data = base64.b64encode(glb_data).decode('utf-8')
            
            # Measurement Data
            dims = self.generated_mesh.extents # [x, y, z] box size
            width_mm = dims[0]
            height_mm = dims[1]
            
            html_content = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <script type="module" src="https://ajax.googleapis.com/ajax/libs/model-viewer/3.3.0/model-viewer.min.js"></script>
                <style>
                    body {{ margin: 0; background-color: #333333; font-family: sans-serif; transition: background-color 0.3s; }}
                    model-viewer {{ width: 100vw; height: 100vh; position: absolute; top: 0; left: 0; z-index: 0; }}
                    #controls {{ 
                        position: absolute; 
                        top: 20px; 
                        left: 20px; 
                        z-index: 100;
                        background: rgba(255, 255, 255, 0.9); 
                        padding: 15px; 
                        border-radius: 8px; 
                        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
                        width: 200px;
                        font-family: 'Segoe UI', sans-serif;
                    }}
                    h3 {{ margin: 0 0 10px 0; font-size: 16px; color: #333; border-bottom: 1px solid #ccc; padding-bottom: 5px; }}
                    .control-group {{ margin-bottom: 12px; }}
                    label {{ display: block; font-size: 12px; font-weight: bold; margin-bottom: 4px; color: #555; }}
                    select {{ width: 100%; padding: 6px; border-radius: 4px; border: 1px solid #ccc; font-size: 14px; }}
                    p.help {{ font-size: 11px; color: #777; margin-top: 10px; line-height: 1.4; }}
                    
                    /* Rulers */
                    #ruler-bottom {{
                        position: absolute;
                        bottom: 20px;
                        left: 50%;
                        transform: translateX(-50%);
                        background: rgba(0, 0, 0, 0.6);
                        color: white;
                        padding: 5px 15px;
                        border-radius: 20px;
                        font-family: monospace;
                        font-size: 14px;
                        z-index: 10;
                        pointer-events: none;
                    }}
                    #ruler-left {{
                        position: absolute;
                        top: 50%;
                        left: 260px;
                        transform: translateY(-50%) rotate(-90deg);
                        background: rgba(0, 0, 0, 0.6);
                        color: white;
                        padding: 5px 15px;
                        border-radius: 20px;
                        font-family: monospace;
                        font-size: 14px;
                        z-index: 10;
                        pointer-events: none;
                    }}
                </style>
            </head>
            <body>
                 <div id="ruler-bottom">Width: --</div>
                 <div id="ruler-left">Height: --</div>

                 <model-viewer 
                    id="viewer"
                    src="data:model/gltf-binary;base64,{b64_data}" 
                    camera-controls 
                    auto-rotate
                    shadow-intensity="1"
                    camera-orbit="45deg 55deg 105%"
                    alt="A 3D model of a cookie cutter">
                </model-viewer>
                
                <div id="controls">
                    <h3>Preview Settings</h3>
                    
                    <div class="control-group">
                        <label>Model Color</label>
                        <select id="modelColor" onchange="updateModelColor()">
                            <option value="1,0,0,1">Red</option>
                            <option value="0.25,0.41,0.88,1">Blue</option>
                            <option value="0,1,0,1">Green</option>
                            <option value="1,1,0,1">Yellow</option>
                            <option value="1,1,1,1">White</option>
                            <option value="0.08,0.08,0.08,1">Black</option>
                            <option value="0.5,0,0.5,1">Purple</option>
                            <option value="1,0.65,0,1">Orange</option>
                        </select>
                    </div>

                    <div class="control-group">
                        <label>Background</label>
                        <select id="bgColor" onchange="updateBgColor()">
                            <option value="#333333">Dark Gray</option>
                            <option value="#ffffff">White</option>
                            <option value="#000000">Black</option>
                            <option value="#e0f7fa">Light Blue</option>
                        </select>
                    </div>

                    <div class="control-group">
                        <label>Units</label>
                        <select id="units" onchange="updateUnits()">
                            <option value="mm">Millimeters</option>
                            <option value="in">Inches</option>
                        </select>
                    </div>
                    
                    <p class="help">Left Click to Rotate<br>Scroll to Zoom<br>Right Click to Pan</p>
                </div>

                <script>
                    const modelViewer = document.querySelector("#viewer");
                    const controls = document.querySelector("#controls");
                    
                    const widthMM = {width_mm};
                    const heightMM = {height_mm};

                    // Prevent model viewer from catching events on the controls
                     ['mousedown', 'touchstart', 'pointerdown'].forEach(evt => {{
                        controls.addEventListener(evt, (e) => {{
                            e.stopPropagation();
                        }});
                    }});
                    
                    function updateUnits() {{
                        const unit = document.getElementById("units").value;
                        const wLabel = document.getElementById("ruler-bottom");
                        const hLabel = document.getElementById("ruler-left");
                        
                        if (unit === "mm") {{
                            wLabel.textContent = `Width: ${{widthMM.toFixed(1)}} mm`;
                            hLabel.textContent = `Height: ${{heightMM.toFixed(1)}} mm`;
                        }} else {{
                            // 1 mm = 0.0393701 in
                            const wIn = widthMM * 0.0393701;
                            const hIn = heightMM * 0.0393701;
                            wLabel.textContent = `Width: ${{wIn.toFixed(2)}} "`;
                            hLabel.textContent = `Height: ${{hIn.toFixed(2)}} "`;
                        }}
                    }}

                    function updateModelColor() {{
                        const colorStr = document.getElementById("modelColor").value;
                        const rgba = colorStr.split(',').map(Number);
                        
                        // Access the material of the loaded model
                        if (modelViewer.model && modelViewer.model.materials.length > 0) {{
                            const material = modelViewer.model.materials[0];
                            material.pbrMetallicRoughness.setBaseColorFactor(rgba);
                        }}
                    }}

                    function updateBgColor() {{
                        const color = document.getElementById("bgColor").value;
                        document.body.style.backgroundColor = color;
                    }}

                    // Set initial color when model loads
                    modelViewer.addEventListener('load', () => {{
                        updateModelColor();
                        updateUnits(); // Init rulers
                    }});
                </script>
            </body>
            </html>
            """
            
            # Write to temp file
            fd, path = tempfile.mkstemp(suffix=".html")
            with os.fdopen(fd, 'w') as f:
                f.write(html_content)
                
            webbrowser.open('file://' + path)
            
        except Exception as e:
             self.status_label.configure(text=f"Browser Preview failed: {str(e)}", text_color="red")

    def save_stl(self):
        if self.generated_mesh is None:
            return
        
        # Default filename
        initial_name = os.path.basename(self.input_file_path) + ".stl" if self.input_file_path else "cookie_cutter.stl"
        
        save_path = filedialog.asksaveasfilename(
            defaultextension=".stl",
            filetypes=[("STL Files", "*.stl")],
            initialfile=initial_name,
            title="Save Cookie Cutter"
        )
        
        if save_path:
            try:
                self.generated_mesh.export(save_path)
                self.status_label.configure(text=f"Saved to {os.path.basename(save_path)}", text_color="green")
            except Exception as e:
                self.status_label.configure(text=f"Save failed: {str(e)}", text_color="red")

if __name__ == "__main__":
    app = CookieCutterApp()
    app.mainloop()
