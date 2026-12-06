from backend import create_app
import os

app = create_app()

if __name__ == "__main__":
    if __name__ == "__main__":
        debug_mode = os.environ.get("FLASK_DEBUG", "0").lower() in ("1", "true", "yes")
        app.run(debug=debug_mode)