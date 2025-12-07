@echo off
echo Creating virtual environment...
python -m venv venv

echo Activating virtual environment...
call venv\Scripts\activate

echo Installing dependencies...
pip install -r requirements.txt

echo **************************************
echo INSTALLATION COMPLETE!
echo To run the app:
echo venv\Scripts\activate
echo python main.py
echo **************************************
pause
