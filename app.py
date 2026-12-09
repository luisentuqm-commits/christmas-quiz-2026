from flask import Flask, render_template
from flask_socketio import SocketIO
import qrcode
import os

# Create Flask application
app = Flask(__name__)
app.config["SECRET_KEY"] = "christmas-quiz-2026"

# Enable real-time communication
socketio = SocketIO(app, cors_allowed_origins="*")

# Main page for the presenter
@app.route("/")
def index():
    return render_template("index.html")


# Test route
@app.route("/test")
def test():
    return "Christmas Quiz Server is running!"


if __name__ == "__main__":
    print("Starting Christmas Quiz Server...")
    socketio.run(
        app,
        host="0.0.0.0",
        port=5000,
        debug=True,
        allow_unsafe_werkzeug=True
    )

