import streamlit as st
import requests
from agent import run_agent_loop

# Page Configuration
st.set_page_config(
    page_title="Simple AI Agent Dashboard",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Premium Styling
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700&display=swap');

/* Apply modern font */
html, body, [class*="css"], .stMarkdown {
    font-family: 'Outfit', sans-serif !important;
}

/* Gradient Header */
.main-title {
    font-size: 3rem;
    font-weight: 700;
    background: linear-gradient(135deg, #6C5CE7, #FF7675);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin-bottom: 0.2rem;
    display: inline-block;
}

.sub-title {
    color: #636e72;
    font-size: 1.1rem;
    margin-bottom: 2rem;
}

/* Custom cards for metrics or status */
.metric-card {
    background: rgba(255, 255, 255, 0.8);
    backdrop-filter: blur(10px);
    border: 1px solid rgba(108, 92, 231, 0.15);
    padding: 1.5rem;
    border-radius: 12px;
    box-shadow: 0 8px 32px 0 rgba(31, 38, 135, 0.05);
    margin-bottom: 1rem;
}
</style>
""", unsafe_allow_html=True)

# Helper to fetch installed Ollama models
def fetch_ollama_models(url):
    try:
        response = requests.get(f"{url.rstrip('/')}/api/tags", timeout=2)
        if response.status_code == 200:
            models_data = response.json().get("models", [])
            return [m["name"] for m in models_data]
    except Exception:
        pass
    return []

# Sidebar Config
st.sidebar.markdown("## ⚙️ Configuration")

ollama_url = "http://localhost:11434"

# Fetch models dynamically
available_models = fetch_ollama_models(ollama_url)

if available_models:
    # Try to find a default option that matches gemma or gemma2
    default_idx = 0
    for idx, model in enumerate(available_models):
        if "gemma" in model.lower():
            default_idx = idx
            break
    model_name = st.sidebar.selectbox(
        "Select Ollama Model",
        options=available_models,
        index=default_idx,
        help="Select from models installed on your Ollama server."
    )
else:
    model_name = st.sidebar.text_input(
        "Ollama Model Name",
        value="gemma2:9b",
        help="Enter the model tag exactly as shown in 'ollama list' (e.g. gemma2:9b, llama3, etc.)."
    )
    st.sidebar.warning("Could not connect to Ollama to list models. Make sure it is running locally.")

st.sidebar.markdown("---")
st.sidebar.markdown("### Agent Parameters")
temperature = st.sidebar.slider("Temperature", min_value=0.0, max_value=1.0, value=0.1, step=0.05)
max_iterations = st.sidebar.slider("Max Tool Iterations", min_value=1, max_value=10, value=5)



# Main Layout
st.markdown('<div class="main-title">Simple AI Agent</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">A ReAct agent utilizing a Web Browser and Calculator powered by local Ollama models.</div>', unsafe_allow_html=True)

# Initialize Session State
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display Chat History
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# User Input
if user_query := st.chat_input("Ask the agent anything... (e.g., 'What is 10 percent of the Indian population?')"):
    # Display user message
    st.session_state.messages.append({"role": "user", "content": user_query})
    with st.chat_message("user"):
        st.markdown(user_query)
        
    # Generate assistant response
    with st.chat_message("assistant"):
        # Live status container to show thinking steps
        status_placeholder = st.status("Agent starting...", expanded=True)
        
        thought_text = ""
        thought_placeholder = None
        
        # Iterate over agent events
        for event in run_agent_loop(
            prompt=user_query,
            model=model_name,
            ollama_url=ollama_url,
            temperature=temperature,
            max_iterations=max_iterations,
            chat_history=st.session_state.messages[:-1]
        ):
            if event["type"] == "iteration_start":
                idx = event["index"]
                status_placeholder.update(label=f"Step {idx}: Thinking...", state="running")
                status_placeholder.markdown(f"#### 🧠 Thought Step {idx}")
                thought_text = ""
                thought_placeholder = status_placeholder.empty()
                
            elif event["type"] == "stream_chunk":
                thought_text += event["content"]
                thought_placeholder.markdown(thought_text)
                
            elif event["type"] == "tool_start":
                status_placeholder.update(label=f"Step {idx}: Running tool '{event['tool']}'...", state="running")
                status_placeholder.markdown(f"⚙️ **Invoking Tool:** `{event['tool']}`")
                status_placeholder.markdown(f"📥 **Input:** `{event['input']}`")
                
            elif event["type"] == "tool_end":
                status_placeholder.markdown("📤 **Output:**")
                status_placeholder.code(event["output"])
                status_placeholder.markdown("---")
                
            elif event["type"] == "final_answer":
                status_placeholder.update(label="Finished!", state="complete", expanded=False)
                # Show final answer clearly outside the expander
                st.markdown("### 🎯 Final Answer")
                st.markdown(event["content"])
                st.session_state.messages.append({"role": "assistant", "content": event["content"]})
                
            elif event["type"] == "error":
                status_placeholder.update(label="Error!", state="error")
                status_placeholder.error(event["content"])
                st.session_state.messages.append({"role": "assistant", "content": f"Error: {event['content']}"})
