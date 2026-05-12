@echo off
title RBA Jupyter
REM Launch JupyterLab in the `rba` conda env and open Untitled.ipynb.
REM We must `conda activate` (not just call jupyter.exe directly) so that
REM the env's Library\bin lands on PATH -- otherwise numpy/MKL DLLs are
REM unfindable and the kernel dies silently on import.
cd /d "%~dp0"
call "%USERPROFILE%\miniforge3\Scripts\activate.bat" rba
jupyter lab riparian_buffer_analyzer.ipynb
