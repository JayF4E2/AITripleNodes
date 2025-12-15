// DOM refs
const box = document.querySelector('#chat-box');
const inp = document.querySelector('#userInput');
const btn = document.querySelector('#sendBtn');

// Init markdown renderer
// marked.setOptions({ breaks: true });

const handleSend = async () => {
    const val = inp.value.trim();
    if (!val) return;

    // Clear input immediately
    inp.value = '';
    toggleInput(false);

    // 1. Show user msg
    addMsg(val, 'user');

    // 2. Temp loader
    // random id needed to remove it later
    const loadId = 'load_' + Math.floor(Math.random() * 10000);
    const loaderHtml = `
        <div id="${loadId}" class="message bot">
            <div class="avatar"><i class="fas fa-cube"></i></div>
            <div class="bubble" style="color:#888">
                <i class="fas fa-circle-notch fa-spin"></i> Thinking...
            </div>
        </div>`;
    
    box.insertAdjacentHTML('beforeend', loaderHtml);
    scrollToBottom();

    try {
        const req = await fetch('/ask', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ question: val })
        });
        
        const res = await req.json();

        // Kill loader
        const loader = document.getElementById(loadId);
        if (loader) loader.remove();

        if (res.error) {
            addMsg("Error: " + res.error, 'bot');
        } else {
            addMsg(res.answer, 'bot');
        }

    } catch (e) {
        console.log("Fetch error:", e); // debug only
        document.getElementById(loadId)?.remove();
        addMsg("Server connection failed.", 'bot');
    }

    toggleInput(true);
    inp.focus();
};

// Helper to push HTML directly
function addMsg(text, type) {
    const isBot = type === 'bot';
    const content = isBot ? marked.parse(text) : text;
    const icon = isBot ? 'fa-cube' : 'fa-user';

    const html = `
        <div class="message ${type}">
            <div class="avatar"><i class="fas ${icon}"></i></div>
            <div class="bubble">${content}</div>
        </div>
    `;

    box.insertAdjacentHTML('beforeend', html);
    scrollToBottom();
}

function scrollToBottom() {
    box.scrollTop = box.scrollHeight;
}

function toggleInput(state) {
    inp.disabled = !state;
    btn.disabled = !state;
}

// Bindings
btn.onclick = handleSend;

inp.onkeypress = (e) => {
    if (e.key === 'Enter') handleSend();
};