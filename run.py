# run.py
from app import create_app

app = create_app()

if __name__ == '__main__':
    # Al usar host='0.0.0.0' abres el servidor a tu red local
    app.run(host='127.0.0.1', port=5000, debug=False)
