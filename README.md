# Ollama Dialectic

Ollama Dialectic is a Python-based chatbot application that leverages [Ollama](https://ollama.com/) to create dynamic conversations between multiple AI personalities. It features a web interface for managing models and observing their interactions, as well as a CLI for quick testing.

## Features

- **Multi-Model Conversations**: Orchestrate conversations between 2 to 5 different AI models.
- **Arbiter Mode**: An optional "Arbiter" model can analyze the conversation, provide summaries, and judge the quality of the interaction.
- **Custom Model Creation**: Create new Ollama models with custom system prompts and parameters (temperature, context window, etc.) directly from the UI.
- **Real-time Streaming**: Watch the conversation unfold in real-time with streaming responses.
- **Web UI & CLI**: Use the user-friendly Web UI for full features or the CLI for quick model testing.

## Prerequisites

- **Python 3.12+**
- **[Ollama](https://ollama.com/)**: Must be installed and running (`ollama serve`).

## Installation

1.  **Clone the repository:**
    ```bash
    git clone <repository-url>
    cd ollamaDialectic
    ```

2.  **Create and activate a virtual environment:**
    ```bash
    python3 -m venv venv
    source venv/bin/activate  # On Windows: venv\Scripts\activate
    ```

3.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

## Usage

### Running the Web Interface

1.  Ensure Ollama is running:
    ```bash
    ollama serve
    ```

2.  Start the Flask application:
    ```bash
    python app.py
    ```

3.  Open your browser and navigate to `http://localhost:5001`.

### Using the CLI

To create or test models via the command line:

```bash
python demo-script.py
```

## Docker

You can also run the application using Docker:

```bash
docker build -t ollama-dialectic .
docker run -p 5001:5001 ollama-dialectic
```
*(Note: You may need to configure Docker to access the host's Ollama instance, e.g., using `--network host` on Linux or `host.docker.internal` on Mac/Windows).*

## License

[MIT License](LICENSE)
