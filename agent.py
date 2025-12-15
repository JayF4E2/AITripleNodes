import os
import sys
import operator
from dotenv import load_dotenv

# Libs for logic & state management
from langchain_groq import ChatGroq
from langchain_tavily import TavilySearch
from langchain_community.tools import WikipediaQueryRun
from langchain_community.utilities import WikipediaAPIWrapper
from langchain_core.messages import HumanMessage
from langchain_core.prompts import ChatPromptTemplate
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

load_dotenv()

# Crash if key missing (easier debugging)
if not os.getenv("GROQ_API_KEY"):
    sys.exit("Error: GROQ_API_KEY missing.")

# --- Setup & Config ---

# Use 70b model for better reasoning cap
llm = ChatGroq(model="llama-3.3-70b-versatile", temperature=0)

# Limit results to 1 to save tokens/speed
tavily = TavilySearch(max_results=1)
wiki = WikipediaQueryRun(api_wrapper=WikipediaAPIWrapper(top_k_results=1, doc_content_chars_max=600))

# Prompt templates for each language
LANG_MAP = {
    "en": {
        "p_tmpl": "Context: {ctx}\nReq: {topic}\nList exactly 3 short search queries (one per line, no numbers).",
        "r_tmpl": "Query: {q}\nData:\n{data}\nAnswer fully based on data. Cite sources."
    },
    "id": {
        "p_tmpl": "Konteks: {ctx}\nReq: {topic}\nList 3 query pencarian pendek (satu per baris, tanpa nomor).",
        "r_tmpl": "Pertanyaan: {q}\nData:\n{data}\nJawab lengkap berdasarkan data. Pakai Bahasa Indonesia. Cantumkan sumber."
    },
    "ms": {
        "p_tmpl": "Konteks: {ctx}\nReq: {topic}\nSenaraikan 3 carian ringkas (satu setiap baris, tiada nombor).",
        "r_tmpl": "Soalan: {q}\nData:\n{data}\nJawab lengkap guna data ni. Guna Bahasa Melayu. Nyatakan sumber."
    }
}

# Simple keyword matcher to detect language
def get_lang(txt):
    txt = txt.lower()
    if any(w in txt for w in ["awak", "nak", "bila", "pasal"]): return "ms"
    if any(w in txt for w in ["kamu", "mau", "kapan", "bisa"]): return "id"
    if any(w in txt for w in ["apa", "siapa", "mengapa"]): return "id"
    return "en"

# --- Workflow Nodes ---

def plan_step(state):
    """Generates search plan based on user input."""
    msgs = state["messages"]
    topic = msgs[-1].content
    
    # Grab last 4 msgs for context
    ctx = ""
    if len(msgs) > 1:
        ctx = "\n".join([f"{m.type}: {m.content}" for m in msgs[-5:-1]])

    # Pick template & run LLM
    lang = get_lang(topic)
    tmpl = LANG_MAP.get(lang, LANG_MAP["en"])["p_tmpl"]
    
    chain = ChatPromptTemplate.from_template(tmpl) | llm
    res = chain.invoke({"topic": topic, "ctx": ctx})
    
    # Parse output to list
    queries = [x.strip() for x in res.content.split('\n') if x.strip()]
    print(f" > [Plan] {queries[:3]}")
    
    return {
        "plan": queries[:3],
        "idx": 0,
        "data": [],
        "lang": lang,
        "messages": state["messages"]  # keep messages in state
    }

def research_step(state):
    """Executes the specific search query."""
    i = state["idx"]
    q = state["plan"][i]
    
    print(f" > [Search] {q}...")
    
    try:
        # Route: Wiki for definitions, Tavily for general info
        keys = ["who", "define", "history", "biography", "siapa", "sejarah"]
        if any(k in q.lower() for k in keys):
            res = wiki.run(q)
            src = "Wiki"
        else:
            res = tavily.run(q)
            src = "Search"
        out = f"[{src}] {q}: {res}\n"
    except Exception as e:
        print(f"Err: {e}")
        out = f"Error: {e}"

    # Copy all state, update only what's needed
    new_state = state.copy()
    # Append new result to data list
    new_state["data"] = state.get("data", []) + [out]
    new_state["idx"] = i + 1
    # Ensure messages key is preserved
    if "messages" in state:
        new_state["messages"] = state["messages"]
    return new_state

def write_step(state):
    """Synthesizes final answer from collected data."""
    print(" > [Writer] Drafting response...")
    
    lang = state.get("lang", "en")
    tmpl = LANG_MAP.get(lang, LANG_MAP["en"])["r_tmpl"]
    
    context_data = "\n".join(state["data"])
    query = state["messages"][-1].content
    
    chain = ChatPromptTemplate.from_template(tmpl) | llm
    res = chain.invoke({"q": query, "data": context_data})
    
    return {"messages": [res]}

# --- Graph Logic ---

def router(state):
    """Decides loop: keep researching or write answer?"""
    if state["idx"] < len(state["plan"]):
        return "research"
    return "writer"

# Define graph nodes & edges
wf = StateGraph(dict) 
wf.add_node("planner", plan_step)
wf.add_node("research", research_step)
wf.add_node("writer", write_step)

wf.set_entry_point("planner")
wf.add_edge("planner", "research")
wf.add_conditional_edges("research", router, {"research": "research", "writer": "writer"})
wf.add_edge("writer", END)

app = wf.compile(checkpointer=MemorySaver())

# --- Main ---

if __name__ == "__main__":
    print("Agent Online. Ctrl+C to stop.")
    conf = {"configurable": {"thread_id": "cli_v1"}}
    
    while True:
        try:
            txt = input("\nUser: ").strip()
            if not txt: continue
            if txt.lower() in ["q", "exit"]: break
            
            # Execute graph
            out = app.invoke({"messages": [HumanMessage(content=txt)]}, config=conf)
            print(f"\nAI: {out['messages'][-1].content}\n")
            
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"Runtime Error: {e}")