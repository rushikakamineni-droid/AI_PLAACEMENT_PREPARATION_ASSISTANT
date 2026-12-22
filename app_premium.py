import gradio as gr
from qa_system import answer_question
from database import save_interview_session
from document_manager import upload_pdf, get_documents, remove_document
from chat_history import new_conversation, conversations, messages, append as save_chat_message, rename as rename_chat, remove as delete_chat, clear_all as clear_chat_history
from mcq_generator import generate_mcqs, finish_quiz, SUBJECTS as MCQ_SUBJECTS
from analytics import get_analytics
from pathlib import Path
import time
from datetime import datetime
from urllib.parse import quote
from interview_engine import (
    start_session,
    submit_answer,
    get_hint,
    end_session,
    analyse_self_introduction,
    TECHNICAL_SUBJECTS,
    DIFFICULTIES,
)

# ============================================================
# PlacementAI - Complete Premium Frontend
# Gradio 6.x | Existing Gemini + ChromaDB RAG backend preserved
# ============================================================

LIGHT = {
    "bg": "#F5EFE6", "surface": "#FFFCF7", "surface2": "#F9F6F0",
    "text": "#332820", "muted": "#817365", "border": "#E5D9CA",
    "sidebar": "#E6D5C3", "shadow": "0 8px 28px rgba(78, 56, 45, 0.08)",
    "hero1": "#F9F6F0", "hero2": "#F5EFE6", "field": "#FFFCF7"
}

DARK = {
    "bg": "#332820", "surface": "#4E382D", "surface2": "#5D4037",
    "text": "#F9F6F0", "muted": "#E6D5C3", "border": "#795548",
    "sidebar": "#4E382D", "shadow": "0 8px 28px rgba(78, 56, 45, 0.18)",
    "hero1": "#4E382D", "hero2": "#332820", "field": "#5D4037"
}

ACCENTS = {
    "Mocha": "#795548",
    "Caramel": "#B08968",
}

NAV = [
    ("Dashboard", "Dashboard"),
    ("AI Chat Assistant", "AI Chat"),
    ("PDF Document Library", "PDF Library"),
    ("Chat History", "Chat History"),
    ("Interview Preparation", "Interview"),
    ("MCQ Generator", "MCQ Practice"),
    ("Analytics", "Analytics"),
    ("Settings", "Settings"),
]

LUCIDE_ICONS = {
    "home": "<path d='m3 10 9-7 9 7'/><path d='M9 21V12h6v9'/><path d='M5 10v11h14V10'/>",
    "message": "<path d='M21 15a4 4 0 0 1-4 4H7l-4 3V7a4 4 0 0 1 4-4h10a4 4 0 0 1 4 4z'/>",
    "file-text": "<path d='M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7z'/><path d='M14 2v6h6M8 13h8M8 17h8'/>",
    "history": "<path d='M3 12a9 9 0 1 0 3-6.7L3 8'/><path d='M3 3v5h5M12 7v5l3 2'/>",
    "briefcase": "<rect x='3' y='7' width='18' height='13' rx='2'/><path d='M9 7V5a2 2 0 0 1 2-2h2a2 2 0 0 1 2 2v2M3 12h18'/>",
    "clipboard-check": "<rect x='3' y='4' width='18' height='17' rx='2'/><path d='M9 4.5V3h6v1.5M8 13l2.5 2.5L16 10'/>",
    "chart": "<path d='M3 3v18h18M18 17V9M13 17V5M8 17v-3'/>",
    "settings": "<path d='M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8z'/><path d='m19.4 15 .1.1 1.4 1.1-1.4 2.4-1.7-.7a8 8 0 0 1-1.7 1l-.3 1.8h-2.8l-.3-1.8a8 8 0 0 1-1.7-1l-1.7.7-1.4-2.4 1.4-1.1a7 7 0 0 1 0-2l-1.4-1.1 1.4-2.4 1.7.7a8 8 0 0 1 1.7-1l.3-1.8h2.8l.3 1.8a8 8 0 0 1 1.7 1l1.7-.7 1.4 2.4-1.4 1.1a7 7 0 0 1 0 2z'/>",
    "users": "<path d='M16 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2M10 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM20 21v-2a4 4 0 0 0-3-3.9M16 3.1a4 4 0 0 1 0 7.8'/>",
    "user": "<path d='M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2M12 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8z'/>",
    "code": "<path d='m16 18 6-6-6-6M8 6l-6 6 6 6M14 4l-4 16'/>",
    "video": "<path d='m22 8-6 4 6 4V8z'/><rect x='2' y='6' width='14' height='12' rx='2'/>",
}

ICON_CLASSES = {
    "nav-dashboard": "home",
    "nav-chat": "message",
    "nav-library": "file-text",
    "nav-history": "history",
    "nav-interview": "briefcase",
    "nav-mcq": "clipboard-check",
    "nav-analytics": "chart",
    "nav-settings": "settings",
    "interview-hr": "users",
    "interview-intro": "user",
    "interview-technical": "code",
    "interview-mock": "video",
    "dash-chat": "message",
    "dash-library": "file-text",
    "dash-interview": "briefcase",
    "dash-mcq": "clipboard-check",
}

PAGES = {
    "Dashboard": """
    <div class="hero">
        <div class="eyebrow">YOUR CAREER WORKSPACE</div>
        <h1>Prepare smarter. Get career-ready.</h1>
        <p>Your AI-powered placement companion for learning from your
        materials, practising interviews and building confidence.</p>
        <div class="hero-pills">
            <span>Gemini AI</span>
            <span>PDF knowledge base</span>
            <span>RAG powered</span>
        </div>
    </div>
    <div class="section-title">Workspace overview</div>
    <div class="stats">
        <div class="stat"><div class="stat-label">AI ASSISTANT</div>
        <div class="stat-value">Ready</div><div class="stat-note">Connected to your RAG system</div></div>
        <div class="stat"><div class="stat-label">KNOWLEDGE BASE</div>
        <div class="stat-value">Connected</div><div class="stat-note">ChromaDB vector store</div></div>
        <div class="stat"><div class="stat-label">AI PROVIDER</div>
        <div class="stat-value">Gemini</div><div class="stat-note">Google Generative AI</div></div>
        <div class="stat"><div class="stat-label">WORKSPACE</div>
        <div class="stat-value">Active</div><div class="stat-note">Placement preparation</div></div>
    </div>
    <div class="section-title">Continue your preparation</div>
    """,
    "AI Chat Assistant": """
    <div class="page-head">
        <div class="eyebrow">YOUR AI STUDY PARTNER</div>
        <h1>AI Chat Assistant</h1>
        <p>Ask questions grounded in your uploaded placement preparation PDFs.</p>
    </div>
    <div class="notice"><b>RAG assistant connected</b>
    <span>Your existing Gemini + ChromaDB question-answering pipeline is used below.</span></div>
    """,
    "PDF Document Library": """
    <div class="page-head"><div class="eyebrow">KNOWLEDGE MANAGEMENT</div>
    <h1>PDF Document Library</h1><p>Your learning resources and searchable knowledge base.</p></div>
    <div class="feature-panel"><h3>Document library</h3>
    <p>Your existing PDF processing and ChromaDB indexing are preserved. Document upload controls are not connected in this frontend yet.</p>
    <span class="soft-tag">Existing knowledge base preserved</span></div>
    """,
    "Chat History": """
    <div class="page-head"><div class="eyebrow">RECENT ACTIVITY</div>
    <h1>Chat History</h1><p>Review this session's conversation history.</p></div>
    <div class="feature-panel"><h3>Current chat session</h3>
    <p>Your current conversation is available in the AI Chat Assistant. Persistent chat-history browsing is not implemented yet.</p></div>
    """,
    "Interview Preparation": """
    <div class="page-head"><div class="eyebrow">PRACTISE WITH PURPOSE</div>
    <h1>Interview Preparation</h1>
    <p>Build confidence for technical and HR interview rounds.</p></div>
    """,
    "MCQ Generator": """
    <div class="page-head"><div class="eyebrow">TEST YOUR KNOWLEDGE</div>
    <h1>MCQ Generator</h1><p>Prepare with multiple-choice practice based on your study topics.</p></div>
    <div class="feature-panel"><h3>Practice question generator</h3>
    <p>The frontend section is ready. MCQ generation requires a separate backend function. Your existing RAG system remains untouched.</p></div>
    """,
    "Analytics": """
    <div class="page-head"><div class="eyebrow">YOUR PROGRESS</div>
    <h1>Learning Analytics</h1><p>A clear view of your preparation activity.</p></div>
    <div class="feature-panel"><h3>Analytics workspace</h3>
    <p>Usage and performance metrics will appear when event tracking and persistent history are added.</p></div>
    """,
}

