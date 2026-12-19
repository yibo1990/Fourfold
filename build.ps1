$ErrorActionPreference = 'Stop'
python -m pip install -r requirements.txt pyinstaller==6.21.0
if ($LASTEXITCODE) { throw 'Dependency installation failed' }
python -m unittest -v
if ($LASTEXITCODE) { throw 'Tests failed' }
python -m PyInstaller --onefile --windowed --name Fourfold --noconfirm app.py
if ($LASTEXITCODE) { throw 'Packaging failed' }
python -c "import subprocess; subprocess.run(['dist/Fourfold.exe','--smoke-test'],check=True,timeout=90)"
if ($LASTEXITCODE) { throw 'Startup check failed' }
Compress-Archive -Path dist/Fourfold.exe,LICENSE,README.md,CHANGELOG.md,preview.png -DestinationPath dist/Fourfold-Windows-x64.zip -Force
(Get-FileHash dist/Fourfold-Windows-x64.zip).Hash + '  Fourfold-Windows-x64.zip' | Set-Content dist/SHA256SUMS.txt -Encoding ascii
