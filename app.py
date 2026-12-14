from flask import Flask, render_template, request, redirect, url_for, send_file
from gtts import gTTS
from io import BytesIO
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
                    title TEXT NOT NULL UNIQUE,
                    high_score INTEGER DEFAULT 0
                );
""")

# Update existing Decks table if high_score is missing
cursor.execute("PRAGMA table_info(Decks)")
columns = [column[1] for column in cursor.fetchall()]

if "high_score" not in columns:
    cursor.execute("""
        ALTER TABLE Decks
        ADD COLUMN high_score INTEGER DEFAULT 0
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
    connection = sqlite3.connect(decks_db)
    cursor = connection.cursor()

    cursor.execute("""
        SELECT deck_id, title
        FROM Decks
    """)
    decks = cursor.fetchall()

    cursor.execute(""" 
        SELECT title, high_score
        FROM Decks
        ORDER BY high_score DESC
        LIMIT 1
    """)
    best_deck = cursor.fetchone()
  
    connection.close()
    return render_template("home.html", decks=decks, best_deck=best_deck)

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

#access the edit page for a specific deck
#since their is only one it should be edit_deck/1
@app.route("/edit_deck/<int:deck_id>", methods=["GET", "POST"])
def edit_deck(deck_id):
    connection = sqlite3.connect(decks_db)
    connection.execute("PRAGMA foreign_keys = ON")
    cursor = connection.cursor()

# requsts the previous cards details
#user can edit the detail and name of the deck
    if request.method == "POST":
        deck_title = request.form.get("deck-title")
        questions = request.form.getlist("question")
        answers = request.form.getlist("answer")
        flashcard_ids = request.form.getlist("flashcard_id")
        uploaded_images = request.files.getlist("image")
        delete_cards = request.form.getlist("delete_card")

        if not deck_title or not deck_title.strip():
            connection.close()
            return "Deck title is required", 400

        cursor.execute("""
            SELECT deck_id
            FROM Decks
            WHERE title = ? AND deck_id != ?
        """, (deck_title, deck_id))

        if cursor.fetchone():
            connection.close()
            return "A deck with this title already exists", 400

        cursor.execute("""
            UPDATE Decks
            SET title = ?
            WHERE deck_id = ?
        """, (deck_title, deck_id))

        for i in range(len(flashcard_ids)):
            card_id = flashcard_ids[i]

            if card_id in delete_cards:
                cursor.execute("""
                    DELETE FROM Flashcards
                    WHERE flashcard_id = ? AND deck_id = ?
                """, (card_id, deck_id))

            else:
                question = questions[i]
                answer = answers[i]
                image = uploaded_images[i]

                if image and image.filename:
                    filename = (
                        str(uuid.uuid4()) + "_" +
                        secure_filename(image.filename)
                    )

                 #user can change image in the flashcard 
                    path = os.path.join("static/uploads", filename)
                    image.save(path)

                    cursor.execute("""
                        UPDATE Flashcards
                        SET question = ?, answer = ?, image = ?
                        WHERE flashcard_id = ? AND deck_id = ?
                    """, (
                        question,
                        answer,
                        filename,
                        card_id,
                        deck_id
                    ))

                else:
                    cursor.execute("""
                        UPDATE Flashcards
                        SET question = ?, answer = ?
                        WHERE flashcard_id = ? AND deck_id = ?
                    """, (
                        question,
                        answer,
                        card_id,
                        deck_id
                    ))

        connection.commit()
        connection.close()

        return redirect(url_for("home_page"))

    cursor.execute("""
        SELECT title
        FROM Decks
        WHERE deck_id = ?
    """, (deck_id,))

    deck = cursor.fetchone()

    cursor.execute("""
        SELECT flashcard_id, question, answer, image
        FROM Flashcards
        WHERE deck_id = ?
    """, (deck_id,))

    cards = cursor.fetchall()
    connection.close()

    if not deck:
        return "Deck not found", 404

    return render_template(
        "edit_deck.html",
        deck_id=deck_id,
        deck_title=deck[0],
        cards=cards
    )


@app.route("/delete_deck/<int:deck_id>", methods=["POST"])
def delete_deck(deck_id):
    connection = sqlite3.connect(decks_db)
    connection.execute("PRAGMA foreign_keys = ON")
    cursor = connection.cursor()

    cursor.execute("""
        DELETE FROM Flashcards
        WHERE deck_id = ?
    """, (deck_id,))

    cursor.execute("""
        DELETE FROM Decks
        WHERE deck_id = ?
    """, (deck_id,))

    connection.commit()
    connection.close()

    return redirect(url_for("home_page"))

# Edward
# Page where user will select a deck of notecards to test on
@app.route("/select_deck")
def select_deck():
    # connects to the SQLite database file that reads and writes the decks
    connection  = sqlite3.connect(decks_db)
    # allows us to execute SQL commands on the database
    cursor = connection.cursor()
    # SQL query
    cursor.execute("""
        SELECT deck_id, title
        FROM Decks
    """)
    # runs the query
    # Here we are creating touples of every deck's id and title and
    # storing it in a list
    decks = cursor.fetchall()
    # closes our connection to the database
    connection.close()
    # creates the page
    return render_template("select_deck.html", decks=decks)


# Edward
# The quiz page will take the selected deck and 
@app.route("/quiz/<int:deck_id>", methods=["GET", "POST"])
def quiz_page(deck_id):
    # connect to SQLite database file
    connection = sqlite3.connect(decks_db)
    # allows us to execute SQL commands
    cursor = connection.cursor()
    # This part is for returning the score you got to the home page
    if request.method == "POST":
        # receive score using Flask and cast to int since we get a character/string
        score = int(request.form.get("score"))
        # SQL query for high scores
        cursor.execute("""
            SELECT high_score
            FROM Decks
            WHERE deck_id = ?
        """, (deck_id,))
        # fetchone grabs the first value which is our high score. 
        # returns a tuple and we only need the first value. 
        high_score = cursor.fetchone()[0]
        # updates the high score
        if score > high_score:
            cursor.execute("""
                UPDATE Decks
                SET high_score = ?
                WHERE deck_id = ?
            """, (score, deck_id))
            # saves our changes to the database file
            connection.commit()
        # closes the database file
        connection.close()
        # redirects the user back to the home page
        return redirect(url_for("home_page"))
    # query for getting questions out of the deck
    cursor.execute("""
        SELECT question, answer, image
        FROM Flashcards
        WHERE deck_id = ?
    """, (deck_id,))
    # gets all the questions and answers (images not implemented yet) and
    # stores them in a list
    cards = cursor.fetchall()
    # close database file
    connection.close()
    # makes the page
    return render_template("quiz.html", cards=cards, deck_id=deck_id)

@app.route("/text_to_speech", methods=["POST"])
def text_to_speech():
    #get question from the quiz page
    question = request.form.get("question", "").strip()

    if not question:
        return "No question provided", 400

    try:
        #convert question into speech
        tts = gTTS(text=question, lang="en")

        #store audio temp in memory
        audio = BytesIO()
        tts.write_to_fp(audio)

        #return to beginning of the audoi
        audio.seek(0)

        #send the audio to the browser
        return send_file(audio, mimetype="audio/mpeg")
    except Exception as e:
        print("Text to spech error: ", e)
        return "Unable to generate audio", 500


if __name__ == "__main__":
    app.run(debug=True)
