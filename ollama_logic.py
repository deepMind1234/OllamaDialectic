import requests
import json
import subprocess

def get_ollama_models():
    """
    Fetches the list of available models from the Ollama API.
    Returns a list of model names or None on error.
    """
    try:
        response = requests.get("http://localhost:11434/api/tags")
        response.raise_for_status()
        models_data = response.json()
        return [model["name"] for model in models_data.get("models", [])]
    except requests.exceptions.RequestException:
        return None

def get_ollama_chat_response(messages, model_name):
    """
    Sends a list of messages to the Ollama API and returns the response.
    Returns (content, error_message).
    """
    url = "http://localhost:11434/api/chat"
    headers = {"Content-Type": "application/json"}
    payload = {
        "model": model_name,
        "messages": messages,
        "stream": False
    }
    try:
        response = requests.post(url, headers=headers, data=json.dumps(payload), timeout=120) # Increased timeout for slow models
        response.raise_for_status()
        return response.json()["message"]["content"], None
    except requests.exceptions.RequestException as e:
        return None, str(e)

def create_context_for_model(conversation_history, current_model, all_model_names):
    """
    Creates a conversation context for the current model.
    """
    return conversation_history

def generate_modelfile_content(base_model, system_prompt, temperature, mirostat, mirostat_tau, mirostat_eta, num_ctx, stop):
    """
    Generates the content for a Modelfile with extended parameters.
    """
    content = f"FROM {base_model}\n\n"
    
    def add_param(name, value):
        if value is not None and str(value).strip() != '':
            return f"PARAMETER {name} {value}\n"
        return ""

    content += add_param("temperature", temperature)
    content += add_param("mirostat", mirostat)
    content += add_param("mirostat_tau", mirostat_tau)
    content += add_param("mirostat_eta", mirostat_eta)
    content += add_param("num_ctx", num_ctx)

    if stop:
        stop_words = [word.strip() for word in stop.split(',')]
        for word in stop_words:
            if word:
                escaped_word = word.replace('"', '\"')
                content += f'PARAMETER stop "{escaped_word}"\n'

    if system_prompt:
        escaped_prompt = system_prompt.replace('"""', '\"""')
        content += f'\nSYSTEM """{escaped_prompt}"""\n'
        
    return content

def create_ollama_model(model_name, modelfile_path):
    """
    Creates a new Ollama model from a Modelfile.
    Returns (success, message).
    """
    try:
        result = subprocess.run(
            ["ollama", "create", model_name, "-f", modelfile_path],
            check=True, capture_output=True, text=True
        )
        return True, f"Model '{model_name}' created successfully."
    except subprocess.CalledProcessError as e:
        return False, f"Error creating model: {e.stderr or e.stdout}"
    except FileNotFoundError:
        return False, "Error: 'ollama' command not found. Is Ollama installed and in your PATH?"

def delete_ollama_model(model_name):
    """
    Deletes an Ollama model.
    Returns (success, message).
    """
    try:
        result = subprocess.run(
            ["ollama", "rm", model_name],
            check=True, capture_output=True, text=True
        )
        return True, f"Model '{model_name}' deleted successfully."
    except subprocess.CalledProcessError as e:
        return False, f"Error deleting model: {e.stderr or e.stdout}"
    except FileNotFoundError:
        return False, "Error: 'ollama' command not found. Is Ollama installed and in your PATH?"

def get_arbiter_response(conversation_history, arbiter_model_name):
    """
    Gets a summary and novel ideas from the arbiter model based on the conversation history.
    Returns (content, error).
    """
    arbiter_prompt = """
    You are an impartial arbiter. Below is a conversation between multiple AI models. 
    Your task is to provide a comprehensive analysis of the conversation.

    Please structure your response with the following sections:

    ### 1. Conversation Summary
    Summarize the key points and arguments made by each participating model. Highlight the progression of the discussion.

    ### 2. Quality Assessment
    Rank the models based on the quality of their contributions (e.g., coherence, insight, relevance).

    ### 3. Novel Ideas
    Identify any novel, particularly insightful ideas that emerged.

    Conversation History:
    """
    
    # Format history for the prompt
    for msg in conversation_history:
        content = msg.get('content', '')
        arbiter_prompt += f"- {content}\n"

    arbiter_messages = [
        {"role": "user", "content": arbiter_prompt}
    ]

    # Corrected logic: calling the synchronous chat function
    response, error = get_ollama_chat_response(arbiter_messages, arbiter_model_name)
    return response, error