@echo off
REM Cree YKWHex.exe (un seul fichier, sans fenetre noire) a partir de ykwhex.py.
REM Prerequis : Python installe. Garde tous les fichiers du paquet ensemble dans ce dossier.
python -m pip install --upgrade cryptography pyinstaller
if errorlevel 1 goto erreur
pyinstaller --onefile --noconsole --name YKWHex --icon "theme\icon.ico" --add-data "theme;theme" --add-data "lang;lang" --hidden-import ywtheme --hidden-import ywi18n --add-data "lang_ui.json;." --add-data "yw2_data.json;." --add-data "yw1_data.json;." --add-data "lang_yw1;lang_yw1" --add-data "yw3_data.json;." --add-data "lang_yw3;lang_yw3" --hidden-import ywkey --hidden-import yw3gui --hidden-import yw3save --hidden-import yw1gui --hidden-import yw1save ykwhex.py
if errorlevel 1 goto erreur
echo.
echo Termine : le programme se trouve dans dist\YKWHex.exe
pause
exit /b 0
:erreur
echo.
echo Une erreur est survenue. Envoie-moi le message ci-dessus.
pause
exit /b 1
