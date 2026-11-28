const API_URL = "http://127.0.0.1:8000/chat";

const questionInput = document.getElementById("question");
const sendButton = document.getElementById("send-question");
const answerBox = document.getElementById("chat-answer");

async function sendQuestion() {
    const question = questionInput.value.trim();

    if (!question) {
        answerBox.textContent = "Veuillez saisir une question.";
        return;
    }

    sendButton.disabled = true;
    answerBox.textContent = "Recherche en cours...";

    try {
        const response = await fetch(API_URL, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                question: question
            })
        });

        if (!response.ok) {
            throw new Error(`HTTP error: ${response.status}`);
        }

        const data = await response.json();

    answerBox.innerHTML = DOMPurify.sanitize(
        marked.parse(data.answer)
);

    } catch (error) {
        console.error(error);
        answerBox.textContent = "Impossible de contacter l'assistant.";

    } finally {
        sendButton.disabled = false;
    }
}

sendButton.addEventListener("click", sendQuestion);