def make_css(theme_name, accent_name):
    t = DARK if theme_name == "Dark" else LIGHT
    accent = ACCENTS.get(accent_name, ACCENTS["Mocha"])
    icon_css = "\n".join(
        f".{class_name} {{ --icon-mask: url(\"data:image/svg+xml,"
        f"%3Csvg xmlns='http://www.w3.org/2000/svg' width='24' height='24' "
        f"viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.8' "
        f"stroke-linecap='round' stroke-linejoin='round'%3E{quote(LUCIDE_ICONS[icon], safe='')}%3C/svg%3E\"); }}"
        for class_name, icon in ICON_CLASSES.items()
    )
    return f"""
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Inter:wght@500;600;700;800&display=swap');
    :root {{
        --bg:{t['bg']}; --surface:{t['surface']}; --surface2:{t['surface2']};
        --text:{t['text']}; --muted:{t['muted']}; --border:{t['border']};
        --sidebar:{t['sidebar']}; --shadow:{t['shadow']}; --accent:{accent};
        --hero1:{t['hero1']}; --hero2:{t['hero2']}; --field:{t['field']};
    }}
    body, .gradio-container {{background:var(--bg)!important;color:var(--text)!important;font-family:'DM Sans','Inter',sans-serif!important;}}
    .gradio-container {{max-width:1600px!important;padding:18px!important;background:linear-gradient(135deg,var(--bg),var(--surface2))!important;}}
    footer {{display:none!important;}}
    #welcome-screen {{position:fixed!important;inset:0!important;z-index:9999!important;width:100vw!important;height:100vh!important;margin:0!important;padding:24px!important;display:flex!important;flex-direction:column!important;align-items:center!important;justify-content:center!important;gap:0!important;overflow:hidden!important;background:#F7F1E7!important;color:#211B16!important;}}
    #welcome-screen::before {{content:'';position:absolute;inset:-18%;pointer-events:none;background:radial-gradient(ellipse at 24% 28%,rgba(255,255,255,.62),transparent 42%),radial-gradient(ellipse at 78% 72%,rgba(218,198,168,.26),transparent 44%);animation:welcome-gradient 32s ease-in-out infinite alternate;}}
    .welcome-art {{position:absolute;inset:0;overflow:hidden;pointer-events:none;}}
    .welcome-orb {{position:absolute;display:block;border-radius:50%;background:rgba(207,187,155,.17);border:1px solid rgba(176,137,104,.13);}}
    .welcome-orb-one {{width:190px;height:190px;top:13%;left:12%;animation:welcome-float-one 29s ease-in-out infinite;}}
    .welcome-orb-two {{width:270px;height:270px;right:9%;top:17%;background:rgba(232,220,201,.24);animation:welcome-float-two 35s ease-in-out infinite;}}
    .welcome-orb-three {{width:150px;height:150px;left:24%;bottom:8%;background:rgba(176,137,104,.09);animation:welcome-float-two 31s ease-in-out infinite reverse;}}
    .welcome-shape {{position:absolute;display:block;border:1px solid rgba(121,85,72,.13);}}
    .welcome-shape-one {{width:42px;height:42px;right:25%;bottom:19%;transform:rotate(35deg);animation:welcome-float-one 33s ease-in-out infinite;}}
    .welcome-shape-two {{width:22px;height:22px;left:31%;top:24%;border-radius:5px;transform:rotate(18deg);animation:welcome-float-two 27s ease-in-out infinite;}}
    .welcome-content {{position:relative;z-index:1;width:min(760px,100%);margin:0 auto;text-align:center;animation:welcome-fade-in .9s ease-out both;}}
    .welcome-logo {{display:block;width:72px;height:72px;margin:0 auto 22px;color:#171411;}}
    #welcome-screen .welcome-logo path:first-child,#welcome-screen .welcome-logo circle {{fill:#171411!important;}}
    #welcome-screen .welcome-logo path:nth-child(2) {{fill:none!important;stroke:#171411!important;}}
    .welcome-content h1 {{max-width:760px;margin:0 auto;color:#211B16;font:700 clamp(30px,5vw,48px)/1.16 'Inter','DM Sans',sans-serif;letter-spacing:-1.4px;}}
    .welcome-content p {{margin:17px auto 0;color:#6F5C4B;font:400 clamp(15px,2vw,18px)/1.6 'DM Sans','Inter',sans-serif;}}
    #welcome-screen .welcome-start {{position:relative;z-index:1;align-self:center!important;flex:0 0 auto!important;width:fit-content!important;min-width:158px!important;max-width:220px!important;margin:28px auto 0!important;padding:12px 24px!important;border:1px solid #B08968!important;border-radius:12px!important;background:#B08968!important;color:#fff!important;font-size:15px!important;font-weight:650!important;box-shadow:0 6px 18px rgba(78,56,45,.12)!important;transition:background .2s ease,transform .2s ease,box-shadow .2s ease!important;animation:welcome-fade-in .9s .16s ease-out both;}}
    #welcome-screen .welcome-start:hover {{background:#946E52!important;transform:translateY(-2px);box-shadow:0 9px 22px rgba(78,56,45,.16)!important;}}
    @keyframes welcome-fade-in {{from {{opacity:0;transform:translateY(12px);}} to {{opacity:1;transform:translateY(0);}}}}
    @keyframes welcome-gradient {{from {{transform:translate3d(-1%,0,0) scale(1);}} to {{transform:translate3d(1%,1%,0) scale(1.03);}}}}
    @keyframes welcome-float-one {{0%,100% {{translate:0 0;}} 50% {{translate:12px -16px;}}}}
    @keyframes welcome-float-two {{0%,100% {{translate:0 0;}} 50% {{translate:-14px 12px;}}}}
    @media(max-width:600px) {{#welcome-screen {{padding:22px!important;}} .welcome-logo {{width:54px;height:54px;margin-bottom:18px;}} .welcome-content h1 {{font-size:clamp(28px,8vw,38px);letter-spacing:-.8px;}} .welcome-orb-one {{width:130px;height:130px;}} .welcome-orb-two {{width:185px;height:185px;}}}}
    @media(prefers-reduced-motion:reduce) {{#welcome-screen *,#welcome-screen::before {{animation:none!important;scroll-behavior:auto!important;}}}}
    #app-header {{background:var(--surface);border:1px solid var(--border);border-radius:18px;padding:15px 22px;margin-bottom:16px;box-shadow:var(--shadow);}}
    #app-header h1 {{font:800 21px 'Inter','DM Sans',sans-serif;color:var(--text);margin:0;letter-spacing:-.5px;}}
    #app-header p {{color:var(--muted);font-size:12px;margin:4px 0 0;}}
    #sidebar {{background:var(--sidebar);border:1px solid var(--border);border-radius:20px;padding:12px;box-shadow:var(--shadow);min-height:690px;}}
    .brand-small {{color:var(--muted);font-size:10px;font-weight:800;letter-spacing:1.5px;padding:8px 10px 12px;text-transform:uppercase;}}
    .nav-button {{background:transparent!important;border:1px solid transparent!important;color:var(--text)!important;text-align:left!important;border-radius:12px!important;min-height:44px!important;font-weight:650!important;font-size:13px!important;padding:8px 12px 8px 42px!important;position:relative!important;transition:all .18s ease!important;}}
    .nav-button::before {{content:'';position:absolute;left:13px;top:50%;width:20px;height:20px;transform:translateY(-50%);background:var(--accent);mask:var(--icon-mask) center / contain no-repeat;-webkit-mask:var(--icon-mask) center / contain no-repeat;}}
    {icon_css}
    .nav-button:hover {{background:rgba(255,252,247,.72)!important;color:#332820!important;border-color:#E5D9CA!important;transform:translateX(2px);}}
    .nav-active {{background:#795548!important;border-color:#795548!important;color:white!important;box-shadow:0 6px 14px rgba(78,56,45,.12)!important;}}
    .nav-active::before {{background:white;}}
    #content {{padding:2px 5px;min-height:690px;}}
    .hero {{background:linear-gradient(120deg,var(--hero1),var(--hero2));border:1px solid var(--border);border-radius:22px;padding:30px;margin-bottom:20px;}}
    .eyebrow {{color:#795548;font-size:10px;font-weight:800;letter-spacing:1.8px;}}
    .hero h1 {{color:var(--text);font:800 clamp(24px,3vw,34px) 'Inter','DM Sans',sans-serif;margin:12px 0 8px;letter-spacing:-1px;}}
    .hero p,.page-head p {{color:var(--muted);font-size:14px;line-height:1.7;max-width:720px;}}
    .hero-pills {{display:flex;flex-wrap:wrap;gap:8px;margin-top:19px;}}
    .hero-pills span,.soft-tag {{background:var(--surface);border:1px solid var(--border);border-radius:30px;padding:7px 11px;color:var(--muted);font-size:11px;}}
    .section-title {{font:700 17px 'Inter','DM Sans',sans-serif;color:var(--text);margin:23px 0 13px;}}
    .stats {{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;}}
    .stat,.feature-panel {{background:var(--surface);border:1px solid var(--border);border-radius:16px;padding:19px;box-shadow:var(--shadow);}}
    .stat-label {{color:var(--muted);font-size:10px;font-weight:700;letter-spacing:1px;}}
    .stat-value {{color:var(--text);font:800 21px 'Inter','DM Sans',sans-serif;margin:11px 0 4px;}}
    .stat-note {{color:var(--muted);font-size:11px;}}
    .page-head {{padding:10px 4px 15px;}}
    .page-head h1 {{color:var(--text);font:800 28px 'Inter','DM Sans',sans-serif;margin:7px 0;}}
    .feature-panel {{margin-bottom:12px;}}
    .feature-icon {{width:42px;height:42px;display:grid;place-items:center;background:color-mix(in srgb,var(--accent) 14%,var(--surface));color:var(--accent);border-radius:13px;font-size:20px;margin-bottom:14px;}}
    .feature-panel h3 {{color:var(--text);font:700 15px 'Inter','DM Sans',sans-serif;margin:0 0 8px;}}
    .feature-panel p {{color:var(--muted);font-size:13px;line-height:1.7;}}
    .notice {{display:flex;flex-direction:column;gap:6px;padding:17px;border-radius:14px;border:1px solid var(--border);background:var(--surface);color:var(--accent);}}
    .notice span {{color:var(--muted);font-size:12px;}}
    .dash-card,.interview-option {{background:var(--surface)!important;color:var(--text)!important;border:1px solid var(--border)!important;border-radius:16px!important;min-height:125px!important;white-space:pre-wrap!important;text-align:left!important;line-height:1.65!important;box-shadow:var(--shadow)!important;transition:all .2s ease!important;}}
    .dash-card {{display:flex!important;align-items:center!important;justify-content:center!important;gap:10px!important;padding:16px!important;min-height:88px!important;font-size:15px!important;font-weight:650!important;white-space:normal!important;text-align:center!important;line-height:1.35!important;}}
    .dash-card::before {{content:'';display:block;flex:0 0 20px;width:20px;height:20px;background:var(--accent);mask:var(--icon-mask) center / contain no-repeat;-webkit-mask:var(--icon-mask) center / contain no-repeat;}}
    .interview-option {{position:relative!important;padding:14px 16px 14px 48px!important;font-size:14px!important;line-height:1.4!important;}}
    .interview-option::before {{content:'';position:absolute;left:17px;top:20px;width:20px;height:20px;background:var(--accent);mask:var(--icon-mask) center / contain no-repeat;-webkit-mask:var(--icon-mask) center / contain no-repeat;}}
    .dash-card:hover,.interview-option:hover {{border-color:var(--accent)!important;transform:translateY(-3px);}}
    #chat-area {{background:var(--surface);border:1px solid var(--border);border-radius:17px;padding:15px;margin-top:12px;}}
    #question-box textarea {{background:var(--field)!important;color:var(--text)!important;border-color:var(--border)!important;}}
    #ask-button button {{background:var(--accent)!important;color:white!important;border:0!important;border-radius:11px!important;}}
    #theme-dock,#settings-card {{background:var(--surface);border:1px solid var(--border);border-radius:15px;padding:12px;box-shadow:var(--shadow);}}
    #settings-card label,#settings-card p {{color:var(--text)!important;}}
    .settings-caption {{color:var(--muted)!important;font-size:12px;line-height:1.6;}}
    #interview-panel {{background:var(--surface);border:1px solid var(--border);border-radius:17px;padding:17px;}}
    #interview-question {{background:var(--surface2);border:1px solid var(--border);border-radius:13px;padding:14px;}}
    button.primary,.primary button,button.variant-primary {{background:#795548!important;color:white!important;border:1px solid #795548!important;border-radius:11px!important;min-height:42px!important;box-shadow:none!important;transition:all .18s ease!important;}}
    button.primary:hover,.primary button:hover,button.variant-primary:hover {{background:#5D4037!important;border-color:#5D4037!important;}}
    button.secondary,.secondary button {{background:#F9F6F0!important;color:#332820!important;border:1px solid #E5D9CA!important;border-radius:11px!important;min-height:42px!important;}}
    input,textarea,select,.gradio-dropdown,.gradio-textbox,.gradio-radio,.gradio-checkbox {{border-radius:11px!important;border-color:#E5D9CA!important;}}
    .gradio-container label,.gradio-container .wrap {{color:var(--text)!important;}}
    .stat,.feature-panel,.dash-card,.interview-option,#chat-area,#interview-panel,#settings-card {{transition:box-shadow .18s ease,border-color .18s ease,transform .18s ease;}}
    .stat:hover,.feature-panel:hover {{border-color:#B08968!important;box-shadow:0 10px 24px rgba(78,56,45,.10)!important;}}
    @media(max-width:1000px) {{.gradio-container {{padding:10px!important;}}.stats {{grid-template-columns:repeat(2,minmax(0,1fr));}}#sidebar {{min-height:auto;}}}}
    @media(max-width:700px) {{.gradio-container {{padding:6px!important;}}.stats {{grid-template-columns:1fr;}}.hero {{padding:22px 18px;}}.hero h1 {{font-size:26px!important;}}#app-header {{padding:13px 16px;}}.nav-button button {{min-height:42px!important;}}}}
    """

