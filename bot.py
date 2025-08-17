import os
import json
import asyncio
import logging
import uuid
import io
import base64
import aiohttp
from slack_bolt.app.async_app import AsyncApp
from slack_bolt.adapter.socket_mode.async_handler import AsyncSocketModeHandler
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configuration
SLACK_BOT_TOKEN = os.getenv('SLACK_BOT_TOKEN')
SLACK_APP_TOKEN = os.getenv('SLACK_APP_TOKEN')
OLLAMA_API_URL = os.getenv('OLLAMA_API_URL', 'http://localhost:11434')
COMFYUI_API_URL = os.getenv('COMFYUI_API_URL', 'http://localhost:8188')

# Global variable for model name (can be changed with /llm command)
current_model = 'gemma3:12b'

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Slack app
app = AsyncApp(token=SLACK_BOT_TOKEN)

class MyAIBot:
    def __init__(self):
        self.session = None

    async def create_session(self):
        """Create aiohttp session for API calls"""
        if not self.session:
            timeout = aiohttp.ClientTimeout(total=30)
            self.session = aiohttp.ClientSession(timeout=timeout)

    async def close_session(self):
        """Close aiohttp session"""
        if self.session:
            await self.session.close()
            self.session = None

    async def call_ollama(self, prompt):
        """Call Ollama API with the given prompt"""
        await self.create_session()
        
        payload = {
            "model": current_model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.2,
                "num_predict": 500
            }
        }

        try:
            async with self.session.post(f"{OLLAMA_API_URL}/api/generate", 
                                       json=payload,
                                       headers={'Content-Type': 'application/json'}) as response:
                
                if response.status == 200:
                    data = await response.json()
                    return data.get('response', 'No response received')
                else:
                    error_text = await response.text()
                    logger.error(f"Ollama API error {response.status}: {error_text}")
                    raise Exception(f"API returned status {response.status}")
                    
        except asyncio.TimeoutError:
            logger.error("Timeout calling Ollama API")
            raise Exception("Request timed out")
        except Exception as e:
            logger.error(f"Error calling Ollama API: {str(e)}")
            raise Exception(f"Failed to get response from Ollama API: {str(e)}")

    async def get_available_models(self):
        """Get list of available Ollama models"""
        await self.create_session()
        
        try:
            async with self.session.get(f"{OLLAMA_API_URL}/api/tags", 
                                      headers={'Content-Type': 'application/json'}) as response:
                
                if response.status == 200:
                    data = await response.json()
                    return data.get('models', [])
                else:
                    error_text = await response.text()
                    logger.error(f"Ollama models API error {response.status}: {error_text}")
                    raise Exception(f"API returned status {response.status}")
                    
        except asyncio.TimeoutError:
            logger.error("Timeout calling Ollama models API")
            raise Exception("Request timed out")
        except Exception as e:
            logger.error(f"Error calling Ollama models API: {str(e)}")
            raise Exception(f"Failed to get models from Ollama API: {str(e)}")

    async def create_image_with_comfyui(self, prompt):
        """Generate image using ComfyUI with CLIP Text Encode"""
        await self.create_session()
        
        # ComfyUI workflow for text-to-image generation from ComfyUIwf.json
        workflow = {
            "3": {
                "inputs": {
                    "seed": 629982222946916,
                    "steps": 20,
                    "cfg": 8,
                    "sampler_name": "euler",
                    "scheduler": "normal",
                    "denoise": 1,
                    "model": ["4", 0],
                    "positive": ["6", 0],
                    "negative": ["7", 0],
                    "latent_image": ["5", 0]
                },
                "class_type": "KSampler",
                "_meta": {
                    "title": "KSampler"
                }
            },
            "4": {
                "inputs": {
                    "ckpt_name": "v1-5-pruned-emaonly-fp16.safetensors"
                },
                "class_type": "CheckpointLoaderSimple",
                "_meta": {
                    "title": "CheckpointLoaderSimple"
                }
            },
            "5": {
                "inputs": {
                    "width": 512,
                    "height": 512,
                    "batch_size": 1
                },
                "class_type": "EmptyLatentImage",
                "_meta": {
                    "title": "EmptyLatentImage"
                }
            },
            "6": {
                "inputs": {
                    "text": prompt,
                    "clip": ["4", 1]
                },
                "class_type": "CLIPTextEncode",
                "_meta": {
                    "title": "CLIPTextEncode"
                }
            },
            "7": {
                "inputs": {
                    "text": "",
                    "clip": ["4", 1]
                },
                "class_type": "CLIPTextEncode",
                "_meta": {
                    "title": "CLIPTextEncode"
                }
            },
            "8": {
                "inputs": {
                    "samples": ["3", 0],
                    "vae": ["4", 2]
                },
                "class_type": "VAEDecode",
                "_meta": {
                    "title": "VAEDecode"
                }
            },
            "9": {
                "inputs": {
                    "filename_prefix": "ComfyUI",
                    "images": ["8", 0]
                },
                "class_type": "SaveImage",
                "_meta": {
                    "title": "SaveImage"
                }
            }
        }
        
        try:
            # Generate a unique prompt ID
            prompt_id = str(uuid.uuid4())
            
            # Queue the prompt
            queue_payload = {
                "prompt": workflow,
                "client_id": prompt_id
            }
            
            async with self.session.post(f"{COMFYUI_API_URL}/prompt", 
                                       json=queue_payload) as response:
                if response.status != 200:
                    error_text = await response.text()
                    logger.error(f"ComfyUI queue error {response.status}: {error_text}")
                    raise Exception(f"Failed to queue prompt: {response.status}")
                
                queue_result = await response.json()
                prompt_id = queue_result.get("prompt_id")
                
            if not prompt_id:
                raise Exception("No prompt_id returned from ComfyUI")
            
            # Poll for completion
            max_attempts = 60  # 5 minutes max wait
            for attempt in range(max_attempts):
                await asyncio.sleep(5)  # Wait 5 seconds between checks
                
                async with self.session.get(f"{COMFYUI_API_URL}/history/{prompt_id}") as response:
                    if response.status == 200:
                        history = await response.json()
                        if prompt_id in history:
                            # Get the output images
                            outputs = history[prompt_id].get("outputs", {})
                            if "9" in outputs and "images" in outputs["9"]:
                                image_info = outputs["9"]["images"][0]
                                filename = image_info["filename"]
                                subfolder = image_info.get("subfolder", "")
                                
                                # Download the image
                                view_url = f"{COMFYUI_API_URL}/view"
                                params = {"filename": filename}
                                if subfolder:
                                    params["subfolder"] = subfolder
                                    
                                async with self.session.get(view_url, params=params) as img_response:
                                    if img_response.status == 200:
                                        image_data = await img_response.read()
                                        return image_data
                                    else:
                                        raise Exception(f"Failed to download image: {img_response.status}")
                            break
                    
            raise Exception("Image generation timed out")
                    
        except asyncio.TimeoutError:
            logger.error("Timeout calling ComfyUI API")
            raise Exception("Request timed out")
        except Exception as e:
            logger.error(f"Error calling ComfyUI API: {str(e)}")
            raise Exception(f"Failed to generate image: {str(e)}")

    async def analyze_image_with_ollama(self, prompt, image_data):
        """Analyze image using Ollama with vision model"""
        await self.create_session()
        
        # Convert image data to base64
        image_base64 = base64.b64encode(image_data).decode('utf-8')
        
        payload = {
            "model": current_model,
            "prompt": prompt,
            "images": [image_base64],
            "stream": False,
            "options": {
                "temperature": 0.2,
                "num_predict": 500
            }
        }

        try:
            async with self.session.post(f"{OLLAMA_API_URL}/api/generate", 
                                       json=payload,
                                       headers={'Content-Type': 'application/json'}) as response:
                
                if response.status == 200:
                    data = await response.json()
                    return data.get('response', 'No response received')
                else:
                    error_text = await response.text()
                    logger.error(f"Ollama vision API error {response.status}: {error_text}")
                    raise Exception(f"API returned status {response.status}")
                    
        except asyncio.TimeoutError:
            logger.error("Timeout calling Ollama vision API")
            raise Exception("Request timed out")
        except Exception as e:
            logger.error(f"Error calling Ollama vision API: {str(e)}")
            raise Exception(f"Failed to get response from Ollama vision API: {str(e)}")

    async def download_slack_file(self, file_url, token):
        """Download file from Slack"""
        await self.create_session()
        
        try:
            headers = {'Authorization': f'Bearer {token}'}
            async with self.session.get(file_url, headers=headers) as response:
                if response.status == 200:
                    return await response.read()
                else:
                    raise Exception(f"Failed to download file: {response.status}")
        except Exception as e:
            logger.error(f"Error downloading file: {str(e)}")
            raise Exception(f"Failed to download file: {str(e)}")

