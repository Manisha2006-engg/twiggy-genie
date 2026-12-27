
const API_URL = "http://127.0.0.1:8000/agent/chat";

// Temporary testing user ID
const USER_ID = "f3fa9621-0367-4fa2-bc50-5940efa0cc0d";

const chatForm = document.getElementById("chatForm");
const userInput = document.getElementById("userMessage");
const chatMessages = document.getElementById("chatMessages");
const sendButton = document.getElementById("sendButton");

function addMessage(message, sender) {
    const messageDiv = document.createElement("div");
    messageDiv.className = `message ${sender}`;
    messageDiv.textContent = message;

    chatMessages.appendChild(messageDiv);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

chatForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    const message = userInput.value.trim();

    if (!message) return;

    addMessage(message, "user");
    userInput.value = "";
    sendButton.disabled = true;
    sendButton.textContent = "Thinking...";

    try {
        const response = await fetch(API_URL, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                user_id: USER_ID,
                message: message
            })
        });

        if (!response.ok) {
            throw new Error(`Server error: ${response.status}`);
        }

        const data = await response.json();

        addMessage(data.response, "genie");

    } catch (error) {
        console.error(error);
        addMessage(
            "Sorry! I couldn't connect to Twiggy Genie. Please check whether the backend server is running.",
            "genie"
        );
    } finally {
        sendButton.disabled = false;
        sendButton.textContent = "Send ➤";
        userInput.focus();
    }
});