def chat_response(message, history, response_style, conversation_id):
    history = history or []
    if not message or not message.strip():
        return history, "", conversation_id
    try:
        if not conversation_id:
            conversation_id = new_conversation(message.strip()[:48])
        result = answer_question(message.strip())
        sources = None
        if isinstance(result, tuple):
            answer = result[0]
            sources = result[1] if len(result) > 1 else None
        elif isinstance(result, dict):
            answer = result.get("answer", result.get("response", str(result)))
            sources = result.get("sources")
        else:
            answer = result
        answer_text = str(answer)
        if response_style == "Detailed":
            answer_text += "\n\nWould you like an example or a step-by-step explanation?"
        if sources:
            source_text = "\n".join(f"- {s}" for s in sources) if isinstance(sources, (list, tuple)) else str(sources)
            answer_text += "\n\n**PDF Sources:**\n" + source_text
        save_chat_message(conversation_id, "user", message.strip())
        save_chat_message(conversation_id, "assistant", answer_text)
    except Exception as exc:
        answer_text = f"Unable to process this question:\n{exc}"
    return history + [
        {"role": "user", "content": message},
        {"role": "assistant", "content": answer_text}
    ], "", conversation_id

def navigate(page):
    nav_classes = {
        "Dashboard": "dashboard",
        "AI Chat Assistant": "chat",
        "PDF Document Library": "library",
        "Chat History": "history",
        "Interview Preparation": "interview",
        "MCQ Generator": "mcq",
        "Analytics": "analytics",
        "Settings": "settings",
    }
    return (
        PAGES.get(page, PAGES["Dashboard"]),
        gr.update(visible=(page == "AI Chat Assistant")),
        gr.update(visible=(page == "Dashboard")),
        gr.update(visible=(page == "Settings")),
        gr.update(visible=(page == "Interview Preparation")),
        gr.update(visible=(page == "PDF Document Library")),
        gr.update(visible=(page == "Chat History")),
        gr.update(visible=(page == "MCQ Generator")),
        gr.update(visible=(page == "Analytics")),
        page,
        *[gr.update(elem_classes=["nav-button", f"nav-{nav_classes[name]}", "nav-active"] if name == page else ["nav-button", f"nav-{nav_classes[name]}"])
          for name, _ in NAV]
    )