# Create bot instance
myai = MyAIBot()

# Slack command handlers
@app.command("/ask")
async def handle_ask_command(ack, respond, command, client):
    """Handle /ask slash command"""
    await ack()
    
    query = command.get('text', '').strip()
    if not query:
        await respond({
            "text": "❌ Please provide a question. Example: `/ask What is the weather like?`",
            "response_type": "ephemeral"
        })
        return

    try:
        logger.info(f'📝 Processing query from {command["user_name"]}: "{query}"')
        
        # Send initial response
        await respond({
            "text": "🤔 Thinking...",
            "response_type": "in_channel"
        })
        
        response = await myai.call_ollama(query)
        
        # Create formatted response
        blocks = [
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"🤖 *MyAI.Bot Response*\n{response}"
                }
            },
            {
                "type": "context",
                "elements": [
                    {
                        "type": "mrkdwn",
                        "text": f"Asked by <@{command['user_id']}> | Model: {current_model}"
                    }
                ]
            }
        ]
        
        # Update the response
        await client.chat_postMessage(
            channel=command['channel_id'],
            blocks=blocks
        )

    except Exception as e:
        logger.error(f'Error processing ask command: {str(e)}')
        await respond({
            "text": f"❌ Sorry, I encountered an error: {str(e)}",
            "response_type": "ephemeral"
        })

