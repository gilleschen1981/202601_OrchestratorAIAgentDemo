"""Telegram Bot integration for Gen AI Orchestrator.

Acts as a proxy between Telegram and the Orchestrator's /api/v1/chat endpoint.
Forwards user messages to the Orchestrator and returns the response.

Usage:
    export TELEGRAM_BOT_TOKEN=<your-bot-token>
    export TELEGRAM_ORCHESTRATOR_BASE_URL=http://localhost:8000  # optional
    telegram-bot
"""

import logging
from io import BytesIO

import google.auth
import google.generativeai as genai
import httpx
from pydantic_settings import BaseSettings
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters

logger = logging.getLogger(__name__)


class TelegramBotConfig(BaseSettings):
    """Configuration for the Telegram bot."""

    bot_token: str
    orchestrator_base_url: str = "http://localhost:8000"

    class Config:
        env_prefix = "TELEGRAM_"
        env_file = ".env.telegram"
        extra = "ignore"


class AudioTranscriber:
    """Gemini Flash based audio transcriber.

    Uses Application Default Credentials (same auth as GeminiProvider).
    """

    def __init__(self, model_name: str = "gemini-2.0-flash") -> None:
        credentials, project_id = google.auth.default()
        genai.configure(credentials=credentials)
        self._model = genai.GenerativeModel(model_name)
        logger.info(
            "Initialized AudioTranscriber (model=%s, project=%s)", model_name, project_id
        )

    async def transcribe(self, audio_content: bytes, mime_type: str) -> str | None:
        """Transcribe audio bytes to text using Gemini.

        Returns transcribed text, or None if no speech was detected.
        """
        response = await self._model.generate_content_async([
            "Transcribe the following audio exactly as spoken. "
            "Return ONLY the transcription text, nothing else. "
            "If no speech is detected, return exactly: [NO_SPEECH]",
            {"mime_type": mime_type, "data": audio_content},
        ])

        transcript = response.text.strip()
        if not transcript or transcript == "[NO_SPEECH]":
            logger.warning("No speech detected in audio")
            return None

        logger.info("Transcription: %s", transcript)
        return transcript


async def start(update: Update, context) -> None:
    """Handle /start command with a welcome message."""
    sent = await update.message.reply_text(
        "Hello! I'm the DSCore AI Assistant.\n"
        "Send me a text or voice message and I'll help you with your request.\n"
        "/intents - List available intents\n"
        "/clear - Clear chat history"
    )
    context.user_data.setdefault("message_ids", []).extend(
        [update.message.message_id, sent.message_id]
    )


async def clear_history(update: Update, context) -> None:
    """Handle /clear command — delete all tracked messages from the chat UI."""
    chat_id = update.effective_chat.id
    message_ids = context.user_data.get("message_ids", [])
    # Include the /clear command message itself
    message_ids.append(update.message.message_id)
    logger.info("[Clear] Attempting to delete %d messages: %s", len(message_ids), message_ids)
    deleted = 0
    for mid in message_ids:
        try:
            await context.bot.delete_message(chat_id=chat_id, message_id=mid)
            deleted += 1
        except Exception as e:
            logger.warning("[Clear] Failed to delete message %s: %s", mid, e)
    context.user_data["message_ids"] = []
    logger.info("[Clear] Deleted %d/%d messages", deleted, len(message_ids))


async def list_intents(update: Update, context) -> None:
    """Handle /intents command — list all available intents from the Orchestrator."""
    config: TelegramBotConfig = context.bot_data["config"]

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(f"{config.orchestrator_base_url}/api/v1/intents")
            resp.raise_for_status()

        intents = resp.json()

        # Group by category
        by_category: dict[str, list[dict]] = {}
        for intent in intents:
            cat = intent.get("category", "other")
            by_category.setdefault(cat, []).append(intent)

        lines = ["Available Intents:\n"]
        for category, cat_intents in by_category.items():
            lines.append(f"[{category}]")
            for it in cat_intents:
                lines.append(f"  • {it['id']} - {it.get('description', '')}")
            lines.append("")

        reply = "\n".join(lines).strip()
    except httpx.HTTPStatusError as e:
        logger.error("Orchestrator returned HTTP %s: %s", e.response.status_code, e.response.text)
        reply = "Sorry, failed to fetch intents from the service."
    except httpx.RequestError as e:
        logger.error("Failed to reach Orchestrator: %s", e)
        reply = "Sorry, the service is currently unavailable."

    sent = await update.message.reply_text(reply)
    context.user_data.setdefault("message_ids", []).extend(
        [update.message.message_id, sent.message_id]
    )