# ---------------- Interview callbacks ----------------

def select_interview(option):
    is_technical = option == "Technical Interview"
    is_intro = option == "Self Introduction"
    title = {
        "HR Interview": "### HR Interview",
        "Technical Interview": "### Technical Interview",
        "Self Introduction": "### Self Introduction",
        "Mock Interview": "### Mock Interview",
    }[option]
    interview_visible = not is_intro
    return (
        option,
        title,
        gr.update(visible=is_technical),                         # technical subject
        gr.update(visible=interview_visible),                    # setup heading
        gr.update(visible=interview_visible),                    # difficulty
        gr.update(visible=interview_visible),                    # question count
        gr.update(visible=interview_visible),                    # start button
        gr.update(visible=interview_visible, value="Choose your settings and select **Start Interview**."),
        gr.update(visible=interview_visible, value="### Your question will appear here."),
        gr.update(visible=interview_visible, value=""),         # answer input
        gr.update(visible=interview_visible, interactive=False),# submit
        gr.update(visible=interview_visible, interactive=False),# hint
        gr.update(visible=interview_visible, interactive=False),# pause
        gr.update(visible=interview_visible, interactive=False),# resume
        gr.update(visible=interview_visible, interactive=False),# end
        gr.update(visible=interview_visible, value=""),         # hint output
        gr.update(visible=interview_visible, value=""),         # evaluation
        gr.update(visible=interview_visible, value=""),         # final report
        gr.update(visible=is_intro),                             # intro divider
        gr.update(visible=is_intro),                             # intro heading
        gr.update(visible=is_intro, value=""),                  # intro textbox
        gr.update(visible=is_intro),                             # analyse button
        gr.update(visible=is_intro, value=""),                  # intro result
        None,                                                    # reset interview session state
    )

def start_interview_callback(option, subject, difficulty, count):
    try:
        if option == "Self Introduction":
            return (
                None, "Self Introduction mode selected. Enter your introduction below.",
                "Use the Self Introduction Analyzer below.", "", "",
                gr.update(interactive=False), gr.update(interactive=False),
                gr.update(interactive=False), gr.update(interactive=False)
            )
        kind = {
            "HR Interview": "HR",
            "Technical Interview": "Technical",
            "Mock Interview": "Mock",
        }[option]
        session, greeting, question = start_session(
            interview_type=kind,
            subject=subject,
            difficulty=difficulty,
            question_count=int(count),
        )
        return (
            session, f"**Interview started**\n\n{greeting}",
            f"### Question 1\n\n{question}", "", "",
            gr.update(interactive=True), gr.update(interactive=True),
            gr.update(interactive=True), gr.update(interactive=True)
        )
    except Exception as exc:
        return (
            None, f"Unable to start interview: {exc}", "", "", "",
            gr.update(interactive=False), gr.update(interactive=False),
            gr.update(interactive=False), gr.update(interactive=False)
        )

def submit_interview_callback(session, answer):
    try:
        if not session:
            raise ValueError("Please start an interview first.")
        if session.get("status") != "active":
            raise ValueError("The interview is not active. Resume it before submitting.")
        updated, result = submit_answer(session, answer)
        evaluation = result["evaluation"]
        scores = evaluation.get("scores", {})
        lines = [
            "### AI Answer Evaluation",
            f"**Overall Score: {evaluation.get('overall_score', 0)}/10**",
            "",
            "**Individual Scores**",
        ]
        for name, score in scores.items():
            lines.append(f"- {name.replace('_', ' ').title()}: **{score}/10**")
        lines += ["", "**Feedback**", evaluation.get("feedback", ""), "", "**Strengths**"]
        lines += [f"- {x}" for x in evaluation.get("strengths", [])]
        lines += ["", "**Areas to Improve**"]
        lines += [f"- {x}" for x in evaluation.get("improvements", [])]
        if evaluation.get("missing_concepts"):
            lines += ["", "**Missing Concepts**"]
            lines += [f"- {x}" for x in evaluation["missing_concepts"]]
        if evaluation.get("correct_explanation"):
            lines += ["", "**Suggested Explanation**", evaluation["correct_explanation"]]
        evaluation_text = "\n".join(lines)

        if result["completed"]:
            report = result["report"]
            try:
                import uuid
                save_interview_session({
                    "id": str(uuid.uuid4()),
                    "interview_type": updated.get("interview_type", updated.get("type", "Interview")),
                    "score": float(report.get("overall_score", 0)),
                    "total_questions": int(report.get("total_questions", 0)),
                    "created_at": datetime.now().isoformat(timespec="seconds"),
                    "status": "completed",
                })
            except Exception:
                pass
            report_lines = [
                "## Interview Completed!",
                f"**Overall Score: {report.get('overall_score', 0)}/10**",
                f"- Questions answered: {report.get('total_questions', 0)}",
                f"- Answers scoring 6 or above: {report.get('correct_answers', 0)}",
                "", "### Summary", report.get("summary", ""),
                "", "### Strengths",
            ]
            report_lines += [f"- {x}" for x in report.get("strengths", [])]
            report_lines += ["", "### Improvements"]
            report_lines += [f"- {x}" for x in report.get("improvements", [])]
            report_lines += ["", "### Practice Plan"]
            report_lines += [f"- {x}" for x in report.get("practice_plan", [])]
            report_lines += ["", "### Recommended Questions"]
            report_lines += [f"- {x}" for x in report.get("recommended_questions", [])]
            return (
                updated, "Interview completed. Your report has been saved.",
                "### Interview Completed", evaluation_text, "\n".join(report_lines),
                gr.update(interactive=False), gr.update(interactive=False),
                gr.update(interactive=False), gr.update(interactive=False)
            )
        return (
            updated, "Answer evaluated. Continue with the next question.",
            f"### Question {updated['question_number']}\n\n{result['next_question']}",
            evaluation_text, "",
            gr.update(interactive=True), gr.update(interactive=True),
            gr.update(interactive=True), gr.update(interactive=True)
        )
    except Exception as exc:
        return (
            session, f"Unable to evaluate answer: {exc}", "",
            f"**Error:** {exc}", "",
            gr.update(interactive=True), gr.update(interactive=True),
            gr.update(interactive=True), gr.update(interactive=True)
        )

