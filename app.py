import streamlit as st
import json
import os
import smtplib
import feedparser
import re
from email.mime.text import MIMEText
from typing import TypedDict, List, Dict
from langchain_groq import ChatGroq
from langchain_core.output_parsers import JsonOutputParser
from langgraph.graph import StateGraph, END

# --- 1. STATE DEFINITION ---
class NewsState(TypedDict):
    headlines: List[str]
    classified_data: Dict[str, List[str]]
    summary: str
    mail_sent: bool
    logs: List[str]

# --- 2. THE ROBUST PARSING ENGINE ---
def robust_json_parser(raw_text: str, default_keys: List[str]):
    """
    Strips markdown and conversation, extracts JSON, 
    and ensures required keys exist.
    """
    try:
        # Step 1: Extract anything between the first { and last }
        match = re.search(r'\{.*\}', raw_text, re.DOTALL)
        if match:
            parsed = json.loads(match.group(0))
        else:
            # Step 2: Fallback to LangChain's Parser
            parser = JsonOutputParser()
            parsed = parser.parse(raw_text)
            
        # Step 3: Ensure all expected keys exist to prevent KeyError
        for key in default_keys:
            if key not in parsed:
                parsed[key] = "Not provided by agent" if key == "reason" else "DONE"
        return parsed
    except Exception:
        # Ultimate Fallback: Return a safe default object
        return {"next_action": "DONE", "reason": "System error during parsing, forcing termination.", "World": [], "Sports": [], "Business": [], "Sci/Tech": []}

# --- 3. AGENT NODES ---

def fetch_live_news_node(state: NewsState):
    """Fetcher: Scrapes live headlines."""
    feed = feedparser.parse("https://news.google.com/rss?hl=en-US&gl=US&ceid=US:en")
    headlines = [entry.title for entry in feed.entries[:8]]
    return {"headlines": headlines, "logs": state['logs'] + ["✅ Fetched live headlines."]}

def classifier_node(state: NewsState, llm: ChatGroq):
    """Classifier: Maps headlines to 0:World, 1:Sports, 2:Business, 3:Sci/Tech."""
    prompt = f"Categorize these into labels 0-3. Return ONLY JSON: {state['headlines']}"
    res = llm.invoke(prompt)
    data = robust_json_parser(res.content, ["World", "Sports", "Business", "Sci/Tech"])
    return {"classified_data": data, "logs": state['logs'] + ["✅ News categories assigned."]}

def summarizer_node(state: NewsState, llm: ChatGroq):
    """Summarizer: Creates a professional HTML newsletter."""
    prompt = f"Create a beautiful HTML email newsletter for these categories: {state['classified_data']}. Return HTML only."
    res = llm.invoke(prompt)
    return {"summary": res.content, "logs": state['logs'] + ["✅ Newsletter HTML generated."]}

def mail_node(state: NewsState, sender_email: str, app_pwd: str):
    """Broadcaster: Sends to emails in subscribers.txt."""
    if not os.path.exists("subscribers.txt"):
        return {"logs": state['logs'] + ["❌ subscribers.txt missing!"]}
    
    with open("subscribers.txt", "r") as f:
        subs = [line.strip() for line in f.readlines() if line.strip()]

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(sender_email, app_pwd)
            for recipient in subs:
                msg = MIMEText(state['summary'], 'html')
                msg['Subject'] = "🚀 Daily Agentic News Digest"
                msg['From'] = sender_email
                msg['To'] = recipient
                server.sendmail(sender_email, recipient, msg.as_string())
        return {"mail_sent": True, "logs": state['logs'] + [f"📧 Sent to {len(subs)} subscribers."]}
    except Exception as e:
        return {"mail_sent": False, "logs": state['logs'] + [f"❌ Mail failed: {e}"]}

# --- 4. THE REASONING ORCHESTRATOR ---
ORCHESTRATOR_PROMPT = """
Analyze the state and return JSON with keys "next_action" and "reason".
Agents: FETCH_AGENT, CLASSIFIER_AGENT, SUMMARIZER_AGENT, MAIL_AGENT, DONE.
STATE: {state_summary}
"""

def router(state, llm):
    state_sum = {
        "has_news": bool(state['headlines']),
        "has_labels": bool(state['classified_data']),
        "has_summary": bool(state['summary']),
        "is_sent": state['mail_sent']
    }
    res = llm.invoke(ORCHESTRATOR_PROMPT.format(state_summary=json.dumps(state_sum)))
    
    # Use the robust parser to prevent KeyError: 'reason'
    decision = robust_json_parser(res.content, ["next_action", "reason"])
    
    action = decision.get("next_action", "DONE")
    reason = decision.get("reason", "No reason provided.")
    
    st.write(f"🧠 **Orchestrator Thought:** {reason}")
    return action if action in ["FETCH_AGENT", "CLASSIFIER_AGENT", "SUMMARIZER_AGENT", "MAIL_AGENT"] else END

# --- 5. STREAMLIT UI ---
st.set_page_config(page_title="Agentic News Agency", page_icon="🗞️")
st.title("🗞️ Ultimate Agentic News Broadcaster")

with st.sidebar:
    st.header("🔑 Credentials")
    groq_api = st.text_input("Groq API Key", type="password")
    s_email = st.text_input("Gmail Address")
    s_pass = st.text_input("App Password", type="password")
    
    if st.checkbox("Manage Subscribers"):
        if not os.path.exists("subscribers.txt"):
             with open("subscribers.txt", "w") as f: f.write("your_email@domain.com")
        with open("subscribers.txt", "r") as f:
            content = st.text_area("Emails (one per line)", f.read())
        with open("subscribers.txt", "w") as f:
            f.write(content)

if st.button("🚀 Start News Pipeline"):
    if not (groq_api and s_email and s_pass):
        st.error("Please fill in all credentials.")
    else:
        llm = ChatGroq(model="llama-3.3-70b-versatile", groq_api_key=groq_api, temperature=0)
        
        # Build Workflow
        builder = StateGraph(NewsState)
        builder.add_node("FETCH_AGENT", fetch_live_news_node)
        builder.add_node("CLASSIFIER_AGENT", lambda x: classifier_node(x, llm))
        builder.add_node("SUMMARIZER_AGENT", lambda x: summarizer_node(x, llm))
        builder.add_node("MAIL_AGENT", lambda x: mail_node(x, s_email, s_pass))

        # Dynamic Routing Logic
        builder.set_conditional_entry_point(lambda x: router(x, llm), {
            "FETCH_AGENT": "FETCH_AGENT", "CLASSIFIER_AGENT": "CLASSIFIER_AGENT",
            "SUMMARIZER_AGENT": "SUMMARIZER_AGENT", "MAIL_AGENT": "MAIL_AGENT", END: END
        })

        for node in ["FETCH_AGENT", "CLASSIFIER_AGENT", "SUMMARIZER_AGENT", "MAIL_AGENT"]:
            builder.add_conditional_edges(node, lambda x: router(x, llm))

        graph = builder.compile()
        
        with st.status("Agent System Active...", expanded=True):
            final_state = graph.invoke({"headlines":[], "classified_data":{}, "summary":"", "mail_sent":False, "logs":[]})
        
        st.success("Newsletter Broadcast Complete!")
        with st.expander("Audit Logs"):
            for log in final_state['logs']: st.write(log)
        st.markdown(final_state['summary'], unsafe_allow_html=True)