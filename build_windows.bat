pip install -r requirements.txt || exit /b 1
pyinstaller --noconfirm --onefile --noconsole --name FAU1 --add-data "models/leve.onnx;models" app/fau1.py