def pause_interview_callback(session):
    if not session or session.get("status") != "active":
        return session, "There is no active interview to pause.", gr.update(), gr.update()
    session["status"] = "paused"
    return session, "⏸ Interview paused. Resume when ready.", gr.update(interactive=False), gr.update(interactive=True)

def resume_interview_callback(session):
    if not session or session.get("status") != "paused":
        return session, "There is no paused interview.", gr.update(), gr.update()
    session["status"] = "active"
    return session, "▶ Interview resumed.", gr.update(interactive=True), gr.update(interactive=False)

def end_interview_callback(session):
    try:
        if not session:
            raise ValueError("No interview session found.")
        if session.get("status") == "completed":
            raise ValueError("This interview is already completed.")
        report = end_session(session)
        lines = [
            "## Interview Ended",
            f"**Overall Score: {report.get('overall_score', 0)}/10**",
            f"Questions answered: {report.get('total_questions', 0)}",
            "", "### Summary", report.get("summary", ""),
            "", "### Strengths",
        ]
        lines += [f"- {x}" for x in report.get("strengths", [])]
        lines += ["", "### Improvements"]
        lines += [f"- {x}" for x in report.get("improvements", [])]
        lines += ["", "### Practice Plan"]
        lines += [f"- {x}" for x in report.get("practice_plan", [])]
        return (
            session, "Interview ended. Your report has been saved.",
            "\n".join(lines), gr.update(interactive=False),
            gr.update(interactive=False), gr.update(interactive=False),
            gr.update(interactive=False)
        )
    except Exception as exc:
        return session, f"Unable to end interview: {exc}", "", gr.update(), gr.update(), gr.update(), gr.update()

def hint_interview_callback(session):
    try:
        return "**AI Hint:** " + get_hint(session)
    except Exception as exc:
        return f"Unable to generate hint: {exc}"

def analyse_introduction_callback(introduction):
    try:
        result = analyse_self_introduction(introduction)
        lines = [
            "## Self Introduction Analysis",
            f"**Overall Score: {result.get('overall_score', 0)}/10**",
            "", "### Strengths",
        ]
        lines += [f"- {x}" for x in result.get("strengths", [])]
        lines += ["", "### Grammar Mistakes"]
        lines += [f"- {x}" for x in result.get("grammar_mistakes", [])]
        lines += ["", "### Missing Details"]
        lines += [f"- {x}" for x in result.get("missing_details", [])]
        lines += ["", "### Unnecessary Details"]
        lines += [f"- {x}" for x in result.get("unnecessary_details", [])]
        lines += ["", "### Improvements"]
        lines += [f"- {x}" for x in result.get("improvements", [])]
        lines += ["", "### Improved Introduction", result.get("improved_introduction", "")]
        return "\n".join(lines)
    except Exception as exc:
        return f"Unable to analyse introduction: {exc}"

def clear_chat():
    return [], "Current conversation cleared."


def _document_rows(search=""):
    rows=get_documents(search or "")
    table=[[r["filename"],f'{r["size_bytes"]/1024:.1f} KB',r["uploaded_at"],r["pages"],r["chunks"],r["status"],r["id"][:12]] for r in rows]
    choices=[(f'{r["filename"]} ({r["id"][:8]})',r["id"]) for r in rows]
    return table,gr.update(choices=choices,value=None),f"**{len(rows)} document(s)**"

def upload_documents(files):
    if not files: return "Choose PDF files first.",*_document_rows()
    notes=[]
    for f in files:
        try: notes.append(upload_pdf(f))
        except Exception as e: notes.append(f"ERROR: {Path(f).name}: {e}")
    table,choices,count=_document_rows()
    return "\n".join(notes),table,choices,count

def delete_document_callback(doc_id):
    if not doc_id: return "Select a document.",*_document_rows()
    try: msg=remove_document(doc_id)
    except Exception as e: msg=f"Delete failed: {e}"
    table,choices,count=_document_rows()
    return msg,table,choices,count

def _history_rows(search=""):
    rows=conversations(search or "")
    table=[[r["title"],r["updated_at"],r["message_count"],r["id"]] for r in rows]
    choices=[(f'{r["title"]} · {r["updated_at"]}',r["id"]) for r in rows]
    return table,gr.update(choices=choices,value=None)

def open_saved_chat(cid):
    if not cid: return [],None,"Choose a conversation."
    hist=[{"role":r["role"],"content":r["content"]} for r in messages(cid)]
    return hist,cid,f"Loaded {len(hist)} messages."

def create_saved_chat():
    return [],new_conversation("New conversation"),"New conversation created."

def rename_saved_chat(cid,title):
    if not cid: return "Choose a conversation.",*_history_rows()
    rename_chat(cid,title)
    table,choices=_history_rows()
    return "Conversation renamed.",table,choices

def delete_saved_chat(cid):
    if not cid: return "Choose a conversation.",*_history_rows()
    delete_chat(cid)
    table,choices=_history_rows()
    return "Conversation deleted.",table,choices

def clear_saved_chats():
    clear_chat_history()
    table,choices=_history_rows()
    return "All saved conversations deleted.",table,choices

def _get_pdf_context():
    if not get_documents(): return ""
    try:
        result=answer_question("Summarize the main factual study material in the uploaded PDFs for creating multiple-choice questions.")
        return str(result[0] if isinstance(result,tuple) else result)
    except Exception: return ""

def create_mcq(subject,difficulty,count,source,topic):
    try:
        context=_get_pdf_context() if source=="Uploaded PDF documents" else ""
        qs=generate_mcqs(subject,difficulty,int(count),source,topic or "",context)
        return qs,0,{},time.time(),f"Generated {len(qs)} questions.",f"### Question 1 of {len(qs)}\n\n{qs[0]['question']}",gr.update(choices=qs[0]["options"],value=None),gr.update(interactive=True),""
    except Exception as e:
        return [],0,{},0,f"**Generation failed:** {e}","Generate a quiz to begin.",gr.update(choices=[],value=None),gr.update(interactive=False),""

def submit_mcq(qs,index,selected,selections):
    if not qs: return selections,"Generate a quiz first.",gr.update()
    if not selected: return selections,"Select an answer first.",gr.update()
    selections=dict(selections or {}); selections[str(index)]=selected
    q=qs[index]
    msg=("✅ **Correct!**" if selected==q["correct_answer"] else f"❌ **Incorrect. Correct answer: {q['correct_answer']}**")
    return selections,msg+"\n\n**Explanation:** "+q["explanation"],gr.update(interactive=False)

def change_mcq(qs,index,selections,step):
    if not qs: return index,"Generate a quiz first.",gr.update(choices=[],value=None),gr.update(interactive=False),""
    index=max(0,min(len(qs)-1,index+step)); q=qs[index]
    selected=(selections or {}).get(str(index))
    return index,f"### Question {index+1} of {len(qs)}\n\n{q['question']}",gr.update(choices=q["options"],value=selected),gr.update(interactive=(selected is None)),""

