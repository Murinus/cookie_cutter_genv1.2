@echo off
echo Installing requirements...
pip install -r requirements.txt

echo Cleaning previous builds...
rmdir /s /q build
rmdir /s /q dist

echo Building Executable...
pyinstaller --noconfirm --onefile --windowed --name "CookieCutterGen" --add-data "star.svg;." --collect-all customtkinter --collect-all mapbox_earcut --collect-all lxml --hidden-import="PIL" --hidden-import="skimage" --hidden-import="skimage.measure" --hidden-import="shapely" --hidden-import="trimesh" --hidden-import="lxml" gui.py

echo Build complete. Executable is in the dist folder.
