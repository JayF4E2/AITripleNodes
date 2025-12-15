# AI Research Agent (Groq + Tavily + Wikipedia)

A conversational research agent that takes a research topic, plans sub-queries, searches the web (Tavily) and Wikipedia, and synthesizes a sourced answer. Supports both English and Indonesian input.

## Features
- Multi-turn conversation with memory
- Uses Groq LLM (Llama 3.3-70B), Tavily Search, and Wikipedia
- Automatic language detection (English/Indonesian)
- Cites sources in every answer
- Web interface (Flask) and CLI mode

## Installation
1. **Install dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```
2. **Set up environment variables:**
   - Copy `.env.example` to `.env` (or create `.env` manually) and fill in your API keys:
     - `GROQ_API_KEY` (Groq)
     - `TAVILY_API_KEY` (Tavily)
     - `LANGCHAIN_API_KEY` (optional, for tracing)

## Running (Web)
1. Start the Flask server:
   ```powershell
   python app.py
   ```
2. Open [http://localhost:5000](http://localhost:5000) (or the port used on your device) in your browser.

## Running (CLI)
1. Run the agent directly:
   ```powershell
   python agent.py
   ```
2. Type your research question and get answers in the terminal.

---

**By Serenuarez.dev**