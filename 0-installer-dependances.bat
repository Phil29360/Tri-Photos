@echo off
chcp 65001 >nul
title Tri-Photos - Etape 0 : installation des dependances

echo.
echo  TRI-PHOTOS - INSTALLATION DES DEPENDANCES (pillow et numpy)
echo.
echo  Remarque : si la commande "pip" est bloquee par une strategie de
echo  controle d'application, on utilise "python -m pip" qui passe
echo  generalement sans probleme.
echo.

where python >nul 2>nul
if errorlevel 1 goto :paspython

echo  Python detecte :
python --version
echo.

echo  Tentative 1 : python -m pip install --user pillow numpy
echo.
python -m pip install --user pillow numpy
if not errorlevel 1 goto :verif

echo.
echo  Tentative 2 : py -m pip install --user pillow numpy
echo.
py -m pip install --user pillow numpy
if not errorlevel 1 goto :verif

echo.
echo  Les deux tentatives ont echoue. Causes possibles :
echo   - Politique d'application trop restrictive (PC professionnel :
echo     contactez votre service informatique).
echo   - Smart App Control actif : Parametres ^> Confidentialite et securite
echo     ^> Securite Windows ^> Controle des applications et du navigateur.
echo   - Python mal installe : reinstallez-le en cochant "Add python.exe to PATH".
echo.
pause
exit /b 1

:paspython
echo  Python est introuvable dans le PATH.
echo  Installez-le depuis https://www.python.org/downloads/
echo  en cochant bien "Add python.exe to PATH" a l'installation.
echo.
pause
exit /b 1

:verif
echo.
echo  Verification...
python -c "import PIL, numpy; print('OK : pillow et numpy sont installes. Vous pouvez lancer 1-simulation.bat')"
if errorlevel 1 (
    echo  La verification a echoue. Essayez manuellement dans PowerShell :
    echo     python -m pip install pillow numpy
    pause
    exit /b 1
)
echo.
pause
