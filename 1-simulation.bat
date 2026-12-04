@echo off
chcp 65001 >nul
title Tri-Photos - Etape 1 : simulation

REM =====================================================================
REM  CONFIGURATION : adaptez ces deux lignes si vos photos sont ailleurs
REM =====================================================================
set SOURCE=E:\Images
set DEST=E:\Images_Triee
REM =====================================================================

echo.
echo  TRI-PHOTOS - SIMULATION (aucun fichier ne sera modifie)
echo  Source      : %SOURCE%
echo  Destination : %DEST%
echo.
echo  Le script va afficher ce qu'il ferait : doublons trouves,
echo  classement par date et lieu. Aucune modification du disque.
echo.
pause

python "%~dp0organise_photos.py" "%SOURCE%" "%DEST%" --lieux --dossiers-originaux

echo.
echo  Simulation terminee. Consultez la liste ci-dessus.
echo  Etape suivante : lancez "2-trier-en-copie.bat"
echo.
pause
