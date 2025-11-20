import subprocess
import json
from ollama_logic import get_ollama_models, get_ollama_chat_response

def generate_modelfile_content(base_model, system_prompt, temperature):
    """
    Generates the content for a Modelfile.
    """
    content = f"FROM {base_model}\n\n"
    if temperature is not None:
        content += f"PARAMETER temperature {temperature}\n\n"
    if system_prompt:
        content += f'SYSTEM """{system_prompt}"""\n'
    return content

def create_ollama_model(model_name, modelfile_path):
    """
    Creates a new Ollama model from a Modelfile.
    """
    try:
        print(f"Creating new model '{model_name}' from '{modelfile_path}'...")
        subprocess.run(["ollama", "create", model_name, "-f", modelfile_path], check=True)
        print(f"Model '{model_name}' created successfully.")
    except subprocess.CalledProcessError as e:
        print(f"Error creating model: {e}")
    except FileNotFoundError:
        print("Error: 'ollama' command not found. Is Ollama installed and in your PATH?")

def test_single_model():
    """
    Allows the user to chat with a single model to test its responses.
    """
    print("--- Test Single Model ---")
    available_models = get_ollama_models()
    if not available_models:
        print("No models available to test. Make sure Ollama is running and you have models installed.")
        return

    print("Available models:")
    for i, model in enumerate(available_models):
        print(f"  {i + 1}: {model}")

    while True:
        try:
            choice = int(input(f"Select the model to test (1-{len(available_models)}): ")) - 1
            if 0 <= choice < len(available_models):
                model_name = available_models[choice]
                break
            else:
                print("Invalid choice. Please try again.")
        except ValueError:
            print("Invalid input. Please enter a number.")

    print(f"\n--- Chatting with {model_name} ---")
    print("Type 'exit' or 'quit' to end the session.")
    messages = []

    while True:
        prompt = input("You: ")
        if prompt.lower() in ['exit', 'quit']:
            break

        messages.append({"role": "user", "content": prompt})
        response, error = get_ollama_chat_response(messages, model_name)

        if error:
            print(f"Error: {error}")
            messages.pop()  # Remove the failed prompt
        else:
            print(f"{model_name}: {response}")
            messages.append({"role": "assistant", "content": response})

if __name__ == "__main__":
    print("--- Ollama Dialectic CLI ---")
    print("This script can be used to create and test Ollama models.")
    print("To run the web interface for model-to-model chat, run: python app.py")
    
    while True:
        action = input("\nDo you want to (c)reate a new model or (t)est a model? (c/t/exit): ").lower()
        
        if action == 'c':
            while True:
                available_models_for_creation = get_ollama_models()
                if not available_models_for_creation:
                    print("No base models available to create from. Please pull a model first.")
                    break

                print("Available base models:")
                for i, model in enumerate(available_models_for_creation):
                    print(f"  {i + 1}: {model}")

                while True:
                    try:
                        choice = int(input(f"Select the base model (1-{len(available_models_for_creation)}): ")) - 1
                        if 0 <= choice < len(available_models_for_creation):
                            base_model = available_models_for_creation[choice]
                            break
                        else:
                            print("Invalid choice. Please try again.")
                    except ValueError:
                        print("Invalid input. Please enter a number.")
                
                system_prompt = input("Enter a system prompt (optional): ")
                while True:
                    try:
                        temperature_str = input("Enter a temperature value (optional, e.g., 0.7): ")
                        if not temperature_str:
                            temperature = None
                            break
                        temperature = float(temperature_str)
                        break
                    except ValueError:
                        print("Invalid input. Please enter a number.")

                modelfile_content = generate_modelfile_content(base_model, system_prompt, temperature)
                modelfile_path = "Modelfile"
                with open(modelfile_path, "w") as f:
                    f.write(modelfile_content)

                model_name = input("Enter a name for the new model: ")
                create_ollama_model(model_name, modelfile_path)

                another = input("Do you want to create another model? (y/n): ").lower()
                if another != 'y':
                    break
        
        elif action == 't':
            test_single_model()
        
        elif action == 'exit':
            break
        
        else:
            print("Invalid input. Please enter 'c', 't', or 'exit'.")
