from flask import Flask, render_template, request, jsonify
import json

app = Flask(__name__)

SAVE_FILE = "drawing.json"


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/save", methods=["POST"])
def save_drawing():

    # Receive JSON from JavaScript
    data = request.get_json()

    # Get the matrix
    matrix = data["matrix"]

    # Save matrix to drawing.json.
    # "w" overwrites the previous save.
    with open(SAVE_FILE, "w") as file:
        json.dump(matrix, file)

    return jsonify({
        "success": True
    })


if __name__ == "__main__":
    app.run(debug=True)