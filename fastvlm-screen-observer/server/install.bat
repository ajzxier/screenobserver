@echo off
echo Installing Python dependencies for FastVLM Screen Observer Backend...
echo.

echo Upgrading pip...
python -m pip install --user --upgrade pip

echo.
echo Installing requirements...
pip install --user -r requirements.txt

echo.
echo Installation complete!
pause