@app.command("/create")
async def handle_create_command(ack, respond, command, client):
    """Handle /create slash command for image generation"""
    await ack()
    
    prompt = command.get('text', '').strip()
    if not prompt:
        await respond({
            "text": "❌ Please provide a description for the image. Example: `/create a beautiful sunset over mountains`",
            "response_type": "ephemeral"
        })
        return

    try:
        logger.info(f'🎨 Processing image generation from {command["user_name"]}: "{prompt}"')
        
        # Send initial response
        await respond({
            "text": "🎨 Generating image...",
            "response_type": "in_channel"
        })
        
        # Generate image with ComfyUI
        image_data = await myai.create_image_with_comfyui(prompt)
        
        # Upload image to Slack
        upload_response = await client.files_upload_v2(
            channel=command['channel_id'],
            file=io.BytesIO(image_data),
            filename="generated_image.png",
            title="Generated Image",
            initial_comment=f"🎨 *Generated Image*\n**Prompt:** {prompt}\n**Created by:** <@{command['user_id']}>"
        )

    except Exception as e:
        logger.error(f'Error generating image: {str(e)}')
        await respond({
            "text": f"❌ Image generation failed: {str(e)}",
            "response_type": "ephemeral"
        })

@app.command("/image")
async def handle_image_command(ack, respond, command):
    """Handle /image slash command for image analysis"""
    await ack()
    
    await respond({
        "text": "📷 To analyze an image, please upload a file and mention me with your question in the message.",
        "response_type": "ephemeral"
    })

@app.command("/models")
async def handle_models_command(ack, respond, command):
    """Handle /models slash command"""
    await ack()
    
    try:
        logger.info(f'📋 Fetching available models for {command["user_name"]}')
        
        models = await myai.get_available_models()
        
        if not models:
            await respond({
                "text": "❌ No Ollama models are currently available.",
                "response_type": "ephemeral"
            })
            return
        
        # Format models list
        model_list = []
        for model in models:
            name = model.get('name', 'Unknown')
            size = model.get('size', 0)
            
            # Format size in a readable way
            if size > 0:
                if size >= 1024**3:  # GB
                    size_str = f"{size / (1024**3):.1f}GB"
                elif size >= 1024**2:  # MB
                    size_str = f"{size / (1024**2):.1f}MB"
                else:
                    size_str = f"{size}B"
            else:
                size_str = "Unknown size"
            
            # Mark current model
            current_marker = " *(current)*" if name == current_model else ""
            model_list.append(f"• `{name}`{current_marker} - {size_str}")
        
        models_text = "\n".join(model_list)
        
        blocks = [
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"🤖 *Available Ollama Models* ({len(models)} found)\n\n{models_text}"
                }
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"🔧 *Usage:* Use `/llm <model_name>` to switch models\n*Current:* `{current_model}`"
                }
            }
        ]
        
        await respond({
            "blocks": blocks,
            "response_type": "ephemeral"
        })
        
    except Exception as e:
        logger.error(f'Error fetching models: {str(e)}')
        await respond({
            "text": f"❌ Error fetching models: {str(e)}",
            "response_type": "ephemeral"
        })

