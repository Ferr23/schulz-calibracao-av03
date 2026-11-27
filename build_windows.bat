@echo off
REM Execute este arquivo no Windows, dentro da pasta entrega-04.
python -m pip install -r requirements.txt
if errorlevel 1 exit /b 1
python -m PyInstaller --noconfirm --clean --onefile --windowed --name Schulz_Calibracao --add-data "03_banco.sql;." --add-data "DejaVuSans.ttf;." 07_gerador_certificado.py
if errorlevel 1 exit /b 1
echo Executavel criado em dist\Schulz_Calibracao.exe
