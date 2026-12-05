@echo off
chcp 65001 >nul
title Tri-Photos - Etape 1 : recherche des doublons (simulation)

REM =====================================================================
REM  CONFIGURATION : adaptez cette ligne si vos photos sont ailleurs
REM =====================================================================
set SOURCE=E:\Images
REM =====================================================================

echo.
echo  TRI-PHOTOS - RECHERCHE DES DOUBLONS (SIMULATION)
echo  Dossier analyse : %SOURCE%
echo.
echo  Le script va chercher les doublons et afficher la liste.
echo  AUCUN fichier ne sera modifie.
echo.
echo  Astuce : pour chercher aussi les photos similaires (plus lent),
echo  ajoutez --quasi-doublons a la ligne python ci-dessous.
echo.
pause

python "%~dp0dedoublonne_photos.py" "%SOURCE%"

echo.
echo  Simulation terminee. Consultez la liste ci-dessus.
echo  Pour mettre les doublons de cote : lancez "2-supprimer-doublons.bat"
echo.
pause
