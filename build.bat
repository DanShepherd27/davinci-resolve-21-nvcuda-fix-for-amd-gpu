@echo off
rem Builds build\nvcuda.dll with MSVC (Visual Studio 2019/2022 or Build Tools, "Desktop development with C++").
setlocal
cd /d "%~dp0"
if defined VCINSTALLDIR goto compile
set "VSWHERE=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe"
for /f "usebackq delims=" %%i in (`"%VSWHERE%" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do set "VSDIR=%%i"
if not defined VSDIR goto novs
call "%VSDIR%\VC\Auxiliary\Build\vcvars64.bat" >nul || exit /b 1
:compile
if not exist build mkdir build
cl /nologo /O2 /LD /GS- /W4 src\nvcuda_stub.c /Fobuild\ /Fdbuild\ /link /DEF:src\nvcuda.def /OUT:build\nvcuda.dll /NODEFAULTLIB /ENTRY:DllMain /IMPLIB:build\nvcuda.lib kernel32.lib || exit /b 1
echo Built build\nvcuda.dll
exit /b 0
:novs
echo MSVC not found. Install Visual Studio Build Tools with the "Desktop development with C++" workload.
exit /b 1
