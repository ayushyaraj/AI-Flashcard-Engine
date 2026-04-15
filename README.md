# 🧠 FlashGenius — AI-Powered Smart Flashcard Engine

> Turn any PDF into beautiful, study-ready flashcards powered by AI. Built with spaced repetition to help you learn smarter, not harder.

![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-1.32+-FF4B4B?logo=streamlit&logoColor=white)
![Cohere](https://img.shields.io/badge/Cohere-AI-39594D?logo=data:image/svg+xml;base64,&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| **📚 Smart Generation** | Upload any PDF/TXT and AI generates comprehensive flashcards covering key concepts, definitions, formulas, facts, and examples |
| **🎨 Beautiful Sticky Notes** | Flashcards displayed as colorful sticky notes with 8 pastel color themes, hover animations, and staggered reveals |
| **🎯 Spaced Repetition (SM-2)** | Built-in SM-2 algorithm — cards you struggle with appear more frequently, mastered cards fade away |
| **📊 Progress Dashboard** | Track your learning with mastery bars, review counts, and deck-by-deck breakdowns |
| **📂 Deck Management** | Save, browse, and manage multiple flashcard decks from different study materials |
| **⚡ Instant Startup** | Lightweight architecture — no heavy ML models to load, app starts in seconds |

---

## 🖼️ Screenshots

### Generate Cards
Upload a PDF → AI creates beautiful sticky-note flashcards instantly.

### Practice Mode
Flip cards, rate your knowledge, and let the SM-2 algorithm decide what to review next.

### Progress Dashboard
Track mastery across all your decks at a glance.

---

## 🚀 Quick Start

### Prerequisites
- Python 3.10 or higher
- A free [Cohere API key](https://dashboard.cohere.com/api-keys)

### Installation

```bash
# 1. Clone the repository
git clone https://github.com/ayushyaraj/AI-Flashcard-Engine.git
cd AI-Flashcard-Engine

# 2. Create a virtual environment
python -m venv .venv

# 3. Activate it
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

# 4. Install dependencies
pip install -r requirements.txt

# 5. Set up your API key
cp .env.example .env
# Edit .env and add your Cohere API key

# 6. Run the app
streamlit run app.py
```

The app will open at **http://localhost:8501** 🎉

---

## 🏗️ Architecture

```
AI-Flashcard-Engine/
├── app.py              # Main application (UI + logic)
├── requirements.txt    # Python dependencies
├── .env.example        # Environment variable template
├── .gitignore          # Git ignore rules
└── README.md           # This file
```

### How It Works

1. **PDF Ingestion** — `PyPDFLoader` extracts text from uploaded documents
2. **AI Generation** — Cohere's `command-r-plus` model analyzes the content and generates structured flashcards (JSON output)
3. **Sticky Note Display** — Cards rendered as a responsive CSS grid with pastel colors, tape decorations, and hover animations
4. **Spaced Repetition** — SM-2 algorithm tracks each card's ease factor, interval, and repetitions to optimize review scheduling
5. **Progress Tracking** — Real-time stats computed from card statuses (new → learning → mastered)

---

## 🧪 Tech Stack

| Technology | Purpose |
|-----------|---------|
| **Streamlit** | Web UI framework |
| **Cohere (command-r-plus)** | LLM for flashcard generation |
| **LangChain** | LLM orchestration |
| **PyPDF** | PDF text extraction |
| **SM-2 Algorithm** | Spaced repetition scheduling |

---

## 📝 Configuration

| Environment Variable | Description | Required |
|---------------------|-------------|----------|
| `COHERE_API_KEY` | Your Cohere API key ([get one free](https://dashboard.cohere.com/api-keys)) | ✅ |

---

## 🤝 Contributing

Contributions are welcome! Feel free to open issues or submit pull requests.

---

## 📄 License

This project is licensed under the MIT License.

---

<p align="center">
  Made with ❤️ for students who want to study smarter
</p>