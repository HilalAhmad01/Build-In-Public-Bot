<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white" alt="Python 3.10+" />
  <img src="https://img.shields.io/badge/FastAPI-0.139.0-009688?logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/LangGraph-1.2.8-1C3C3C?logo=langchain&logoColor=white" alt="LangGraph" />
  <img src="https://img.shields.io/badge/PostgreSQL-316192?logo=postgresql&logoColor=white" alt="PostgreSQL" />
  <img src="https://img.shields.io/badge/License-MIT-yellow.svg" alt="License: MIT" />
</p>

<h1 align="center">Build In Public Bot 🤖</h1>

<p align="center">
  <b>An AI-powered automation pipeline that turns your GitHub pushes into polished "build in public" tweets — with human approval at every step.</b>
</p>

---

## 📖 Overview

**Build In Public Bot** is a fully automated, human-in-the-loop system that listens for GitHub push events, analyzes your project's README, and drafts a compelling tweet announcing your latest build. Before anything goes live, the draft is sent to you via Telegram for one-tap **Approve** or **Reject** control.

Built on **LangGraph** for resilient state-machine orchestration and **FastAPI** for webhook handling, it ensures no tweet goes out without your say — while automating all the busywork in between.

---

## ✨ Features

| Feature | Description |
|---|---|
| 🔗 **GitHub Webhook Integration** | Automatically triggers on every push to your repository. |
| 📝 **README Quality Analysis** | Validates that your README is substantial enough (word count, headers, images, demo links) before generating a tweet. |
| 🤖 **AI-Powered Tweet Drafting** | Uses **Google Gemini 3.5 Flash** to write punchy, human-sounding "build in public" tweets under 280 characters. |
| 📸 **Image Attachment** | Detects and attaches the first README image to the tweet automatically. |
| 💬 **Telegram Approval Workflow** | Sends the draft to your Telegram with inline Approve/Reject buttons. The pipeline pauses until you decide. |
| 🐦 **X (Twitter) Auto-Post** | Posts the approved tweet via the X API v2, with media upload support. |
| 🗄️ **Persistent State** | Uses **PostgreSQL + LangGraph Checkpoints** to survive restarts and resume interrupted workflows safely. |
| 🧪 **Testable Stubs** | Falls back to console logging when X API credentials aren't configured, so you can test the full pipeline end-to-end. |

---

## 🏗️ Architecture

```
┌─────────────────┐     push event      ┌─────────────────┐
│   GitHub        │ ──────────────────► │   FastAPI       │
│   Webhook       │                     │   /webhook      │
└─────────────────┘                     └────────┬────────┘
                                                 │
                                                 ▼
                                        ┌─────────────────┐
                                        │  LangGraph      │
                                        │  State Machine  │
                                        │  (Postgres      │
                                        │   Checkpoint)   │
                                        └────────┬────────┘
                                                 │
                    ┌────────────────────────────┼────────────────────────────┐
                    │                            │                            │
                    ▼                            ▼                            ▼
           ┌─────────────┐            ┌─────────────────┐            ┌─────────────┐
           │ 1. Fetch    │            │ 2. Check README │            │ 3. Extract  │
           │    README   │            │    Quality      │            │    Context  │
           └─────────────┘            │  (words, images,│            │ (images,    │
                                      │   headers, demo) │            │  demo link) │
                                      └─────────────────┘            └─────────────┘
                                                 │
                                                 ▼
                                      ┌─────────────────┐
                                      │ 4. Generate     │
                                      │    Tweet (Gemini)│
                                      └────────┬────────┘
                                               │
                                               ▼
                                      ┌─────────────────┐
                                      │ 5. Telegram     │
                                      │    Approval     │
                                      │    (Interrupt)  │
                                      └────────┬────────┘
                                               │
                              ┌────────────────┴────────────────┐
                              │ Approve                         │ Reject
                              ▼                                 ▼
                       ┌─────────────┐                  ┌─────────────┐
                       │ 6. Post to  │                  │ 7. Log      │
                       │    X (Twitter)│                │    Rejected │
                       └──────┬──────┘                  └─────────────┘
                              │
                              ▼
                       ┌─────────────┐
                       │ 8. Log      │
                       │    Posted   │
                       └─────────────┘
```

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| **Web Framework** | FastAPI |
| **Workflow Engine** | LangGraph (with PostgreSQL checkpointing) |
| **LLM** | Google Gemini 3.5 Flash |
| **Database** | PostgreSQL |
| **Social API** | X API v2 + Tweepy |
| **Messaging** | Telegram Bot API |
| **Version Control API** | GitHub REST API |
| **Deployment** | Heroku (Procfile included) |

---

## 🚀 Getting Started

### Prerequisites

