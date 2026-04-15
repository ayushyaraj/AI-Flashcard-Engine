import os
import tempfile
import json
import re
import hashlib
import streamlit as st
from datetime import datetime, timedelta
from typing import List, Dict
from dotenv import load_dotenv

load_dotenv()

# Support Streamlit Cloud secrets (for deployment)
if "COHERE_API_KEY" not in os.environ:
    try:
        os.environ["COHERE_API_KEY"] = st.secrets["COHERE_API_KEY"]
    except Exception:
        pass

# ─── Page Config (must be first Streamlit command) ───────────
st.set_page_config(
    page_title="FlashGenius — AI Flashcards",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ─── LangChain Imports ───────────────────────────────────────
from langchain_cohere import ChatCohere

try:
    from langchain_community.document_loaders import PyPDFLoader, TextLoader
except ModuleNotFoundError:
    from langchain.document_loaders import PyPDFLoader, TextLoader


# ─── Cached LLM ─────────────────────────────────────────────
@st.cache_resource
def get_llm():
    return ChatCohere(
        model="command-r-plus-08-2024",
        temperature=0.3,
        max_tokens=4096,
    )


# ─── Constants ───────────────────────────────────────────────
STICKY_COLORS = [
    {"bg1": "#fff9c4", "bg2": "#fff176", "accent": "#f9a825", "text": "#5d4037"},
    {"bg1": "#fce4ec", "bg2": "#f48fb1", "accent": "#e91e63", "text": "#880e4f"},
    {"bg1": "#e3f2fd", "bg2": "#90caf9", "accent": "#1976d2", "text": "#0d47a1"},
    {"bg1": "#e8f5e9", "bg2": "#a5d6a7", "accent": "#388e3c", "text": "#1b5e20"},
    {"bg1": "#f3e5f5", "bg2": "#ce93d8", "accent": "#7b1fa2", "text": "#4a148c"},
    {"bg1": "#fff3e0", "bg2": "#ffcc80", "accent": "#f57c00", "text": "#e65100"},
    {"bg1": "#e0f7fa", "bg2": "#80deea", "accent": "#0097a7", "text": "#006064"},
    {"bg1": "#fbe9e7", "bg2": "#ffab91", "accent": "#d84315", "text": "#bf360c"},
]

CATEGORY_EMOJIS = {
    "concept": "💡",
    "definition": "📖",
    "formula": "🔢",
    "fact": "📌",
    "example": "✏️",
}

ROTATIONS = [-2, 1.5, -1, 2, -0.5, 1, -2.5, 0.5, 1.8, -1.2]


# ─── Inject Custom CSS ──────────────────────────────────────
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;500;600;700;800&family=Inter:wght@300;400;500;600&display=swap');

/* ── Global ── */
.stApp { font-family: 'Inter', sans-serif; }
#MainMenu, footer, header { visibility: hidden; }

/* ── Sidebar ── */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
    color: white;
}
section[data-testid="stSidebar"] .stMarkdown,
section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] .stRadio label {
    color: rgba(255,255,255,0.9) !important;
    font-family: 'Poppins', sans-serif;
}
section[data-testid="stSidebar"] .stRadio label {
    font-weight: 500;
    padding: 8px 12px;
    border-radius: 8px;
    transition: all 0.3s ease;
}
section[data-testid="stSidebar"] .stRadio label:hover {
    background: rgba(255,255,255,0.1);
}

/* ── Hero ── */
.hero-title {
    font-family: 'Poppins', sans-serif;
    font-size: 2.5rem;
    font-weight: 800;
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin-bottom: 0;
    line-height: 1.2;
}
.hero-subtitle {
    font-family: 'Inter', sans-serif;
    font-size: 1.1rem;
    color: #6c757d;
    margin-top: 5px;
    font-weight: 300;
}

