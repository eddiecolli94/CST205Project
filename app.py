from flask import Flask, render_template, request, redirect, url_for
from werkzeug.utils import secure_filename
import sqlite3
import os
import uuid


decks_db = "decks.db"
connection = sqlite3.connect(decks_db)
connection.execute("PRAGMA foreign_keys = ON")
cursor = connection.cursor()

os.makedirs("static/uploads", exist_ok=True)

cursor.execute("""CREATE TABLE IF NOT EXISTS Decks(
                    deck_id INTEGER PRIMARY KEY,
                    title TEXT NOT NULL UNIQUE
                );
""")

cursor.execute("""
            CREATE TABLE IF NOT EXISTS Flashcards(
            flashcard_id INTEGER PRIMARY KEY,
            deck_id INTEGER NOT NULL,
            question TEXT NOT NULL,
            answer TEXT NOT NULL,
            image TEXT,

            FOREIGN KEY(deck_id) REFERENCES Decks (deck_id)
        );
""")

cursor.execute("""
    SELECT name
    FROM sqlite_master
    WHERE type = 'table';
""")

print(cursor.fetchall())

connection.commit()
connection.close()

app = Flask(__name__)

@app.route("/", methods=["GET"])
def home_page():
    return render_template("home.html")

@app.route("/create_deck", methods=["GET", "POST"])
def create_deck():
    if request.method == "POST":

        # Get information from the form
        deck_title = request.form.get("deck-title")
        questions = request.form.getlist("question")
        answers = request.form.getlist("answer")
        uploaded_images = request.files.getlist("image")

        # Make sure the flashcard fields match
        if not questions or not (
            len(questions) == len(answers) == len(uploaded_images)
        ):
            return "Invalid flashcard data", 400

        if not deck_title or not deck_title.strip():
            return "Deck title is required", 400

        # Connect to the database
        connection = sqlite3.connect(decks_db)
        connection.execute("PRAGMA foreign_keys = ON")
        cursor = connection.cursor()

        # Check if the deck title already exists
        cursor.execute("""
            SELECT deck_id FROM Decks
            WHERE title = ?
        """, (deck_title,))

        existing_deck = cursor.fetchone()

        if existing_deck:
            connection.close()

            return render_template(
                "create_deck.html",
                error="A deck with this title already exists. Please choose a unique title.",
                deck_title=deck_title
            ), 400

        saved_paths = []

        try:
            # Create the deck
            cursor.execute("""
                INSERT INTO Decks (title)
                VALUES (?)
            """, (deck_title,))

            new_deck_id = cursor.lastrowid

            # Loop through each flashcard
            for question, answer, uploaded_image in zip(
                questions, answers, uploaded_images
            ):

                image = None

                # Save image if one was uploaded
                if uploaded_image and uploaded_image.filename:

                    folder = "static/uploads"

                    filename = (
                        str(uuid.uuid4()) + "_" +
                        secure_filename(uploaded_image.filename)
                    )

                    path = os.path.join(folder, filename)

                    saved_paths.append(path)
                    uploaded_image.save(path)

                    image = filename

                # Insert flashcard into database
                cursor.execute("""
                    INSERT INTO Flashcards
                    (deck_id, question, answer, image)
                    VALUES (?, ?, ?, ?)
                """, (new_deck_id, question, answer, image))

            # Save all database changes
            connection.commit()

        except Exception:
            connection.rollback()

            # Remove uploaded files if saving fails
            for path in saved_paths:
                if os.path.exists(path):
                    os.remove(path)

            raise

        finally:
            connection.close()

        return redirect(url_for("home_page"))

    return render_template("create_deck.html")

@app.route("/quiz", methods=["GET"])
def quiz_page():
    connection = sqlite3.connect(decks_db)
    cursor = connection.cursor()

    cursor.execute("""
        SELECT question, answer, image
        FROM Flashcards
    """)

    cards = cursor.fetchall()
    connection.close()

    return render_template("quiz.html", cards=cards)

if __name__ == "__main__":
    app.run(debug=True)