async def handle_message(update: Update, context) -> None:
    """Forward user message to Orchestrator and reply with the response."""
    chat_id = update.effective_chat.id
    user_message = update.message.text
    conversation_id = f"telegram-{chat_id}"

    config: TelegramBotConfig = context.bot_data["config"]

    payload = {
        "conversation_id": conversation_id,
        "message": user_message,
    }

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(
                f"{config.orchestrator_base_url}/api/v1/chat",
                json=payload,
            )
            resp.raise_for_status()

        data = resp.json()
        reply = data.get("message") or "Sorry, I received an empty response."
    except httpx.HTTPStatusError as e:
        logger.error("Orchestrator returned HTTP %s: %s", e.response.status_code, e.response.text)
        reply = "Sorry, the service encountered an error. Please try again later."
    except httpx.RequestError as e:
        logger.error("Failed to reach Orchestrator: %s", e)
        reply = "Sorry, the service is currently unavailable. Please try again later."

    sent = await update.message.reply_text(reply)
    context.user_data.setdefault("message_ids", []).extend(
        [update.message.message_id, sent.message_id]
    )


async def handle_voice_message(update: Update, context) -> None:
    """Handle voice/audio messages: transcribe with Gemini then forward to Orchestrator."""
    chat_id = update.effective_chat.id
    conversation_id = f"telegram-{chat_id}"
    config: TelegramBotConfig = context.bot_data["config"]
    transcriber: AudioTranscriber = context.bot_data["transcriber"]

    # Determine audio object and mime type
    if update.message.voice:
        audio_obj = update.message.voice
        mime_type = "audio/ogg"
    elif update.message.audio:
        audio_obj = update.message.audio
        mime_type = audio_obj.mime_type or "audio/mpeg"
    else:
        return

    try:
        # Download audio to memory
        tg_file = await audio_obj.get_file()
        buf = BytesIO()
        await tg_file.download_to_memory(out=buf)
        audio_bytes = buf.getvalue()

        logger.info(
            "Downloaded audio (%d bytes, duration=%ss), transcribing...",
            len(audio_bytes),
            audio_obj.duration,
        )

        # Transcribe with Gemini
        transcript = await transcriber.transcribe(audio_bytes, mime_type)

        if not transcript:
            sent = await update.message.reply_text(
                "Sorry, I couldn't recognize any speech. Please try again or send a text message."
            )
            context.user_data.setdefault("message_ids", []).extend(
                [update.message.message_id, sent.message_id]
            )
            return

        # Forward transcribed text to orchestrator
        payload = {
            "conversation_id": conversation_id,
            "message": transcript,
        }

        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(
                f"{config.orchestrator_base_url}/api/v1/chat",
                json=payload,
            )
            resp.raise_for_status()

        data = resp.json()
        reply = data.get("message") or "Sorry, I received an empty response."

        # Include transcription quote so the user can verify
        full_reply = f"\u300c{transcript}\u300d\n\n{reply}"

    except httpx.HTTPStatusError as e:
        logger.error("Orchestrator returned HTTP %s: %s", e.response.status_code, e.response.text)
        full_reply = "Sorry, the service encountered an error. Please try again later."
    except Exception as e:
        logger.error("Failed to process voice message: %s", e, exc_info=True)
        full_reply = "Sorry, I encountered an error processing your audio. Please try again or send a text message."

    sent = await update.message.reply_text(full_reply)
    context.user_data.setdefault("message_ids", []).extend(
        [update.message.message_id, sent.message_id]
    )


def main() -> None:
    """Entry point — build Application, add handlers, run polling."""
    logging.basicConfig(
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        level=logging.INFO,
    )

    config = TelegramBotConfig()

    # Initialize speech transcriber (graceful degradation if unavailable)
    transcriber: AudioTranscriber | None = None
    try:
        transcriber = AudioTranscriber()
    except Exception as e:
        logger.error("Failed to initialize AudioTranscriber: %s", e)
        logger.warning("Voice message support will be disabled.")

    app = Application.builder().token(config.bot_token).build()
    app.bot_data["config"] = config
    app.bot_data["transcriber"] = transcriber

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("clear", clear_history))
    app.add_handler(CommandHandler("intents", list_intents))
    if transcriber:
        app.add_handler(MessageHandler(filters.VOICE | filters.AUDIO, handle_voice_message))
        logger.info("Voice/audio message support enabled")
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    logger.info("Telegram bot started, forwarding to %s", config.orchestrator_base_url)
    app.run_polling()


if __name__ == "__main__":
    main()
