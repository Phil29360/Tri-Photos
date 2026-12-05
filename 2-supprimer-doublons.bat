@echo off
chcp 65001 >nul
title Tri-Photos - Etape 2 : mise de cote des doublons

REM =====================================================================
REM  CONFIGURATION : adaptez cette ligne si vos photos sont ailleurs
REM =====================================================================
set SOURCE=E:\Images
REM =====================================================================

echo.
echo  TRI-PHOTOS - MISE DE COTE DES DOUBLONS
echo  Dossier analyse : %SOURCE%
echo.
echo  ATTENTION : les doublons seront DEPLACES vers %SOURCE%\_doublons
echo  (ils ne sont PAS supprimes : vous verifierez avant de vider ce dossier).
echo  Ne lancez cette etape qu'apres avoir examine la simulation (etape 1).
echo.
choice /C ON /M "Continuer [O]ui ou [N]on"
if errorlevel 2 goto :fin

python "%~dp0dedoublonne_photos.py" "%SOURCE%" --apply

echo.
echo  Termine. Verifiez le contenu de %SOURCE%\_doublons
echo  puis videz ce dossier lorsque tout vous convient.
echo.
:fin
pause