def complete_mcq(subject,topic,difficulty,qs,selections,started):
    if not qs: return "No active quiz."
    try:
        result=finish_quiz(subject,topic,difficulty,qs,selections or {},started or time.time())
        a=result["attempt"]
        out=[f"## Quiz Results\n**Score: {a['correct']}/{a['total']} ({a['percentage']}%)**",
             f"Unanswered: {result['unanswered']} · Time: {a['duration_seconds']//60}m {a['duration_seconds']%60}s","### Answer review"]
        for i,x in enumerate(result["answers"]):
            out += [f"**{i+1}. {x['question']}**",f"- Selected: {x['selected'] or 'Not answered'}",
                    f"- Correct: {x['correct']}",f"- Explanation: {qs[i].get('explanation','')}"]
        return "\n\n".join(out)
    except Exception as e: return f"Could not save results: {e}"

def refresh_analytics():
    d=get_analytics()
    cards=(f"**PDF documents:** {d['documents']} · **Conversations:** {d['conversations']} · "
           f"**MCQ attempts:** {d['quiz_attempts']} · **Questions answered:** {d['questions_answered']} · "
           f"**Average MCQ score:** {d['average_score']:.1f}% · **Interview sessions:** {d['interviews']}")
    quiz=[[x["created_at"][:10],x["percentage"],x["subject"]] for x in d["quiz_trend"]]
    subs=[[x["subject"],round(x["average"],1),x["attempts"]] for x in d["subjects"]]
    ints=[[x["created_at"][:10],x["score"],x["interview_type"]] for x in d["interviews_trend"]]
    acts=[[x["day"],x["activity"]] for x in d["activity"]]
    return cards,f"Indexed pages: {d['pages']} · Chunks: {d['chunks']}",quiz,subs,ints,acts,"\n".join("- "+x for x in d["insights"])

# ---------------- Build Gradio application ----------------

