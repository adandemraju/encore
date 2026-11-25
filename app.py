from flask import Flask
from db import query_all

app = Flask(__name__)

@app.route("/")
def home():
    return "Welcome to Encore!"

@app.route("/artists")
def artists():
    return query_all("SELECT artist_id, name, mbid FROM artist ORDER BY artist_id")

if __name__ == "__main__":
    # Port 5001: macOS AirPlay Receiver occupies port 5000.
    app.run(debug=True, port=5001)
