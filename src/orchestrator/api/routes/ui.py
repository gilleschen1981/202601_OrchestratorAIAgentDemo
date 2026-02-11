"""Simple Web UI for testing the Orchestrator."""

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

router = APIRouter(tags=["UI"])

HTML_CONTENT = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Orchestrator Test UI</title>
    <style>
        * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: #f5f5f5;
            height: 100vh;
            display: flex;
            flex-direction: column;
        }
        .header {
            background: #1a73e8;
            color: white;
            padding: 16px 24px;
            display: flex;
            align-items: center;
            gap: 12px;
        }
        .header h1 {
            font-size: 20px;
            font-weight: 500;
        }
        .header .status {
            margin-left: auto;
            font-size: 14px;
            display: flex;
            align-items: center;
            gap: 6px;
        }
        .header .status-dot {
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background: #4caf50;
        }
        .container {
            flex: 1;
            display: flex;
            max-width: 1200px;
            width: 100%;
            margin: 0 auto;
            padding: 20px;
            gap: 20px;
            overflow: hidden;
        }
        .chat-panel {
            flex: 1;
            background: white;
            border-radius: 12px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
            display: flex;
            flex-direction: column;
            overflow: hidden;
        }
        .chat-header {
            padding: 16px 20px;
            border-bottom: 1px solid #e0e0e0;
            font-weight: 500;
        }
        .messages {
            flex: 1;
            padding: 20px;
            overflow-y: auto;
            display: flex;
            flex-direction: column;
            gap: 16px;
        }
        .message {
            max-width: 80%;
            padding: 12px 16px;
            border-radius: 12px;
            line-height: 1.5;
        }
        .message.user {
            background: #1a73e8;
            color: white;
            align-self: flex-end;
            border-bottom-right-radius: 4px;
        }
        .message.assistant {
            background: #f0f0f0;
            align-self: flex-start;
            border-bottom-left-radius: 4px;
        }
        .message.system {
            background: #fff3cd;
            align-self: center;
            font-size: 13px;
            color: #856404;
        }
        .message.error {
            background: #f8d7da;
            color: #721c24;
            align-self: center;
        }
        .intent-info {
            margin-top: 8px;
            padding-top: 8px;
            border-top: 1px solid rgba(0,0,0,0.1);
            font-size: 12px;
            opacity: 0.8;
        }
        .input-area {
            padding: 16px 20px;
            border-top: 1px solid #e0e0e0;
            display: flex;
            gap: 12px;
        }
        .input-area input {
            flex: 1;
            padding: 12px 16px;
            border: 1px solid #ddd;
            border-radius: 24px;
            font-size: 15px;
            outline: none;
        }
        .input-area input:focus {
            border-color: #1a73e8;
        }
        .input-area button {
            padding: 12px 24px;
            background: #1a73e8;
            color: white;
            border: none;
            border-radius: 24px;
            font-size: 15px;
            cursor: pointer;
            transition: background 0.2s;
        }
        .input-area button:hover {
            background: #1557b0;
        }
        .input-area button:disabled {
            background: #ccc;
            cursor: not-allowed;
        }
        .side-panel {
            width: 320px;
            display: flex;
            flex-direction: column;
            gap: 16px;
        }
        .panel {
            background: white;
            border-radius: 12px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
            padding: 16px;
        }
        .panel h3 {
            font-size: 14px;
            font-weight: 500;
            margin-bottom: 12px;
            color: #666;
        }
        .intent-list {
            display: flex;
            flex-direction: column;
            gap: 8px;
            flex: 1;
            overflow-y: auto;
        }
        .intent-item {
            padding: 8px 12px;
            background: #f5f5f5;
            border-radius: 6px;
            font-size: 13px;
        }
        .intent-item .name {
            font-weight: 500;
            color: #1a73e8;
        }
        .intent-item .desc {
            color: #666;
            font-size: 12px;
            margin-top: 4px;
        }
        .loading {
            display: inline-block;
            width: 20px;
            height: 20px;
            border: 2px solid #fff;
            border-radius: 50%;
            border-top-color: transparent;
            animation: spin 1s linear infinite;
        }
        @keyframes spin {
            to { transform: rotate(360deg); }
        }
    </style>
