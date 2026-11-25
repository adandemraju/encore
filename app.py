from flask import Flask
from db import get_db_connection

app = Flask(__name__)

@app.route("/")
def home():
    return "Welcome to Encore!"

@app.route("/artists")
def artists():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM artist")
    artists = cursor.fetchall()

    cursor.close()
    conn.close()

    return artists

if __name__ == "__main__":
    app.run(debug=True)