- Python 3.10+
- A PostgreSQL database (local or cloud)
- A GitHub account with a Personal Access Token
- A Telegram Bot (via [@BotFather](https://t.me/botfather))
- X (Twitter) Developer account with API keys (optional for testing)

### 1. Clone the Repository

```bash
git clone https://github.com/HilalAhmad01/Build-In-Public-Bot.git
cd Build-In-Public-Bot
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Environment Variables

Create a `.env` file in the project root:

```env
# Database
DATABASE_URL=postgresql://user:password@localhost:5432/buildinpublic

# GitHub
GITHUB_API_TOKEN=ghp_your_github_token_here
GITHUB_WEBHOOK_SECRET=your_webhook_secret

# Google Gemini
GEMINI_API_KEY=your_gemini_api_key

# X (Twitter) — optional for testing
X_CONSUMER_KEY=your_consumer_key
X_CONSUMER_SECRET=your_consumer_secret
X_ACCESS_TOKEN=your_access_token
X_ACCESS_TOKEN_SECRET=your_access_token_secret

# Telegram
TELEGRAM_BOT_TOKEN=your_telegram_bot_token
TELEGRAM_CHAT_ID=your_telegram_chat_id
```

### 4. Set Up the Database

The app automatically creates the required checkpoint tables on startup via `checkpointer.setup()`. Ensure your PostgreSQL instance is running and accessible.

### 5. Run the Server

```bash
# Development
uvicorn main:app --reload

# Production
uvicorn main:app --host 0.0.0.0 --port 8000
```

### 6. Configure GitHub Webhook

1. Go to your repository → **Settings** → **Webhooks** → **Add webhook**
2. **Payload URL**: `https://your-domain.com/webhook`
3. **Content type**: `application/json`
4. **Secret**: Match your `GITHUB_WEBHOOK_SECRET`
5. **Events**: Select **Just the push event**

### 7. Configure Telegram Webhook

Set your Telegram bot webhook to:

```
https://your-domain.com/telegram-webhook
```

Use the Telegram Bot API or a tool like `curl`:

```bash
curl -X POST "https://api.telegram.org/bot<TELEGRAM_BOT_TOKEN>/setWebhook"   -d "url=https://your-domain.com/telegram-webhook"
```

---

## 📂 Project Structure

```
Build-In-Public-Bot/
│
├── main.py                 # FastAPI app (GitHub + Telegram webhooks)
├── graph_build.py          # LangGraph state machine builder
├── nodes.py                # Core workflow nodes (fetch, check, generate, post)
├── state.py                # TypedDict state schema
│
├── fetch_readme.py         # GitHub API README fetcher
├── readme_checker.py       # README quality validator
├── telegram_bot.py         # Telegram approval messaging
│
├── run_pipeline.py         # Standalone manual pipeline runner
├── test_x_post.py          # X API connection test script
│
├── requirements.txt        # Python dependencies
├── Procfile                # Heroku deployment config
└── .gitignore
```

---

## 🧪 Usage

### Automatic Mode (GitHub Webhook)
Push code to any connected repository. If the README passes quality checks, you'll receive a Telegram message with the draft tweet. Tap **Approve** to post, or **Reject** to discard.

### Manual Mode (Local Testing)
Run the pipeline manually against any repository:

```bash
python run_pipeline.py
```

Edit `OWNER` and `REPO` inside the script to target your project.

### Test X API Connection
```bash
python test_x_post.py
```

---

## 🔐 Environment Variables Reference

| Variable | Required | Description |
|---|---|---|
| `DATABASE_URL` | ✅ | PostgreSQL connection string |
| `GITHUB_API_TOKEN` | ✅ | GitHub Personal Access Token |
| `GITHUB_WEBHOOK_SECRET` | ✅ | Secret for verifying GitHub webhook signatures |
| `GEMINI_API_KEY` | ✅ | Google Gemini API key |
| `TELEGRAM_BOT_TOKEN` | ✅ | Token from @BotFather |
| `TELEGRAM_CHAT_ID` | ✅ | Your Telegram chat ID (numeric) |
| `X_CONSUMER_KEY` | ❌ | X API Consumer Key (optional for testing) |
| `X_CONSUMER_SECRET` | ❌ | X API Consumer Secret |
| `X_ACCESS_TOKEN` | ❌ | X API Access Token |
| `X_ACCESS_TOKEN_SECRET` | ❌ | X API Access Token Secret |

---

## 🚢 Deployment

### Heroku
A `Procfile` is included. Deploy with:

```bash
heroku create your-app-name
heroku config:set DATABASE_URL=...
heroku config:set GITHUB_API_TOKEN=...
# ... set all other env vars
git push heroku main
```

Then configure your GitHub webhook to point to `https://your-app-name.herokuapp.com/webhook`.

---

## 🗺️ Roadmap

- [ ] Support for multiple image attachments in tweets
- [ ] Thread generation for larger announcements
- [ ] Slack/Discord approval alternatives
- [ ] README auto-suggestions when quality checks fail
- [ ] Analytics dashboard for posted tweets

---

## 🤝 Contributing

Contributions are welcome! Please open an issue first to discuss major changes.

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'feat: add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## 📄 License

This project is licensed under the **MIT License**.

---
