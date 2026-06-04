import ssl

# Patch SSLContext to handle TLS 1.3 limitations on macOS (underlying LibreSSL library version)
orig_prop = ssl.SSLContext.minimum_version
def safe_minimum_version_set(self, value):
    try:
        orig_prop.__set__(self, value)
    except ValueError as e:
        if '0x304' in str(e):
            try:
                orig_prop.__set__(self, ssl.TLSVersion.TLSv1_2)
            except Exception:
                pass
        else:
            raise
ssl.SSLContext.minimum_version = property(fget=orig_prop.fget, fset=safe_minimum_version_set, fdel=orig_prop.fdel)

from ddgs import DDGS
import math
import re

def web_search(query: str) -> str:
    """
    Searches the web using DuckDuckGo and returns a summary of the top results.
    """
    query = query.strip().strip('"').strip("'")
    try:
        with DDGS() as ddgs:
            results = ddgs.text(query, max_results=4)
            if not results:
                return f"No results found for query: '{query}'"
            
            output = []
            for idx, r in enumerate(results, start=1):
                title = r.get('title', 'No Title')
                body = r.get('body', 'No Description')
                href = r.get('href', 'No Link')
                output.append(f"Result {idx}:\nTitle: {title}\nSnippet: {body}\nLink: {href}")
            return "\n\n".join(output)
    except Exception as e:
        return f"Error executing web search: {str(e)}"

def calculate(expression: str) -> str:
    """
    Evaluates a mathematical expression safely.
    Supports basic arithmetic (+, -, *, /, ** for exponents, parentheses).
    """
    # Strip whitespace and quotes
    clean_expr = expression.strip().strip('"').strip("'")
    
    # Replace ^ with ** for Python exponentiation
    clean_expr = clean_expr.replace("^", "**")
    
    # Remove commas from numbers (e.g., 1,400,000 -> 1400000)
    clean_expr = clean_expr.replace(",", "")
    
    # Allowed characters: digits, basic operators, parenthesis, and dot
    allowed_chars = set("0123456789+-*/(). ")
    
    # Filter out invalid characters
    if not all(c in allowed_chars for c in clean_expr):
        invalid_chars = [c for c in clean_expr if c not in allowed_chars]
        return f"Error: Invalid characters in math expression: {set(invalid_chars)}. Only numbers and basic operators (+, -, *, /, parentheses) are allowed."
    
    try:
        # Safe dict with no builtins to prevent arbitrary code execution
        safe_dict = {
            "__builtins__": None,
        }
        result = eval(clean_expr, safe_dict, {})
        # If float, round to 4 decimal places if it's very long
        if isinstance(result, float):
            result = round(result, 4)
        return str(result)
    except Exception as e:
        return f"Error evaluating expression '{expression}': {str(e)}"

# Mapping of tool names to functions for easy execution
TOOLS = {
    "web_search": web_search,
    "calculator": calculate
}