@app.command("/llm")
async def handle_llm_command(ack, respond, command):
    """Handle /llm slash command for changing models"""
    await ack()
    
    global current_model
    
    new_model = command.get('text', '').strip()
    if not new_model:
        await respond({
            "text": f"❌ Please specify a model name. Example: `/llm gemma3:12b`\n**Current model:** `{current_model}`",
            "response_type": "ephemeral"
        })
        return
    
    # Update global model variable
    old_model = current_model
    current_model = new_model
    
    await respond({
        "text": f"🔄 Model changed from `{old_model}` to `{new_model}`",
        "response_type": "in_channel"
    })
    
    logger.info(f'🔄 Model changed from {old_model} to {new_model} by {command["user_name"]}')

@app.command("/help")
async def handle_help_command(ack, respond, command):
    """Handle /help slash command"""
    await ack()
    
    blocks = [
        {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": "🤖 *MyAI.Bot Commands*\n\nHere are the available commands:"
            }
        },
        {
            "type": "section",
            "fields": [
                {
                    "type": "mrkdwn",
                    "text": "*💬 Ask Questions*\n`/ask <your question>`\nAsk me anything!"
                },
                {
                    "type": "mrkdwn",
                    "text": "*🎨 Generate Images*\n`/create <description>`\nGenerate images using ComfyUI"
                }
            ]
        },
        {
            "type": "section",
            "fields": [
                {
                    "type": "mrkdwn",
                    "text": "*📋 List Models*\n`/models`\nShow all available Ollama models"
                },
                {
                    "type": "mrkdwn",
                    "text": "*🤖 Change Model*\n`/llm <model_name>`\nChange the AI model"
                }
            ]
        },
        {
            "type": "section",
            "fields": [
                {
                    "type": "mrkdwn",
                    "text": "*🖼️ Analyze Images*\nUpload image + mention bot\nAnalyze uploaded images"
                },
                {
                    "type": "mrkdwn",
                    "text": "*❓ Help*\n`/help`\nShows this help message"
                }
            ]
        },
        {
            "type": "context",
            "elements": [
                {
                    "type": "mrkdwn",
                    "text": f"Powered by Ollama & {current_model}"
                }
            ]
        }
    ]
    
    await respond({
        "blocks": blocks,
        "response_type": "ephemeral"
    })

# Handle mentions for image analysis
@app.event("app_mention")
async def handle_app_mention(event, say, client):
    """Handle app mentions for image analysis"""
    try:
        # Check if message has files
        if 'files' in event and event['files']:
            file_info = event['files'][0]
            
            # Check if it's an image
            if file_info.get('mimetype', '').startswith('image/'):
                # Get the prompt from the message text (remove the mention)
                text = event.get('text', '')
                # Remove bot mention from text
                import re
                prompt = re.sub(r'<@\w+>', '', text).strip()
                
                if not prompt:
                    prompt = "Describe this image in detail."
                
                logger.info(f'🖼️ Processing image analysis from {event["user"]}: "{prompt}"')
                
                try:
                    # Download the image
                    image_data = await myai.download_slack_file(file_info['url_private'], SLACK_BOT_TOKEN)
                    
                    # Analyze image with Ollama
                    response = await myai.analyze_image_with_ollama(prompt, image_data)
                    
                    # Create formatted response
                    blocks = [
                        {
                            "type": "section",
                            "text": {
                                "type": "mrkdwn",
                                "text": f"🖼️ *Image Analysis*\n{response}"
                            }
                        },
                        {
                            "type": "context",
                            "elements": [
                                {
                                    "type": "mrkdwn",
                                    "text": f"Query: {prompt} | Model: {current_model} | Analyzed by <@{event['user']}>"
                                }
                            ]
                        }
                    ]
                    
                    await say(blocks=blocks)
                
                except Exception as e:
                    logger.error(f'Error analyzing image: {str(e)}')
                    await say(f"❌ Image analysis failed: {str(e)}")
            else:
                await say("❌ Please attach a valid image file for analysis.")
        else:
            await say("👋 Hello! Use `/help` to see available commands or upload an image with your question for analysis.")
            
    except Exception as e:
        logger.error(f'Error handling app mention: {str(e)}')
        await say(f"❌ Error: {str(e)}")

async def main():
    """Main function to run the bot"""
    if not SLACK_BOT_TOKEN or not SLACK_APP_TOKEN:
        logger.error("SLACK_BOT_TOKEN and SLACK_APP_TOKEN must be set in environment variables")
        return
    
    try:
        handler = AsyncSocketModeHandler(app, SLACK_APP_TOKEN)
        logger.info("🚀 MyAI Slack Bot is starting...")
        await handler.start_async()
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.error(f"Error starting bot: {str(e)}")
    finally:
        await myai.close_session()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 MyAI Slack Bot shutting down...")
    except Exception as e:
        logger.error(f"Fatal error: {str(e)}")