</head>
<body>
    <div class="header">
        <h1>🤖 Gen AI Orchestrator</h1>
        <div class="status">
            <span class="status-dot"></span>
            <span>Service Running</span>
        </div>
    </div>

    <div class="container">
        <div class="chat-panel">
            <div class="chat-header">Chat Test</div>
            <div class="messages" id="messages">
                <div class="message system">
                    Welcome to Orchestrator Test UI! Enter a message to test intent recognition.
                </div>
            </div>
            <div class="input-area">
                <input type="text" id="messageInput" placeholder="Enter message..."
                       onkeypress="if(event.key==='Enter')sendMessage()">
                <button id="sendBtn" onclick="sendMessage()">Send</button>
            </div>
        </div>

        <div class="side-panel">
            <div class="panel" style="flex:1;overflow:hidden;display:flex;flex-direction:column;">
                <h3>📋 Available Intents</h3>
                <div class="intent-list" id="intentList">
                    <div class="intent-item">Loading...</div>
                </div>
            </div>
        </div>
    </div>

    <script>
        const messagesEl = document.getElementById('messages');
        const messageInput = document.getElementById('messageInput');
        const sendBtn = document.getElementById('sendBtn');
        const intentList = document.getElementById('intentList');

        // Load intents on page load
        async function loadIntents() {
            try {
                const response = await fetch('/api/v1/intents');
                const intents = await response.json();
                intentList.innerHTML = intents.map(intent => `
                    <div class="intent-item">
                        <div class="name">${intent.id}</div>
                        <div class="desc">${intent.description.substring(0, 50)}...</div>
                    </div>
                `).join('');
            } catch (e) {
                intentList.innerHTML = '<div class="intent-item">Failed to load</div>';
            }
        }

        function addMessage(content, type, intentInfo = null) {
            const div = document.createElement('div');
            div.className = `message ${type}`;
            div.innerHTML = content;

            if (intentInfo) {
                const infoDiv = document.createElement('div');
                infoDiv.className = 'intent-info';
                infoDiv.innerHTML = `
                    <strong>Intent:</strong> ${intentInfo.intent_id}
                    | <strong>Confidence:</strong> ${(intentInfo.confidence * 100).toFixed(1)}%
                    ${intentInfo.reasoning ? `<br><strong>Reasoning:</strong> ${intentInfo.reasoning}` : ''}
                `;
                div.appendChild(infoDiv);
            }

            messagesEl.appendChild(div);
            messagesEl.scrollTop = messagesEl.scrollHeight;
        }

        let conversationId = 'test-session-' + Date.now();

        async function sendMessage() {
            const message = messageInput.value.trim();
            if (!message) return;

            // Add user message
            addMessage(message, 'user');
            messageInput.value = '';

            // Disable button while loading
            sendBtn.disabled = true;
            sendBtn.innerHTML = '<span class="loading"></span>';

            try {
                const response = await fetch('/api/v1/chat', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        conversation_id: conversationId,
                        message: message
                    })
                });

                // Check content type to provide better error messages
                const contentType = response.headers.get('content-type');

                if (!contentType || !contentType.includes('application/json')) {
                    // Server returned non-JSON (likely HTML error page)
                    const text = await response.text();
                    const errorMsg = text.substring(0, 200); // First 200 chars
                    addMessage(
                        `Server returned non-JSON response (status: ${response.status}).\n` +
                        `This usually indicates a server internal error.\n` +
                        `Error preview: ${errorMsg}...\n\n` +
                        `Possible causes:\n` +
                        `1. Google Cloud credentials not configured (run: gcloud auth application-default login)\n` +
                        `2. LLM service unavailable\n` +
                        `3. Server configuration error\n\n` +
                        `Please check server logs for details.`,
                        'error'
                    );
                    return;
                }

                const data = await response.json();

                if (response.ok) {
                    addMessage(data.message || '(No response message)', 'assistant', data.intent);
                } else {
                    addMessage(`Error: ${data.detail || JSON.stringify(data)}`, 'error');
                }
            } catch (e) {
                addMessage(
                    `Request failed: ${e.message}\n\n` +
                    `Possible causes:\n` +
                    `1. Network connection issue\n` +
                    `2. Server not running or unreachable\n` +
                    `3. Server returned invalid response format\n\n` +
                    `Please ensure the server is running and check console logs.`,
                    'error'
                );
            } finally {
                sendBtn.disabled = false;
                sendBtn.innerHTML = 'Send';
            }
        }

        // Initialize
        loadIntents();
        messageInput.focus();
    </script>
</body>
</html>
"""


@router.get("/", response_class=HTMLResponse)
async def get_ui():
    """Serve the test UI."""
    return HTML_CONTENT
