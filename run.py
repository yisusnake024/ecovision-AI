"""Punto de entrada de EcoVision AI."""
import os

from dotenv import load_dotenv

load_dotenv()

from app import create_app

app = create_app(os.environ.get("FLASK_CONFIG", "development"))

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    # En Windows el reloader duplica procesos y puede dejar el puerto 5000 en estado inconsistente.
    use_reloader = os.environ.get("FLASK_USE_RELOADER", "false").lower() in ("1", "true", "yes")
    print(f"EcoVision AI: http://127.0.0.1:{port}")
    app.run(host="0.0.0.0", port=port, debug=app.debug, use_reloader=use_reloader)
