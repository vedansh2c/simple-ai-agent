# Simple ReAct AI Agent with Web Search & Calculator

This is a clean, local AI agent implementation using Streamlit and Ollama. It follows the **ReAct (Reasoning and Acting)** framework, which allows an LLM to solve complex queries by executing tools sequentially, observing the outputs, and refining its thoughts until a final answer is determined.

## Features

- **ReAct Loop**: Supports a dynamic execution flow with the structure: `Thought -> Action -> Observation -> Thought -> Final Answer`.
- **Tools**:
  - 🔍 **Web Search**: Automatically retrieves summaries of top results using DuckDuckGo search.
  - 🧮 **Calculator**: Safely parses and evaluates mathematical formulas (disallowing unsafe expressions).
- **Streamlit Dashboard**: A modern, interactive UI that streams the agent's thoughts and visualizes tool executions in real-time.
- **Local & Private**: Powered completely by local Ollama models (e.g. `gemma2:9b`).

## Prerequisites

1. Install and run [Ollama](https://ollama.com/).
2. Pull the model you want to use (e.g., `gemma2` or `gemma2:9b`):
   ```bash
   ollama pull gemma2:9b
   ```

## Setup & Running

1. **Clone the Repository**:
   ```bash
   git clone <your-repo-url>
   cd simple-ai-agent
   ```

2. **Set up a Virtual Environment** (Optional but recommended):
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. **Install Requirements**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Start the Application**:
   ```bash
   streamlit run app.py
   ```

5. **Open the Dashboard**:
   The dashboard will automatically open in your browser (usually at `http://localhost:8501`).

## Example Queries

Try giving the agent queries that require combining search and calculation:
- *"What is 10 percent of the Indian population?"*
- *"What is 15% of the population of Tokyo?"*
- *"Find the distance between New York and London, then calculate how long it takes to travel that distance at 500 mph."*