/* ── Sticky Notes Grid ── */
.sticky-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
    gap: 24px;
    padding: 20px 0;
}
.sticky-note {
    position: relative;
    padding: 28px 20px 20px;
    border-radius: 4px;
    min-height: 200px;
    box-shadow:
        3px 3px 8px rgba(0,0,0,0.1),
        inset 0 -40px 36px -28px rgba(0,0,0,0.025);
    transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    cursor: default;
    overflow: hidden;
}
.sticky-note::before {
    content: '';
    position: absolute;
    top: 0; left: 50%;
    transform: translateX(-50%);
    width: 50px; height: 14px;
    background: rgba(0,0,0,0.06);
    border-radius: 0 0 8px 8px;
}
.sticky-note:hover {
    transform: rotate(0deg) translateY(-8px) scale(1.02) !important;
    box-shadow: 6px 6px 20px rgba(0,0,0,0.15);
    z-index: 10;
}
.sticky-category {
    display: inline-block;
    font-size: 0.7rem; font-weight: 600;
    letter-spacing: 0.5px;
    text-transform: uppercase;
    padding: 3px 10px;
    border-radius: 12px;
    margin-bottom: 12px;
    background: rgba(0,0,0,0.08);
}
.sticky-front {
    font-family: 'Poppins', sans-serif;
    font-size: 1rem; font-weight: 600;
    margin-bottom: 14px; line-height: 1.4;
}
.sticky-divider {
    width: 40px; height: 3px;
    border-radius: 2px;
    margin-bottom: 12px;
    opacity: 0.5;
}
.sticky-back {
    font-family: 'Inter', sans-serif;
    font-size: 0.88rem;
    line-height: 1.6;
    opacity: 0.85;
    font-weight: 400;
}

