import time
import json
import os
from flask import Flask, render_template, request, jsonify, Response, stream_with_context
from ollama_logic import (
    get_ollama_models, 
    get_ollama_chat_response,
    generate_modelfile_content,
    create_ollama_model,
    delete_ollama_model,
    get_arbiter_response
)

app = Flask(__name__)

@app.route('/')
def index():
    """Renders the main page."""
    return render_template('index.html')

@app.route('/api/models')
def api_get_models():
    """Returns a JSON list of available Ollama models."""
    models = get_ollama_models()
    if models is None:
        return jsonify({"error": "Could not connect to Ollama. Is it running?"}), 500
    return jsonify(models)

@app.route('/api/create_model', methods=['POST'])
def api_create_model():
    """Creates a new Ollama model with extended parameters."""
    data = request.json
    base_model = data.get('base_model')
    new_model_name = data.get('new_model_name')
    system_prompt = data.get('system_prompt')
    temperature = data.get('temperature')
    mirostat = data.get('mirostat')
    mirostat_tau = data.get('mirostat_tau')
    mirostat_eta = data.get('mirostat_eta')
    num_ctx = data.get('num_ctx')
    stop = data.get('stop')

    if not all([base_model, new_model_name]):
        return jsonify({"success": False, "message": "Base model and new model name are required."}), 400

    # Basic validation for numeric fields
    for field_name, field_value in [("temperature", temperature), ("mirostat_tau", mirostat_tau), ("mirostat_eta", mirostat_eta), ("num_ctx", num_ctx)]:
        if field_value:
            try:
                float(field_value)
            except (ValueError, TypeError):
                return jsonify({"success": False, "message": f"Invalid value for {field_name}."}), 400

    modelfile_content = generate_modelfile_content(
        base_model, system_prompt, temperature, 
        mirostat, mirostat_tau, mirostat_eta, num_ctx, stop
    )
    
    modelfile_path = f"Modelfile.tmp.{new_model_name}"
    with open(modelfile_path, "w") as f:
        f.write(modelfile_content)

    success, message = create_ollama_model(new_model_name, modelfile_path)
    
    os.remove(modelfile_path)

    return jsonify({"success": success, "message": message})

@app.route('/api/delete_model', methods=['POST'])
def api_delete_model():
    """Deletes an Ollama model."""
    data = request.json
    model_name = data.get('model_name')

    if not model_name:
        return jsonify({"success": False, "message": "Model name is required."}), 400

    success, message = delete_ollama_model(model_name)

    return jsonify({"success": success, "message": message})

@app.route('/api/chat', methods=['POST'])
def api_chat():
    """Handles simple single-turn chat logic."""
    data = request.json
    model_name = data.get('model_name')
    prompt = data.get('prompt')
    conversation_history = data.get('conversation_history', [])

    if not model_name or not prompt:
        return jsonify({"error": "Model name and prompt are required."}), 400

    conversation_history.append({"role": "user", "content": prompt})

    response, error = get_ollama_chat_response(conversation_history, model_name)

    if error:
        return jsonify({"error": f"Error from {model_name}: {error}"}), 500

    conversation_history.append({"role": "assistant", "content": response})

    return jsonify({"response": response, "conversation_history": conversation_history})

@app.route('/api/multi_chat', methods=['POST'])
def api_multi_chat():
    """
    Handles the loop functionality: Arbiter starts -> Models loop 5 turns -> Stream results.
    """
    data = request.json
    selected_models = data.get('models', [])
    arbiter_model = data.get('arbiter_model')
    topic = data.get('topic')

    if not selected_models or not topic or not arbiter_model:
        return jsonify({"error": "Models, Arbiter, and Topic are required."}), 400

    def generate_conversation():
        conversation_history = []
        
        # 1. Arbiter starts the conversation
        arbiter_prompt = f"You are the moderator. Start a conversation between {', '.join(selected_models)} about the following topic: '{topic}'. Keep the introduction concise."
        
        # Yield a status update
        yield json.dumps({"sender": "System", "content": "Arbiter is initializing the conversation...", "is_final": False}) + "\n"
        
        arbiter_response, error = get_ollama_chat_response([{"role": "user", "content": arbiter_prompt}], arbiter_model)
        
        if error:
            yield json.dumps({"error": str(error)}) + "\n"
            return

        conversation_history.append({"role": "assistant", "content": f"Arbiter: {arbiter_response}"})
        yield json.dumps({"sender": "Arbiter", "content": arbiter_response, "is_final": False}) + "\n"

        # 2. The Loop: 5 Turns per model
        turns_per_model = 5
        
        for turn in range(turns_per_model):
            for model in selected_models:
                # Yield status
                yield json.dumps({"sender": "System", "content": f"Turn {turn + 1}: Waiting for {model}...", "is_final": False}) + "\n"

                # Prepare context: The model sees the history of the chat so far
                # We need to format the history so the model understands it's continuing a thread
                current_messages = []
                
                # Add a system context/instruction
                current_messages.append({"role": "system", "content": f"You are {model}. You are participating in a panel discussion about '{topic}'. Respond to the previous comments."})
                
                # Add the visible history
                for msg in conversation_history:
                    # We map all previous history to 'user' role so the current model treats it as context to respond to
                    current_messages.append({"role": "user", "content": msg['content']})
                
                response, error = get_ollama_chat_response(current_messages, model)

                if error:
                    yield json.dumps({"error": f"Error from {model}: {error}"}) + "\n"
                    continue

                # Update global history
                conversation_history.append({"role": "assistant", "content": f"{model}: {response}"})
                
                # Stream result to client
                yield json.dumps({"sender": model, "content": response, "is_final": False}) + "\n"

        # 3. Arbiter Analysis (Optional Final Step)
        yield json.dumps({"sender": "System", "content": "Arbiter is generating final analysis...", "is_final": False}) + "\n"
        
        analysis_response, error = get_arbiter_response(conversation_history, arbiter_model)
        if not error:
             yield json.dumps({"sender": "Arbiter (Analysis)", "content": analysis_response, "is_final": True}) + "\n"
        else:
             yield json.dumps({"sender": "Arbiter", "content": "Could not generate analysis.", "is_final": True}) + "\n"

    return Response(stream_with_context(generate_conversation()), mimetype='application/json')

if __name__ == '__main__':
    app.run(debug=True, port=5001)