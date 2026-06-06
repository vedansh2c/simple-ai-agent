import json
import re
import requests
from tools import TOOLS

SYSTEM_PROMPT = """You are an AI assistant that can use tools to answer questions.
You have access to the following tools:

1. web_search: Searches the web for information. Input must be a query string.
   Usage:
   Action: web_search
   Action Input: search query

2. calculator: Evaluates mathematical expressions. Input must be a mathematical expression using numbers, parenthesis, and standard operators (+, -, *, /, **).
   Usage:
   Action: calculator
   Action Input: mathematical expression

To answer the user's question, you must follow this cycle:
1. Thought: Reason about what to do next.
2. Action: Choose one of the tools from [web_search, calculator].
3. Action Input: The input for the tool.

After the tool runs, you will receive:
Observation: The result of running the tool.

Repeat the cycle until you have enough information, then output:
Thought: I have the final answer.
Final Answer: The final answer to the user's question.

CRITICAL RULES:
- You must output "Thought:" before writing any thoughts.
- You must output "Action:" and "Action Input:" on separate lines to use a tool.
- You must NOT make up or write the "Observation:" yourself. Stop generating once you output the "Action Input:". The system will run the tool and provide the Observation.
- Be concise and focused. Do not repeat actions.
"""

def parse_llm_response(text: str):
    """
    Parses the model output to find actions or final answers.
    """
    # Regex to find Action and Action Input
    action_match = re.search(r"Action:\s*(\w+)", text)
    action_input_match = re.search(r"Action Input:\s*(.+)", text)
    
    if action_match and action_input_match:
        return {
            "type": "action",
            "tool": action_match.group(1).strip(),
            "input": action_input_match.group(1).strip()
        }
        
    # Search for Final Answer
    final_answer_match = re.search(r"Final Answer:\s*(.+)", text, re.DOTALL | re.IGNORECASE)
    if final_answer_match:
        return {
            "type": "final_answer",
            "content": final_answer_match.group(1).strip()
        }
        
    return {
        "type": "none",
        "content": text
    }

def run_agent_loop(prompt: str, model: str, ollama_url: str, temperature: float = 0.1, max_iterations: int = 5, chat_history: list = None):
    """
    Executes the ReAct loop, yielding step-by-step updates for the Streamlit UI.
    """
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT}
    ]
    if chat_history:
        messages.extend(chat_history)
    messages.append({"role": "user", "content": prompt})
    
    for iteration in range(max_iterations):
        yield {"type": "iteration_start", "index": iteration + 1}
        
        # Call Ollama with streaming
        try:
            payload = {
                "model": model,
                "messages": messages,
                "stream": True,
                "options": {
                    "temperature": temperature,
                    # We specify stop tokens to halt generation immediately when the tool's output is expected
                    "stop": ["Observation:", "\nObservation:", "Observation: ", "\nObservation: "]
                }
            }
            
            response = requests.post(
                f"{ollama_url.rstrip('/')}/api/chat",
                json=payload,
                stream=True,
                timeout=300
            )
            
            if response.status_code != 200:
                yield {"type": "error", "content": f"Ollama returned status code {response.status_code}: {response.text}"}
                return
                
            accumulated_text = ""
            for line in response.iter_lines():
                if line:
                    chunk = json.loads(line.decode('utf-8'))
                    content = chunk.get("message", {}).get("content", "")
                    accumulated_text += content
                    yield {"type": "stream_chunk", "content": content}
                    
        except requests.exceptions.ConnectionError:
            yield {"type": "error", "content": f"Failed to connect to Ollama. Is it running at {ollama_url}?"}
            return
        except Exception as e:
            yield {"type": "error", "content": f"An error occurred while calling Ollama: {str(e)}"}
            return
            
        # Parse the completed step
        parsed = parse_llm_response(accumulated_text)
        
        # Append the assistant's turn to messages
        messages.append({"role": "assistant", "content": accumulated_text})
        
        if parsed["type"] == "action":
            tool_name = parsed["tool"]
            tool_input = parsed["input"]
            
            yield {"type": "tool_start", "tool": tool_name, "input": tool_input}
            
            # Execute tool
            if tool_name in TOOLS:
                tool_output = TOOLS[tool_name](tool_input)
            else:
                tool_output = f"Error: Tool '{tool_name}' is not available. Please choose from: {list(TOOLS.keys())}"
                
            yield {"type": "tool_end", "tool": tool_name, "output": tool_output}
            
            # Append Observation to messages so the LLM gets the output in the next turn
            observation_message = f"Observation: {tool_output}"
            messages.append({"role": "user", "content": observation_message})
            
        elif parsed["type"] == "final_answer":
            yield {"type": "final_answer", "content": parsed["content"]}
            return
        else:
            # Fallback: if we can't parse perfectly, look for "final answer" case-insensitively
            if "final answer" in accumulated_text.lower():
                matches = re.split(r"final answer:?", accumulated_text, flags=re.IGNORECASE)
                final_text = matches[-1].strip()
                yield {"type": "final_answer", "content": final_text}
                return
            else:
                # If no action and no final answer, treat entire generation as the final answer
                yield {"type": "final_answer", "content": accumulated_text}
                return
                
    yield {"type": "error", "content": "Reached maximum iterations without obtaining a final answer."}
