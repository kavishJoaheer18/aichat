# AI Chat — Gemma 1B

A professional AI chat application powered by **Gemma 3 1B** running locally via **Ollama**. Features a 3D animated landing page, guest SSO, persistent chat history, and a premium dark-themed UI.

## Stack

- **Backend**: Python / Flask
- **Frontend**: Vanilla HTML + CSS + JS + Three.js
- **Model**: `gemma3:1b` via Ollama
- **Database**: SQLite (chat history)
- **Deployment**: Docker + Docker Compose

## Features

- 🎨 **3D Landing Page** — Animated particle neural network with Three.js
- 🔐 **Guest SSO** — Enter your name to start, no account needed
- 💬 **Chat History** — Conversations persisted in SQLite, browsable sidebar
- ✨ **Premium UI** — Dark theme, glassmorphism, smooth animations
- 📱 **Responsive** — Works on desktop and mobile
- 🐳 **Docker Ready** — One command deployment

## Quick Start (Docker)

```bash
docker compose up --build
```

This will:
1. Start the Ollama server
2. Automatically pull the `gemma3:1b` model (~815 MB, first run only)
3. Start the chat web app with SQLite database

Open **http://localhost:5000** in your browser.

## Quick Start (Local / Dev)

1. Install and run [Ollama](https://ollama.com):
   ```bash
   ollama serve
   ollama pull gemma3:1b
   ```

2. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Run the app:
   ```bash
   OLLAMA_HOST=http://localhost:11434 python app.py
   ```

4. Open **http://localhost:5000**

## Environment Variables

| Variable      | Default                  | Description            |
|---------------|--------------------------|------------------------|
| `OLLAMA_HOST` | `http://ollama:11434`    | Ollama API base URL    |
| `SECRET_KEY`  | (auto-generated)         | Flask session secret   |

## Project Structure

```
aichat/
├── app.py                 # Flask backend (auth, chat, history APIs)
├── database.py            # SQLite chat history layer
├── requirements.txt       # Python dependencies
├── Dockerfile             # App container
├── docker-compose.yml     # Full stack (Ollama + App)
├── .dockerignore
├── .gitignore
└── static/
    ├── landing.html       # 3D landing page with guest login
    └── chat.html          # Professional chat interface
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/auth/guest` | Guest sign-in (name required) |
| `POST` | `/api/auth/logout` | Sign out |
| `GET` | `/api/auth/me` | Current user info |
| `GET` | `/api/conversations` | List conversations |
| `POST` | `/api/conversations` | Create conversation |
| `GET` | `/api/conversations/:id/messages` | Get messages |
| `DELETE` | `/api/conversations/:id` | Delete conversation |
| `PUT` | `/api/conversations/:id` | Rename conversation |
| `POST` | `/api/chat` | Send message to Gemma |
| `GET` | `/api/health` | Health check |
