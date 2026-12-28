@echo off
REM ==============================================================================
REM Script: run_all_vivado_sims.bat
REM Project: Approximate Negation Circuits for Image Edge Detection (Phase 2)
REM Tool: Xilinx Vivado 2024.1 (xvlog, xelab, xsim)
REM ==============================================================================

echo ==================================================================
echo   PHASE 2: VIVADO RTL SIMULATION SUITE
echo ==================================================================

set "VIVADO_BIN=C:\Xilinx\Vivado\2024.1\bin"
set "MINGW_BIN=C:\Xilinx\Vivado\2024.1\tps\mingw\9.3.0\win64.o\nt\bin"
set "PATH=%MINGW_BIN%;%VIVADO_BIN%;C:\Xilinx\Vivado\2024.1\lib\win64.o;%PATH%"

cd /d "%~dp0"

echo.
echo [1/3] Compiling and Simulating Negation Arithmetic Circuits (tb_negation_circuits)...
call "%VIVADO_BIN%\xvlog.bat" ..\rtl\neg_exact.v ..\rtl\neg_ones_cpl.v ..\rtl\neg_tcn.v ..\rtl\neg_ctcn.v ..\tb\tb_negation_circuits.v
if %errorlevel% neq 0 (
    echo [ERROR] xvlog compilation failed for tb_negation_circuits!
    exit /b %errorlevel%
)
call "%VIVADO_BIN%\xelab.bat" -top tb_negation_circuits -snapshot snap_negation -R
if %errorlevel% neq 0 (
    echo [ERROR] Simulation failed for tb_negation_circuits!
    exit /b %errorlevel%
)

echo.
echo [2/3] Compiling and Simulating Sobel Convolvers (tb_sobel_gradients)...
call "%VIVADO_BIN%\xvlog.bat" ..\rtl\sobel_gx.v ..\rtl\sobel_gy.v ..\tb\tb_sobel_gradients.v
if %errorlevel% neq 0 (
    echo [ERROR] xvlog compilation failed for tb_sobel_gradients!
    exit /b %errorlevel%
)
call "%VIVADO_BIN%\xelab.bat" -top tb_sobel_gradients -snapshot snap_sobel -R
if %errorlevel% neq 0 (
    echo [ERROR] Simulation failed for tb_sobel_gradients!
    exit /b %errorlevel%
)

echo.
echo [3/3] Compiling and Simulating Top-Level Edge Detector Architecture (tb_edge_detector_top)...
call "%VIVADO_BIN%\xvlog.bat" ..\rtl\sobel_gx.v ..\rtl\sobel_gy.v ..\rtl\neg_exact.v ..\rtl\neg_ones_cpl.v ..\rtl\neg_tcn.v ..\rtl\neg_ctcn.v ..\rtl\abs_val.v ..\rtl\edge_magnitude.v ..\rtl\norm_output.v ..\rtl\edge_detector_top.v ..\tb\tb_edge_detector_top.v
if %errorlevel% neq 0 (
    echo [ERROR] xvlog compilation failed for tb_edge_detector_top!
    exit /b %errorlevel%
)
call "%VIVADO_BIN%\xelab.bat" -top tb_edge_detector_top -snapshot snap_top -R
if %errorlevel% neq 0 (
    echo [ERROR] Simulation failed for tb_edge_detector_top!
    exit /b %errorlevel%
)

echo.
echo ==================================================================
echo   ALL VIVADO RTL SIMULATIONS COMPLETED SUCCESSFULLY! [100%% PASS]
echo ==================================================================

