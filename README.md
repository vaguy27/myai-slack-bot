# MyAI Slack Bot 🤖

A powerful, feature-rich Slack bot that brings AI capabilities directly to your workspace. This bot integrates with Ollama for advanced language model interactions and ComfyUI for AI-powered image generation.

## ✨ Features

### 💬 AI-Powered Chat
- **Smart Q&A**: Ask questions and get intelligent responses using state-of-the-art language models
- **Context-aware conversations**: The bot understands and responds appropriately to your queries
- **Multiple model support**: Switch between different AI models on the fly

### 🎨 Image Generation
- **Text-to-Image**: Generate stunning images from text descriptions using ComfyUI
- **High-quality output**: Leverages Stable Diffusion models for professional-grade image creation
- **Customizable workflows**: Built-in ComfyUI workflow optimization for best results

### 🖼️ Image Analysis
- **Vision capabilities**: Upload images and get detailed AI-powered analysis
- **Smart descriptions**: Comprehensive image understanding and description
- **Interactive analysis**: Ask specific questions about uploaded images

### 🔧 Model Management
- **Dynamic model switching**: Change AI models without restarting the bot
- **Model discovery**: View all available Ollama models with size information
- **Performance optimization**: Easy model selection for different use cases

## 🚀 Commands

| Command | Description | Example |
|---------|-------------|---------|
| `/ask <question>` | Ask the AI a question | `/ask What is machine learning?` |
| `/create <description>` | Generate an image | `/create a sunset over mountains` |
| `/models` | List available AI models | `/models` |
| `/llm <model_name>` | Switch AI model | `/llm llama3:8b` |
| `/help` | Show all commands | `/help` |
| `@bot <question> + image` | Analyze uploaded images | Upload image + mention bot |

## 🛠️ Setup

### Prerequisites
- Python 3.8+
- [Ollama](https://ollama.ai/) installed and running
- [ComfyUI](https://github.com/comfyanonymous/ComfyUI) installed and running (optional, for image generation)
- Slack App with Socket Mode enabled

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/vaguy27/myai-slack-bot.git
   cd myai-slack-bot
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

4. **Configure your environment**
   - `SLACK_BOT_TOKEN`: Your Slack Bot User OAuth Token
   - `SLACK_APP_TOKEN`: Your Slack App-Level Token (for Socket Mode)
   - `OLLAMA_API_URL`: Ollama API endpoint (default: http://localhost:11434)
   - `COMFYUI_API_URL`: ComfyUI API endpoint (default: http://localhost:8188)

### Slack App Configuration

1. **Create a Slack App** at [api.slack.com](https://api.slack.com/apps)

2. **Enable Socket Mode**
   - Go to Socket Mode in your app settings
   - Enable Socket Mode and generate an App-Level Token

3. **Set up Bot Permissions**
   Add these OAuth scopes under "OAuth & Permissions":
   - `app_mentions:read`
   - `chat:write`
   - `commands`
   - `files:read`

4. **Create Slash Commands**
   Under "Slash Commands", create:
   - `/ask` - Ask the AI a question
   - `/create` - Generate an image
   - `/models` - List available models
   - `/llm` - Switch AI model
   - `/help` - Show help
   - `/image` - Image analysis help

5. **Enable Events**
   Subscribe to `app_mention` events under "Event Subscriptions"

6. **Install the App** to your workspace

### Running the Bot

```bash
python bot.py
```

The bot will start and connect to your Slack workspace via Socket Mode.

## 🔧 Configuration

### Ollama Setup
1. Install Ollama from [ollama.ai](https://ollama.ai/)
2. Pull your desired models:
   ```bash
   ollama pull llama3:8b
   ollama pull gemma3:12b
   ollama pull llava:latest  # For image analysis
   ```

### ComfyUI Setup (Optional)
1. Install ComfyUI following their [installation guide](https://github.com/comfyanonymous/ComfyUI)
2. Download Stable Diffusion models (e.g., `v1-5-pruned-emaonly-fp16.safetensors`)
3. Start ComfyUI API server:
   ```bash
   python main.py --listen --port 8188
   ```

## 📋 Requirements

- **slack-bolt**: Slack SDK for Python
- **aiohttp**: Async HTTP client for API calls
- **python-dotenv**: Environment variable management

## 🏗️ Architecture

- **Async Design**: Built with async/await for high performance
- **Modular Structure**: Clean separation of concerns with dedicated classes
- **Error Handling**: Comprehensive error handling with user-friendly messages
- **Logging**: Detailed logging for monitoring and debugging
- **Resource Management**: Proper session management for HTTP connections

## 🔍 Advanced Features

### Image Generation Workflow
The bot uses a optimized ComfyUI workflow that includes:
- CLIP text encoding for prompt understanding
- KSampler with Euler sampling method
- VAE decoding for high-quality output
- Configurable parameters (steps, CFG, resolution)

### Model Flexibility
- Support for any Ollama-compatible model
- Dynamic model switching without restart
- Model size and information display
- Performance-optimized default settings

### Security Features
- Token-based authentication
- Secure file handling
- Error sanitization
- Request timeout protection

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🆘 Support

If you encounter any issues or have questions:
1. Check the [Issues](https://github.com/vaguy27/myai-slack-bot/issues) page
2. Create a new issue with detailed information
3. Join our community discussions

## 🙏 Acknowledgments

- [Ollama](https://ollama.ai/) for providing excellent local AI model serving
- [ComfyUI](https://github.com/comfyanonymous/ComfyUI) for powerful image generation capabilities
- [Slack Bolt](https://slack.dev/bolt-python/) for the robust Slack integration framework

---

**Ready to supercharge your Slack workspace with AI? Get started now!** 🚀