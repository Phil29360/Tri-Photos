@echo off
chcp 65001 >nul
title Tri-Photos - Etape 3 : tri definitif

REM =====================================================================
REM  CONFIGURATION : adaptez ces deux lignes si vos photos sont ailleurs
REM =====================================================================
set SOURCE=E:\Images
set DEST=E:\Images_Triee
REM =====================================================================

echo.
echo  TRI-PHOTOS - TRI DEFINITIF (deplacement)
echo  Source      : %SOURCE%
echo  Destination : %DEST%
echo.
echo  ATTENTION : les photos seront DEPLACEES (plus de copie).
echo  - Les doublons iront dans %SOURCE%\_doublons (a vider apres verification)
echo  - Les photos partiront vers %DEST%
echo  Ne lancez cette etape que si l'etape 2 vous a satisfait.
echo.
choice /C ON /M "Continuer [O]ui ou [N]on"
if errorlevel 2 goto :fin

python "%~dp0organise_photos.py" "%SOURCE%" "%DEST%" --apply --lieux --dossiers-originaux

echo.
echo  Termine. Vous pouvez maintenant vider %SOURCE%\_doublons
echo  apres verification, puis supprimer %SOURCE%
echo.
:fin
pause
