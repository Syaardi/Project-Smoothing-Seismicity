from cx_Freeze import setup, Executable

setup(
    name="Smoothing Seismicity",
    version="1.0",
    description="Smoothing Seismicity Created by Ard",
    executables=[Executable("main.py", base="Win32GUI")]
)
