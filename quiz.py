from flask import Flask, render_template
from flask_bootstrap import Bootstrap5

# test data
# Eventually will have questions and answers stored in a list of lists
# 'B' accessed like this quiz_data[1][1]
# append() will be used to add [question, answer]
quiz_data = [[1, 'A'], [2, 'B'], [3, 'C']]

app = Flask(__name__)
bootstrap = Bootstrap5(app)

@app.route("/quiz", methods=["GET"])
def quiz_page():
    current_card = 0
    return render_template("quiz.html")