/* ── Stats Cards ── */
.stat-card {
    background: white;
    border-radius: 16px;
    padding: 24px;
    box-shadow: 0 4px 15px rgba(0,0,0,0.05);
    text-align: center;
    border: 1px solid #f0f0f0;
    transition: transform 0.2s ease;
}
.stat-card:hover { transform: translateY(-3px); }
.stat-number {
    font-family: 'Poppins', sans-serif;
    font-size: 2.5rem; font-weight: 700;
    line-height: 1; margin-bottom: 4px;
}
.stat-label { font-size: 0.85rem; color: #6c757d; font-weight: 500; }

/* ── Practice Card ── */
.practice-card {
    background: white;
    border-radius: 20px;
    padding: 48px 40px;
    box-shadow: 0 10px 40px rgba(0,0,0,0.08);
    text-align: center;
    max-width: 600px;
    margin: 20px auto;
    min-height: 280px;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    position: relative;
    border: 2px solid #f0f0f0;
}
.practice-card-front {
    font-family: 'Poppins', sans-serif;
    font-size: 1.4rem; font-weight: 600;
    color: #1a1a2e; line-height: 1.5;
}
.practice-card-back {
    font-family: 'Inter', sans-serif;
    font-size: 1.15rem;
    color: #333; line-height: 1.7;
}
.practice-card-label {
    position: absolute;
    top: 16px; left: 20px;
    font-size: 0.75rem; font-weight: 600;
    color: #adb5bd;
    text-transform: uppercase;
    letter-spacing: 1px;
}

/* ── Deck Card ── */
.deck-card {
    background: white;
    border-radius: 16px;
    padding: 24px;
    box-shadow: 0 4px 15px rgba(0,0,0,0.06);
    border-left: 5px solid;
    transition: all 0.3s ease;
    margin-bottom: 12px;
}
.deck-card:hover {
    transform: translateX(5px);
    box-shadow: 0 6px 20px rgba(0,0,0,0.1);
}
.deck-title {
    font-family: 'Poppins', sans-serif;
    font-size: 1.15rem; font-weight: 600;
    color: #1a1a2e; margin-bottom: 8px;
}
.deck-meta { font-size: 0.82rem; color: #6c757d; }

/* ── Mastery Bar ── */
.mastery-bar {
    width: 100%; height: 8px;
    background: #e9ecef;
    border-radius: 4px;
    overflow: hidden; margin: 8px 0;
}
.mastery-fill {
    height: 100%; border-radius: 4px;
    background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
    transition: width 0.5s ease;
}

/* ── Animations ── */
@keyframes fadeInUp {
    from { opacity: 0; transform: translateY(20px); }
    to   { opacity: 1; transform: translateY(0); }
}
.animate-in { animation: fadeInUp 0.6s ease forwards; }

/* ── Streamlit Overrides ── */
.stButton > button {
    font-family: 'Poppins', sans-serif;
    font-weight: 600;
    border-radius: 12px;
    padding: 10px 28px;
    transition: all 0.3s ease;
}
div[data-testid="stFileUploader"] { border-radius: 16px; }
</style>
""",
    unsafe_allow_html=True,
)


# ─── Helper Functions ────────────────────────────────────────
def load_file_text(file) -> str:
    """Extract text from an uploaded PDF or TXT file."""
    suffix = file.name.split(".")[-1].lower()

    if suffix == "txt":
        return file.read().decode("utf-8", errors="ignore")

    with tempfile.NamedTemporaryFile(delete=False, suffix=f".{suffix}") as tmp:
        tmp.write(file.read())
        tmp.flush()
        temp_path = tmp.name

    try:
        loader = PyPDFLoader(temp_path)
        docs = loader.load()
        return "\n".join(doc.page_content for doc in docs)
    finally:
        os.remove(temp_path)


def generate_flashcards(text: str, num_cards: int = 10) -> List[Dict]:
    """Use the Cohere LLM to generate structured flashcards from text."""
    # Keep representative portions if the text is long
    if len(text) > 6000:
        mid = len(text) // 2
        text = (
            text[:2500]
            + "\n...\n"
            + text[mid - 1000 : mid + 1000]
            + "\n...\n"
            + text[-1500:]
        )

    prompt = (
        f"You are an expert teacher creating study flashcards. "
        f"Analyze this material and create exactly {num_cards} high-quality flashcards.\n\n"
        f"Cover: key concepts, definitions, formulas, important facts, and examples.\n\n"
        f"Output ONLY a JSON array (no markdown, no explanation) with this structure:\n"
        f'[{{"front": "Clear question or concept", '
        f'"back": "Concise answer (2-3 sentences max)", '
        f'"category": "concept"}}]\n\n'
        f"Categories must be one of: concept, definition, formula, fact, example\n\n"
        f"Study Material:\n{text}"
    )

    llm = get_llm()
    response = llm.invoke(prompt)
    response_text = response.content if hasattr(response, "content") else str(response)

    # Try to parse JSON from the response
    try:
        cards = json.loads(response_text)
        if isinstance(cards, list):
            return cards
    except json.JSONDecodeError:
        pass

    # Fallback: find JSON array in response
    match = re.search(r"\[[\s\S]*\]", response_text)
    if match:
        try:
            cards = json.loads(match.group())
            if isinstance(cards, list):
                return cards
        except json.JSONDecodeError:
            pass

    # Last resort: generate basic cards from text
    return [
        {
            "front": "Summary of the document",
            "back": text[:300] + "...",
            "category": "concept",
        }
    ]


def sm2_algorithm(
    quality: int, repetitions: int, ease_factor: float, interval: int
):
    """SM-2 Spaced Repetition Algorithm.  quality: 0-5."""
    if quality >= 3:
        if repetitions == 0:
            interval = 1
        elif repetitions == 1:
            interval = 6
        else:
            interval = round(interval * ease_factor)
        repetitions += 1
    else:
        repetitions = 0
        interval = 1

    ease_factor = max(
        1.3,
        ease_factor + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02)),
    )
    next_review = (datetime.now() + timedelta(days=interval)).isoformat()
    return repetitions, ease_factor, interval, next_review


def get_deck_id(name: str) -> str:
    return hashlib.md5(
        f"{name}{datetime.now().isoformat()}".encode()
    ).hexdigest()[:8]


def get_cards_due(deck) -> List[int]:
    """Return indices of cards that are due for review."""
    now = datetime.now()
    due = []
    for i, card in enumerate(deck["cards"]):
        nr = card.get("next_review")
        if nr:
            try:
                if datetime.fromisoformat(nr) <= now:
                    due.append(i)
            except Exception:
                due.append(i)
        else:
            due.append(i)
    return due


def render_sticky_notes(cards: List[Dict]):
    """Render flashcards as colourful sticky notes."""
    html_cards = ""
    for i, card in enumerate(cards):
        color = STICKY_COLORS[i % len(STICKY_COLORS)]
        rotation = ROTATIONS[i % len(ROTATIONS)]
        category = card.get("category", "concept")
        emoji = CATEGORY_EMOJIS.get(category, "💡")
        delay = i * 0.08

        html_cards += f"""
        <div class="sticky-note animate-in" style="
            background: linear-gradient(135deg, {color['bg1']} 0%, {color['bg2']} 100%);
            color: {color['text']};
            transform: rotate({rotation}deg);
            animation-delay: {delay}s;
            opacity: 0;
        ">
            <div class="sticky-category">{emoji} {category}</div>
            <div class="sticky-front">{card['front']}</div>
            <div class="sticky-divider" style="background: {color['accent']};"></div>
            <div class="sticky-back">{card['back']}</div>
        </div>"""

    st.markdown(
        f'<div class="sticky-grid">{html_cards}</div>', unsafe_allow_html=True
    )


# ─── Session State Initialisation ────────────────────────────
for key, default in {
    "decks": {},
    "generated_cards": None,
    "generated_name": "",
    "practice_deck_id": None,
    "practice_index": 0,
    "practice_flipped": False,
    "practice_cards_due": [],
    "total_reviewed": 0,
}.items():
    if key not in st.session_state:
        st.session_state[key] = default


# ─── Sidebar ─────────────────────────────────────────────────
with st.sidebar:
    st.markdown(
        """
    <div style="text-align:center; padding:20px 0 30px;">
        <span style="font-size:3rem;">🧠</span>
        <h1 style="font-family:'Poppins',sans-serif; font-size:1.6rem;
            font-weight:700; color:white; margin:8px 0 2px;">FlashGenius</h1>
        <p style="color:rgba(255,255,255,0.5); font-size:0.8rem; margin:0;">
            AI-Powered Smart Flashcards</p>
    </div>""",
        unsafe_allow_html=True,
    )

    st.markdown("---")

    page = st.radio(
        "Navigation",
        ["📚 Generate Cards", "🎯 Practice", "📂 My Decks", "📊 Progress"],
        label_visibility="collapsed",
    )

    st.markdown("---")

    total_decks = len(st.session_state.decks)
    total_cards = sum(len(d["cards"]) for d in st.session_state.decks.values())

    st.markdown(
        f"""
    <div style="padding:0 10px;">
        <p style="color:rgba(255,255,255,0.5); font-size:0.75rem;
            text-transform:uppercase; letter-spacing:1px; margin-bottom:10px;">Quick Stats</p>
        <p style="color:white; font-size:0.9rem; margin:6px 0;">
            📚 <strong>{total_decks}</strong> deck{'s' if total_decks != 1 else ''}</p>
        <p style="color:white; font-size:0.9rem; margin:6px 0;">
            🃏 <strong>{total_cards}</strong> card{'s' if total_cards != 1 else ''}</p>
        <p style="color:white; font-size:0.9rem; margin:6px 0;">
            ✅ <strong>{st.session_state.total_reviewed}</strong> reviewed</p>
    </div>""",
        unsafe_allow_html=True,
    )


# ══════════════════════════════════════════════════════════════
#  PAGE: GENERATE CARDS
# ══════════════════════════════════════════════════════════════
if page == "📚 Generate Cards":
    st.markdown(
        """
    <div class="animate-in">
        <h1 class="hero-title">Create Smart Flashcards</h1>
        <p class="hero-subtitle">
            Drop your PDF and watch AI transform it into beautiful,
            study-ready flashcards ✨</p>
    </div>""",
        unsafe_allow_html=True,
    )

    st.markdown("")

    uploaded_file = st.file_uploader(
        "Upload your study material",
        type=["pdf", "txt"],
        help="Supports PDF and TXT files",
    )

    if uploaded_file:
        col1, col2 = st.columns([3, 1])
        with col1:
            deck_name = st.text_input(
                "Deck Name",
                value=uploaded_file.name.rsplit(".", 1)[0]
                .replace("_", " ")
                .replace("-", " ")
                .title(),
                placeholder="e.g., Quadratic Equations",
            )
        with col2:
            num_cards = st.selectbox(
                "Number of cards", [6, 8, 10, 12, 15], index=2
            )

        if st.button(
            "🚀 Generate Flashcards", type="primary", use_container_width=True
        ):
            with st.spinner("📖 Reading your document..."):
                text = load_file_text(uploaded_file)

            if not text.strip():
                st.error(
                    "Could not extract text from this file. "
                    "Please try a different PDF."
                )
            else:
                with st.spinner("🧠 AI is crafting your flashcards..."):
                    cards = generate_flashcards(text, num_cards)

                if cards:
                    st.session_state.generated_cards = cards
                    st.session_state.generated_name = deck_name
                    st.rerun()

    # ── Display generated cards ──
    if st.session_state.generated_cards:
        cards = st.session_state.generated_cards
        deck_name = st.session_state.generated_name

        st.markdown(
            f"""
        <div style="margin:20px 0 10px;">
            <h2 style="font-family:'Poppins',sans-serif; font-size:1.5rem;
                font-weight:600; color:#1a1a2e;">
                ✨ {len(cards)} Flashcards Generated</h2>
            <p style="color:#6c757d; font-size:0.9rem;">
                From: <strong>{deck_name}</strong></p>
        </div>""",
            unsafe_allow_html=True,
        )

        render_sticky_notes(cards)
        st.markdown("")

        col1, col2 = st.columns(2)
        with col1:
            if st.button(
                "💾 Save as Deck",
                type="primary",
                use_container_width=True,
            ):
                deck_id = get_deck_id(deck_name)
                deck_cards = [
                    {
                        **c,
                        "ease": 2.5,
                        "interval": 0,
                        "repetitions": 0,
                        "next_review": datetime.now().isoformat(),
                        "last_reviewed": None,
                        "status": "new",
                    }
                    for c in cards
                ]
                st.session_state.decks[deck_id] = {
                    "name": deck_name,
                    "created_at": datetime.now().isoformat(),
                    "cards": deck_cards,
                }
                st.success(
                    f"✅ Deck **{deck_name}** saved with {len(cards)} cards!"
                )

        with col2:
            if st.button("🔄 Generate Again", use_container_width=True):
                st.session_state.generated_cards = None
                st.rerun()


# ══════════════════════════════════════════════════════════════
#  PAGE: PRACTICE
# ══════════════════════════════════════════════════════════════
elif page == "🎯 Practice":
    st.markdown(
        """
    <div class="animate-in">
        <h1 class="hero-title">Practice Mode</h1>
        <p class="hero-subtitle">
            Smart spaced repetition — focus on what you need to learn most 🎯</p>
    </div>""",
        unsafe_allow_html=True,
    )

    if not st.session_state.decks:
        st.markdown(
            """
        <div style="text-align:center; padding:60px 20px;">
            <span style="font-size:4rem;">📚</span>
            <h3 style="font-family:'Poppins',sans-serif; color:#6c757d;
                margin-top:16px;">No decks yet!</h3>
            <p style="color:#adb5bd;">
                Generate flashcards from a PDF to start practicing.</p>
        </div>""",
            unsafe_allow_html=True,
        )
    else:
        deck_options = {
            did: d["name"] for did, d in st.session_state.decks.items()
        }
        selected_id = st.selectbox(
            "Select a deck to practice",
            options=list(deck_options.keys()),
            format_func=lambda x: deck_options[x],
        )

        if selected_id:
            deck = st.session_state.decks[selected_id]

            # Refresh practice session when deck changes
            if st.session_state.practice_deck_id != selected_id:
                st.session_state.practice_deck_id = selected_id
                st.session_state.practice_cards_due = get_cards_due(deck)
                st.session_state.practice_index = 0
                st.session_state.practice_flipped = False

            due_cards = st.session_state.practice_cards_due

            if not due_cards:
                st.markdown(
                    """
                <div style="text-align:center; padding:60px 20px;">
                    <span style="font-size:4rem;">🎉</span>
                    <h3 style="font-family:'Poppins',sans-serif; color:#333;
                        margin-top:16px;">All caught up!</h3>
                    <p style="color:#6c757d;">
                        No cards due for review. Come back later!</p>
                </div>""",
                    unsafe_allow_html=True,
                )
                if st.button("🔄 Reset & Practice All"):
                    for c in deck["cards"]:
                        c["next_review"] = datetime.now().isoformat()
                    st.session_state.practice_cards_due = get_cards_due(deck)
                    st.session_state.practice_index = 0
                    st.rerun()

            else:
                total = len(due_cards)
                current = min(st.session_state.practice_index, total)
                progress = current / total if total > 0 else 0

                st.markdown(
                    f"""
                <div style="margin:10px 0 20px;">
                    <div style="display:flex; justify-content:space-between;
                        margin-bottom:6px;">
                        <span style="font-size:0.85rem; color:#6c757d;">
                            Card {min(current + 1, total)} of {total}</span>
                        <span style="font-size:0.85rem; color:#667eea;
                            font-weight:600;">{int(progress * 100)}% complete</span>
                    </div>
                    <div class="mastery-bar">
                        <div class="mastery-fill"
                             style="width:{progress * 100}%"></div>
                    </div>
                </div>""",
                    unsafe_allow_html=True,
                )

                if current < total:
                    card_idx = due_cards[current]
                    card = deck["cards"][card_idx]
                    cat = card.get("category", "concept")
                    emoji = CATEGORY_EMOJIS.get(cat, "💡")

                    if not st.session_state.practice_flipped:
                        st.markdown(
                            f"""
                        <div class="practice-card animate-in">
                            <div class="practice-card-label">
                                {emoji} QUESTION</div>
                            <div class="practice-card-front">
                                {card['front']}</div>
                        </div>""",
                            unsafe_allow_html=True,
                        )

                        _c1, c2, _c3 = st.columns([1, 1, 1])
                        with c2:
                            if st.button(
                                "🔄 Flip Card",
                                use_container_width=True,
                                type="primary",
                            ):
                                st.session_state.practice_flipped = True
                                st.rerun()

                    else:
                        st.markdown(
                            f"""
                        <div class="practice-card animate-in"
                             style="border-color:#667eea;">
                            <div class="practice-card-label"
                                 style="color:#667eea;">ANSWER</div>
                            <div class="practice-card-back">
                                {card['back']}</div>
                        </div>""",
                            unsafe_allow_html=True,
                        )

                        st.markdown(
                            "<p style='text-align:center; color:#6c757d; "
                            "font-size:0.85rem; margin:16px 0 8px;'>"
                            "How well did you know this?</p>",
                            unsafe_allow_html=True,
                        )

                        def _rate(quality: int):
                            ci = due_cards[st.session_state.practice_index]
                            c = deck["cards"][ci]
                            reps, ef, ivl, nr = sm2_algorithm(
                                quality,
                                c["repetitions"],
                                c["ease"],
                                c["interval"],
                            )
                            c.update(
                                {
                                    "repetitions": reps,
                                    "ease": ef,
                                    "interval": ivl,
                                    "next_review": nr,
                                    "last_reviewed": datetime.now().isoformat(),
                                    "status": (
                                        "mastered" if reps >= 3 else "learning"
                                    ),
                                }
                            )
                            st.session_state.total_reviewed += 1
                            st.session_state.practice_index += 1
                            st.session_state.practice_flipped = False

                        b1, b2, b3, b4 = st.columns(4)
                        with b1:
                            if st.button("😰 Again", use_container_width=True):
                                _rate(1)
                                st.rerun()
                        with b2:
                            if st.button("😕 Hard", use_container_width=True):
                                _rate(3)
                                st.rerun()
                        with b3:
                            if st.button("😊 Good", use_container_width=True):
                                _rate(4)
                                st.rerun()
                        with b4:
                            if st.button("🤩 Easy", use_container_width=True):
                                _rate(5)
                                st.rerun()
                else:
                    # Session complete
                    st.markdown(
                        """
                    <div style="text-align:center; padding:60px 20px;">
                        <span style="font-size:4rem;">🎉</span>
                        <h3 style="font-family:'Poppins'; color:#333;">
                            Session Complete!</h3>
                        <p style="color:#6c757d;">
                            Great job! You've reviewed all due cards.</p>
                    </div>""",
                        unsafe_allow_html=True,
                    )
                    if st.button("🔁 Practice Again", use_container_width=True):
                        for c in deck["cards"]:
                            c["next_review"] = datetime.now().isoformat()
                        st.session_state.practice_cards_due = get_cards_due(
                            deck
                        )
                        st.session_state.practice_index = 0
                        st.rerun()


# ══════════════════════════════════════════════════════════════
#  PAGE: MY DECKS
# ══════════════════════════════════════════════════════════════
elif page == "📂 My Decks":
    st.markdown(
        """
    <div class="animate-in">
        <h1 class="hero-title">My Decks</h1>
        <p class="hero-subtitle">
            Browse and manage your flashcard collections 📂</p>
    </div>""",
        unsafe_allow_html=True,
    )

    if not st.session_state.decks:
        st.markdown(
            """
        <div style="text-align:center; padding:60px 20px;">
            <span style="font-size:4rem;">📭</span>
            <h3 style="font-family:'Poppins'; color:#6c757d;">No decks yet</h3>
            <p style="color:#adb5bd;">
                Upload a PDF and generate your first flashcard deck!</p>
        </div>""",
            unsafe_allow_html=True,
        )
    else:
        for i, (deck_id, deck) in enumerate(
            st.session_state.decks.items()
        ):
            color = STICKY_COLORS[i % len(STICKY_COLORS)]
            total = len(deck["cards"])
            mastered = sum(
                1 for c in deck["cards"] if c.get("status") == "mastered"
            )
            learning = sum(
                1 for c in deck["cards"] if c.get("status") == "learning"
            )
            new_count = total - mastered - learning
            mastery_pct = (mastered / total * 100) if total > 0 else 0

            try:
                created_str = datetime.fromisoformat(
                    deck.get("created_at", "")
                ).strftime("%b %d, %Y")
            except Exception:
                created_str = "—"

            st.markdown(
                f"""
            <div class="deck-card"
                 style="border-left-color:{color['accent']};">
                <div class="deck-title">{deck['name']}</div>
                <div class="deck-meta">
                    🃏 {total} cards &nbsp;│&nbsp;
                    ✅ {mastered} mastered &nbsp;│&nbsp;
                    📖 {learning} learning &nbsp;│&nbsp;
                    🆕 {new_count} new &nbsp;│&nbsp;
                    📅 {created_str}
                </div>
                <div class="mastery-bar" style="margin-top:12px;">
                    <div class="mastery-fill"
                         style="width:{mastery_pct}%"></div>
                </div>
                <div style="font-size:0.75rem; color:#adb5bd;
                    text-align:right;">{mastery_pct:.0f}% mastered</div>
            </div>""",
                unsafe_allow_html=True,
            )

            with st.expander(f"📖 View cards in {deck['name']}"):
                render_sticky_notes(deck["cards"])

            if st.button(f"🗑️ Delete", key=f"del_{deck_id}"):
                del st.session_state.decks[deck_id]
                st.rerun()

            st.markdown("")


# ══════════════════════════════════════════════════════════════
#  PAGE: PROGRESS
# ══════════════════════════════════════════════════════════════
elif page == "📊 Progress":
    st.markdown(
        """
    <div class="animate-in">
        <h1 class="hero-title">Your Progress</h1>
        <p class="hero-subtitle">
            Track your learning journey and celebrate your growth 📊</p>
    </div>""",
        unsafe_allow_html=True,
    )

    total_cards = sum(
        len(d["cards"]) for d in st.session_state.decks.values()
    )
    total_mastered = sum(
        sum(1 for c in d["cards"] if c.get("status") == "mastered")
        for d in st.session_state.decks.values()
    )
    total_learning = sum(
        sum(1 for c in d["cards"] if c.get("status") == "learning")
        for d in st.session_state.decks.values()
    )
    mastery_pct = (total_mastered / total_cards * 100) if total_cards > 0 else 0

    c1, c2, c3, c4 = st.columns(4)
    for col, num, color, label in [
        (c1, total_cards, "#667eea", "Total Cards"),
        (c2, total_mastered, "#51cf66", "Mastered"),
        (c3, total_learning, "#ffd43b", "Learning"),
        (c4, st.session_state.total_reviewed, "#ff6b6b", "Reviews"),
    ]:
        with col:
            st.markdown(
                f"""
            <div class="stat-card">
                <div class="stat-number" style="color:{color};">{num}</div>
                <div class="stat-label">{label}</div>
            </div>""",
                unsafe_allow_html=True,
            )

    st.markdown("")

    st.markdown(
        f"""
    <div style="margin:20px 0;">
        <h3 style="font-family:'Poppins',sans-serif; font-size:1.2rem;
            color:#1a1a2e;">🏆 Overall Mastery</h3>
        <div class="mastery-bar" style="height:16px; border-radius:8px;">
            <div class="mastery-fill"
                 style="width:{mastery_pct}%; border-radius:8px;"></div>
        </div>
        <p style="text-align:center; color:#667eea; font-weight:600;
            font-size:1.2rem; margin-top:8px;">{mastery_pct:.1f}%</p>
    </div>""",
        unsafe_allow_html=True,
    )

    if st.session_state.decks:
        st.markdown(
            """<h3 style="font-family:'Poppins',sans-serif; font-size:1.2rem;
            color:#1a1a2e; margin-top:30px;">📚 Deck Breakdown</h3>""",
            unsafe_allow_html=True,
        )

        for i, (_, deck) in enumerate(st.session_state.decks.items()):
            color = STICKY_COLORS[i % len(STICKY_COLORS)]
            t = len(deck["cards"])
            m = sum(
                1 for c in deck["cards"] if c.get("status") == "mastered"
            )
            pct = (m / t * 100) if t > 0 else 0

            st.markdown(
                f"""
            <div style="margin:12px 0; padding:16px 20px; background:white;
                border-radius:12px; box-shadow:0 2px 8px rgba(0,0,0,0.04);
                border-left:4px solid {color['accent']};">
                <div style="display:flex; justify-content:space-between;
                    align-items:center;">
                    <span style="font-family:'Poppins'; font-weight:600;
                        color:#1a1a2e;">{deck['name']}</span>
                    <span style="color:#667eea; font-weight:600;
                        font-size:0.9rem;">{m}/{t} mastered</span>
                </div>
                <div class="mastery-bar" style="margin-top:10px;">
                    <div class="mastery-fill"
                         style="width:{pct}%"></div>
                </div>
            </div>""",
                unsafe_allow_html=True,
            )
    else:
        st.markdown(
            """
        <div style="text-align:center; padding:40px 20px;">
            <span style="font-size:3rem;">📈</span>
            <p style="color:#adb5bd; margin-top:12px;">
                Start studying to see your progress here!</p>
        </div>""",
            unsafe_allow_html=True,
        )