with gr.Blocks(title="PlacementAI | Career Preparation") as demo:
    current_page = gr.State("Dashboard")
    sidebar_collapsed = gr.State(False)
    chat_history_state = gr.State([])
    conversation_id_state = gr.State(None)
    mcq_questions_state = gr.State([])
    mcq_index_state = gr.State(0)
    mcq_selections_state = gr.State({})
    mcq_started_state = gr.State(0)
    interview_option_state = gr.State("HR Interview")
    interview_session_state = gr.State(None)

    with gr.Column(elem_id="welcome-screen") as welcome_screen:
        gr.HTML("""
        <div class="welcome-art" aria-hidden="true">
            <span class="welcome-orb welcome-orb-one"></span>
            <span class="welcome-orb welcome-orb-two"></span>
            <span class="welcome-orb welcome-orb-three"></span>
            <span class="welcome-shape welcome-shape-one"></span>
            <span class="welcome-shape welcome-shape-two"></span>
        </div>
        <div class="welcome-content">
            <svg class="welcome-logo" viewBox="0 0 64 64" role="img" aria-label="Graduation cap">
                <path fill="currentColor" d="M4 23 32 9l28 14-28 14L4 23Z"/>
                <path d="M14 28v12c10 6 26 6 36 0V28M60 23v18"
                      fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
                <circle cx="60" cy="44" r="2.5" fill="currentColor"/>
            </svg>
            <h1>AI Placement Preparation Assistant</h1>
            <p>Your Smart Interview Preparation Companion</p>
        </div>
        """)
        welcome_get_started = gr.Button("Get Started", elem_classes=["welcome-start"])

    gr.HTML("""
    <div id="app-header">
        <h1>PlacementAI</h1>
        <p>AI-powered career preparation workspace</p>
    </div>
    """)
    style_output = gr.HTML(value=f"<style>{make_css('Light', 'Mocha')}</style>")

    with gr.Row(equal_height=False):
        with gr.Column(scale=1, min_width=205) as sidebar_column:
            with gr.Column(elem_id="sidebar"):
                gr.HTML('<div class="brand-small">WORKSPACE NAVIGATION</div>')
                nav_buttons = {}
                for label, glyph in NAV:
                    nav_key = {
                        "Dashboard": "dashboard",
                        "AI Chat Assistant": "chat",
                        "PDF Document Library": "library",
                        "Chat History": "history",
                        "Interview Preparation": "interview",
                        "MCQ Generator": "mcq",
                        "Analytics": "analytics",
                        "Settings": "settings",
                    }[label]
                    nav_buttons[label] = gr.Button(
                        glyph,
                        elem_classes=["nav-button", f"nav-{nav_key}", "nav-active"] if label == "Dashboard" else ["nav-button", f"nav-{nav_key}"]
                    )
                gr.HTML('<div class="brand-small">PREFERENCES</div>')
                with gr.Column(elem_id="theme-dock"):
                    theme_choice = gr.Radio(["Light", "Dark"], value="Light", label="Appearance", container=False)
                    accent_choice = gr.Dropdown(list(ACCENTS.keys()), value="Mocha", label="Accent colour")
                collapse_btn = gr.Button("⇤  Collapse sidebar", size="sm")

        with gr.Column(scale=4, elem_id="content"):
            expand_btn = gr.Button("⇥  Expand navigation", visible=False, size="sm")
            page_content = gr.HTML(PAGES["Dashboard"])

            with gr.Column(visible=True) as dashboard_cards:
                with gr.Row():
                    dash_chat = gr.Button("Chat", elem_classes=["dash-card", "dash-chat"])
                    dash_docs = gr.Button("Library", elem_classes=["dash-card", "dash-library"])
                with gr.Row():
                    dash_interview = gr.Button("Interview", elem_classes=["dash-card", "dash-interview"])
                    dash_mcq = gr.Button("MCQ", elem_classes=["dash-card", "dash-mcq"])

            with gr.Column(visible=False, elem_id="chat-area") as chat_area:
                chatbot = gr.Chatbot(label="PlacementAI Assistant", height=420)
                with gr.Row():
                    question_box = gr.Textbox(placeholder="Ask a question from your PDFs...", show_label=False, lines=2, scale=5, elem_id="question-box")
                    ask_button = gr.Button("Ask AI", variant="primary", scale=1, elem_id="ask-button")
                response_style = gr.Radio(["Concise", "Detailed"], value="Concise", label="Response style")
                with gr.Row():
                    clear_chat_btn = gr.Button("Clear this chat", size="sm")
                    chat_status = gr.Markdown("")

            with gr.Column(visible=False, elem_id="chat-area") as documents_area:
                gr.Markdown("## PDF Document Library\nUpload, index, search and manage your PDFs.")
                pdf_files = gr.File(label="Upload PDF documents",file_count="multiple",file_types=[".pdf"],type="filepath")
                upload_docs_btn = gr.Button("Upload and Index PDFs",variant="primary")
                docs_status = gr.Markdown("")
                docs_search = gr.Textbox(label="Search documents",placeholder="Search by filename")
                docs_table = gr.Dataframe(headers=["Document","Size","Uploaded","Pages","Chunks","Status","ID"],interactive=False)
                docs_delete_choice = gr.Dropdown(label="Select document to delete",choices=[])
                docs_delete_btn = gr.Button("Delete selected document",variant="stop")
                docs_count = gr.Markdown("")

            with gr.Column(visible=False, elem_id="chat-area") as history_area:
                gr.Markdown("## Chat History\nPersistent conversations saved in SQLite.")
                history_search = gr.Textbox(label="Search conversations")
                history_table = gr.Dataframe(headers=["Title","Last updated","Messages","Conversation ID"],interactive=False)
                history_choice = gr.Dropdown(label="Select conversation",choices=[])
                with gr.Row():
                    history_open_btn=gr.Button("Open conversation",variant="primary")
                    history_new_btn=gr.Button("New conversation")
                    history_delete_btn=gr.Button("Delete selected",variant="stop")
                with gr.Row():
                    history_title=gr.Textbox(label="New title")
                    history_rename_btn=gr.Button("Rename")
                    history_clear_btn=gr.Button("Clear all history",variant="stop")
                history_status=gr.Markdown("")

            with gr.Column(visible=False, elem_id="chat-area") as mcq_area:
                gr.Markdown("## MCQ Generator\nCreate practice quizzes using Gemini.")
                with gr.Row():
                    mcq_subject=gr.Dropdown(MCQ_SUBJECTS,value="Python",label="Subject")
                    mcq_difficulty=gr.Dropdown(["Easy","Medium","Hard"],value="Medium",label="Difficulty")
                with gr.Row():
                    mcq_count=gr.Radio([5,10,15,20],value=5,label="Number of questions")
                    mcq_source=gr.Radio(["General knowledge","Uploaded PDF documents","Specific topic entered by the user"],value="General knowledge",label="Question source")
                mcq_topic=gr.Textbox(label="Specific topic",placeholder="Enter topic if using topic source")
                mcq_generate_btn=gr.Button("Generate MCQ Quiz",variant="primary")
                mcq_status=gr.Markdown("")
                mcq_question=gr.Markdown("Generate a quiz to begin.")
                mcq_answer=gr.Radio([],label="Choose your answer")
                with gr.Row():
                    mcq_submit_btn=gr.Button("Submit Answer",variant="primary",interactive=False)
                    mcq_previous_btn=gr.Button("Previous")
                    mcq_next_btn=gr.Button("Next")
                    mcq_finish_btn=gr.Button("Finish Quiz",variant="stop")
                mcq_feedback=gr.Markdown("")
                mcq_result=gr.Markdown("")

            with gr.Column(visible=False, elem_id="chat-area") as analytics_area:
                gr.Markdown("## Analytics\nMetrics below are calculated from saved activity.")
                analytics_refresh_btn=gr.Button("Refresh analytics",variant="primary")
                analytics_cards=gr.Markdown("")
                analytics_kb=gr.Markdown("")
                gr.Markdown("### MCQ performance")
                analytics_quizzes=gr.Dataframe(headers=["Date","Score (%)","Subject"],interactive=False)
                gr.Markdown("### Subject-wise performance")
                analytics_subject_data=gr.Dataframe(headers=["Subject","Average (%)","Attempts"],interactive=False)
                gr.Markdown("### Interview performance")
                analytics_interview_data=gr.Dataframe(headers=["Date","Score","Interview type"],interactive=False)
                gr.Markdown("### Learning activity")
                analytics_activity_data=gr.Dataframe(headers=["Date","Activities"],interactive=False)
                gr.Markdown("### Insights")
                analytics_insights=gr.Markdown("No activity yet.")

            # Interview preparation workspace
            with gr.Column(visible=False, elem_id="interview-panel") as interview_workspace:
                with gr.Row():
                    hr_option = gr.Button("HR Interview\n\nhr questions", elem_classes=["interview-option", "interview-hr"])
                    technical_option = gr.Button("Technical Interview\n\ncoding & concepts", elem_classes=["interview-option", "interview-technical"])
                with gr.Row():
                    intro_option = gr.Button("Self Introduction\n\nintroduce yourself", elem_classes=["interview-option", "interview-intro"])
                    mock_option = gr.Button("Mock Interview\n\nfull practice", elem_classes=["interview-option", "interview-mock"])

                gr.Markdown("---")
                interview_title = gr.Markdown("### Select an interview option")

                # Groups are layout wrappers only. Gradio 6.x callback outputs must
                # target individual components, not gr.Group containers.
                with gr.Group():
                    interview_setup_heading = gr.Markdown("### Interview Setup", visible=False)
                    with gr.Row():
                        interview_subject = gr.Dropdown(choices=TECHNICAL_SUBJECTS, value="Python", label="Technical subject", visible=False)
                        interview_difficulty = gr.Dropdown(choices=DIFFICULTIES, value="Beginner", label="Difficulty", visible=False)
                        interview_count = gr.Slider(1, 20, value=5, step=1, label="Number of questions", visible=False)
                    start_interview_btn = gr.Button("Start Interview", variant="primary", visible=False)

                with gr.Group():
                    interview_status = gr.Markdown("Your interview has not started.", visible=False)
                    question_display = gr.Markdown("### Your question will appear here.", visible=False)
                    answer_input = gr.Textbox(label="Your Answer", placeholder="Type your answer here...", lines=5, visible=False)
                    with gr.Row():
                        submit_answer_btn = gr.Button("Submit Answer", variant="primary", interactive=False, visible=False)
                        hint_btn = gr.Button("Get Hint", interactive=False, visible=False)
                        pause_btn = gr.Button("Pause", interactive=False, visible=False)
                        resume_btn = gr.Button("Resume", interactive=False, visible=False)
                        end_interview_btn = gr.Button("End Interview", variant="stop", interactive=False, visible=False)
                    hint_output = gr.Markdown("", visible=False)
                    evaluation_output = gr.Markdown("", visible=False)
                    final_report_output = gr.Markdown("", visible=False)

                with gr.Group():
                    introduction_divider = gr.Markdown("---", visible=False)
                    introduction_heading = gr.Markdown("### Self Introduction Analyzer", visible=False)
                    introduction_input = gr.Textbox(label="Your Introduction", placeholder="Write or paste your self-introduction here...", lines=6, visible=False)
                    analyse_intro_btn = gr.Button("Analyse My Introduction", variant="primary", visible=False)
                    introduction_result = gr.Markdown("", visible=False)

            with gr.Column(visible=False) as settings_area:
                gr.HTML("""
                <div class="page-head"><div class="eyebrow">WORKSPACE PREFERENCES</div>
                <h1>Settings</h1><p>Personalise your PlacementAI experience and review application configuration.</p></div>
                """)
                with gr.Row():
                    with gr.Column(elem_id="settings-card"):
                        gr.Markdown("### ◐ Appearance")
                        gr.Markdown('<div class="settings-caption">Choose a global theme and accent colour. These settings apply across sections.</div>')
                        settings_theme = gr.Radio(["Light", "Dark"], value="Light", label="Theme")
                        settings_accent = gr.Dropdown(list(ACCENTS.keys()), value="Mocha", label="Accent colour")
                    with gr.Column(elem_id="settings-card"):
                        gr.Markdown("### AI Configuration")
                        gr.Markdown('<div class="settings-caption">Your existing Gemini and RAG configuration is loaded from the backend.</div>')
                        gr.Textbox(value="Google Gemini (configured in backend)", label="AI provider", interactive=False)
                        gr.Textbox(value="ChromaDB + Gemini Embeddings", label="Knowledge retrieval", interactive=False)
                        settings_response = gr.Radio(["Concise", "Detailed"], value="Concise", label="Default response style")
                with gr.Row():
                    with gr.Column(elem_id="settings-card"):
                        gr.Markdown("### Chat Preferences")
                        gr.Markdown('<div class="settings-caption">Clear the current session conversation. This does not delete your PDF files or vector database.</div>')
                        settings_clear = gr.Button("Clear current chat", variant="stop")
                        settings_clear_status = gr.Markdown("")
                    with gr.Column(elem_id="settings-card"):
                        gr.Markdown("### Document Management")
                        gr.Markdown('<div class="settings-caption">Your existing PDF processing and ChromaDB collection are preserved. Document upload management is not connected in this frontend yet.</div>')
                        gr.Textbox(value="Existing ChromaDB collection: placement_documents", label="Knowledge base", interactive=False)
                with gr.Column(elem_id="settings-card"):
                    gr.Markdown("### ◈ Application")
                    gr.Markdown("**PlacementAI**  \nVersion: 1.0.0  \nAI career preparation workspace. Built with Gradio, Gemini, LangChain and ChromaDB.")

    # Navigation event wiring
    nav_outputs = [
        page_content, chat_area, dashboard_cards, settings_area,
        interview_workspace, documents_area, history_area, mcq_area,
        analytics_area, current_page
    ] + list(nav_buttons.values())

    welcome_get_started.click(lambda: gr.update(visible=False), outputs=welcome_screen)

    for name, button in nav_buttons.items():
        button.click(fn=lambda selected=name: navigate(selected), outputs=nav_outputs)

    for button, destination in [
        (dash_chat, "AI Chat Assistant"),
        (dash_docs, "PDF Document Library"),
        (dash_interview, "Interview Preparation"),
        (dash_mcq, "MCQ Generator"),
    ]:
        button.click(fn=lambda selected=destination: navigate(selected), outputs=nav_outputs)

    # Theme and accent synchronisation
    def update_theme(theme, accent):
        return f"<style>{make_css(theme, accent)}</style>"

    theme_choice.change(update_theme, [theme_choice, accent_choice], style_output)
    accent_choice.change(update_theme, [theme_choice, accent_choice], style_output)
    settings_theme.change(update_theme, [settings_theme, settings_accent], style_output)
    settings_accent.change(update_theme, [settings_theme, settings_accent], style_output)
    theme_choice.change(lambda x: x, theme_choice, settings_theme)
    settings_theme.change(lambda x: x, settings_theme, theme_choice)
    accent_choice.change(lambda x: x, accent_choice, settings_accent)
    settings_accent.change(lambda x: x, settings_accent, accent_choice)
    settings_response.change(lambda x: x, settings_response, response_style)
    response_style.change(lambda x: x, response_style, settings_response)

    # RAG chat
    ask_button.click(chat_response, [question_box, chatbot, response_style, conversation_id_state], [chatbot, question_box, conversation_id_state])
    question_box.submit(chat_response, [question_box, chatbot, response_style, conversation_id_state], [chatbot, question_box, conversation_id_state])
    clear_chat_btn.click(lambda: ([], None, "Current chat view cleared; saved conversations remain."), outputs=[chatbot, conversation_id_state, chat_status], js="() => confirm('Clear current chat view? Saved history remains available.')")
    settings_clear.click(lambda: ([], None, "Current chat view cleared; saved conversations remain."), outputs=[chatbot, conversation_id_state, settings_clear_status], js="() => confirm('Clear current chat view? Saved history remains available.')")

    upload_docs_btn.click(upload_documents,[pdf_files],[docs_status,docs_table,docs_delete_choice,docs_count])
    docs_search.change(lambda s: _document_rows(s),[docs_search],[docs_table,docs_delete_choice,docs_count])
    docs_delete_btn.click(delete_document_callback,[docs_delete_choice],[docs_status,docs_table,docs_delete_choice,docs_count],
                         js="() => confirm('Delete this document and its ChromaDB vectors?')")

    history_search.change(_history_rows,[history_search],[history_table,history_choice])
    history_open_btn.click(open_saved_chat,[history_choice],[chatbot,conversation_id_state,history_status])
    history_new_btn.click(create_saved_chat,outputs=[chatbot,conversation_id_state,history_status]).then(
        _history_rows,[history_search],[history_table,history_choice])
    history_rename_btn.click(rename_saved_chat,[history_choice,history_title],[history_status,history_table,history_choice])
    history_delete_btn.click(delete_saved_chat,[history_choice],[history_status,history_table,history_choice],
                             js="() => confirm('Delete selected conversation?')")
    history_clear_btn.click(clear_saved_chats,outputs=[history_status,history_table,history_choice],
                            js="() => confirm('Delete all saved conversations?')")

    mcq_generate_btn.click(create_mcq,[mcq_subject,mcq_difficulty,mcq_count,mcq_source,mcq_topic],
        [mcq_questions_state,mcq_index_state,mcq_selections_state,mcq_started_state,mcq_status,
         mcq_question,mcq_answer,mcq_submit_btn,mcq_feedback])
    mcq_submit_btn.click(submit_mcq,[mcq_questions_state,mcq_index_state,mcq_answer,mcq_selections_state],
                         [mcq_selections_state,mcq_feedback,mcq_submit_btn])
    mcq_previous_btn.click(lambda q,i,s:change_mcq(q,i,s,-1),
        [mcq_questions_state,mcq_index_state,mcq_selections_state],
        [mcq_index_state,mcq_question,mcq_answer,mcq_submit_btn,mcq_feedback])
    mcq_next_btn.click(lambda q,i,s:change_mcq(q,i,s,1),
        [mcq_questions_state,mcq_index_state,mcq_selections_state],
        [mcq_index_state,mcq_question,mcq_answer,mcq_submit_btn,mcq_feedback])
    mcq_finish_btn.click(complete_mcq,[mcq_subject,mcq_topic,mcq_difficulty,mcq_questions_state,mcq_selections_state,mcq_started_state],[mcq_result])

    analytics_refresh_btn.click(refresh_analytics,outputs=[
        analytics_cards,analytics_kb,analytics_quizzes,analytics_subject_data,
        analytics_interview_data,analytics_activity_data,analytics_insights])

    # Interview option selection
    option_outputs = [
        interview_option_state, interview_title, interview_subject,
        interview_setup_heading, interview_difficulty, interview_count,
        start_interview_btn, interview_status, question_display, answer_input,
        submit_answer_btn, hint_btn, pause_btn, resume_btn, end_interview_btn,
        hint_output, evaluation_output, final_report_output,
        introduction_divider, introduction_heading, introduction_input,
        analyse_intro_btn, introduction_result, interview_session_state
    ]
    for button, option in [
        (hr_option, "HR Interview"),
        (technical_option, "Technical Interview"),
        (intro_option, "Self Introduction"),
        (mock_option, "Mock Interview"),
    ]:
        button.click(lambda selected=option: select_interview(selected), outputs=option_outputs)

    start_interview_btn.click(
        start_interview_callback,
        [interview_option_state, interview_subject, interview_difficulty, interview_count],
        [
            interview_session_state, interview_status, question_display,
            evaluation_output, final_report_output, submit_answer_btn,
            hint_btn, pause_btn, end_interview_btn
        ],
    )

    submit_answer_btn.click(
        submit_interview_callback,
        [interview_session_state, answer_input],
        [
            interview_session_state, interview_status, question_display,
            evaluation_output, final_report_output, submit_answer_btn,
            hint_btn, pause_btn, end_interview_btn
        ],
    ).then(lambda: "", outputs=answer_input)

    hint_btn.click(hint_interview_callback, interview_session_state, hint_output)

    pause_btn.click(
        pause_interview_callback,
        [interview_session_state],
        [interview_session_state, interview_status, submit_answer_btn, resume_btn],
    )
    resume_btn.click(
        resume_interview_callback,
        [interview_session_state],
        [interview_session_state, interview_status, submit_answer_btn, resume_btn],
    )
    end_interview_btn.click(
        end_interview_callback,
        [interview_session_state],
        [
            interview_session_state, interview_status, final_report_output,
            submit_answer_btn, hint_btn, pause_btn, end_interview_btn
        ],
    )

    analyse_intro_btn.click(
        analyse_introduction_callback,
        [introduction_input],
        [introduction_result],
    )

    # Sidebar collapse / expand
    def collapse_sidebar():
        return True, gr.update(visible=False), gr.update(visible=True), "⇥  Expand navigation"

    def expand_sidebar():
        return False, gr.update(visible=True), gr.update(visible=False), "⇤  Collapse sidebar"

    collapse_btn.click(collapse_sidebar, outputs=[sidebar_collapsed, sidebar_column, expand_btn, collapse_btn])
    expand_btn.click(expand_sidebar, outputs=[sidebar_collapsed, sidebar_column, expand_btn, collapse_btn])


if __name__ == "__main__":
    demo.launch(
        share=True,
        theme=gr.themes.Base(primary_hue="amber", neutral_hue="stone"),
        css=make_css("Light", "Mocha"),
    )
