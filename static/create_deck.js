let flashcardCount = 1;

const addButton = document.getElementById("add-flashcard");

addButton.addEventListener("click", function () {
    flashcardCount++;

    const newFlashcard = document.createElement("section");

    newFlashcard.className = "flashcard";

    newFlashcard.innerHTML = `
        <h2>Flashcard ${flashcardCount}</h2>

        <label for="question-${flashcardCount}">Question</label>
        <textarea id="question-${flashcardCount}"
                  name="question" required></textarea>

        <label for="image-${flashcardCount}">Image (Optional)</label>
        <input type="file"
               id="image-${flashcardCount}"
               name="image" accept="image/*">

        <label for="answer-${flashcardCount}">Answer</label>
        <textarea id="answer-${flashcardCount}"
                  name="answer" required></textarea>
    `;

    addButton.before(newFlashcard);
});