@echo off
chcp 65001 >nul
title Tri-Photos - Etape 2 : tri en copie

REM =====================================================================
REM  CONFIGURATION : adaptez ces deux lignes si vos photos sont ailleurs
REM =====================================================================
set SOURCE=E:\Images
set DEST=E:\Images_Triee
REM =====================================================================

echo.
echo  TRI-PHOTOS - TRI EN COPIE
echo  Source      : %SOURCE%
echo  Destination : %DEST%
echo.
echo  Les doublons seront deplaces vers %SOURCE%\_doublons
echo  Les photos seront COPIEES (originaux intacts) vers %DEST%
echo  classees par annee / date / lieu.
echo.
choice /C ON /M "Continuer [O]ui ou [N]on"
if errorlevel 2 goto :fin

python "%~dp0organise_photos.py" "%SOURCE%" "%DEST%" --copier --apply --lieux --dossiers-originaux

echo.
echo  Termine. Verifiez le contenu de %DEST%
echo  Lorsque tout vous convient : lancez "3-trier-definitif.bat"
echo.
:fin
pause
