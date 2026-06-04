import os
import logging
from dotenv import load_dotenv
from openai import OpenAI


load_dotenv()

logger = logging.getLogger('CompassClient')

def get_client():
    """
    Returns configured Compass client
    All agents call this to get the AI connection
    """
    client = OpenAI(
        api_key=os.getenv("OPENAI_API_KEY"),
        base_url=os.getenv("OPENAI_BASE_URL")
    )
    return client

def call_llm(messages: list, use_reasoning: bool = False, agent_name: str = "") -> str:
    """
    Main function all agents use to call Compass
    
    messages      — conversation to send to Compass
    use_reasoning — True = use gpt-5.1, False = use gpt-4.1
    agent_name    — which agent is calling, for logging
    """
    
    # Pick correct model
    if use_reasoning:
        model = os.getenv("REASONING_MODEL", "gpt-5.1")
    else:
        model = os.getenv("DEFAULT_MODEL", "gpt-4.1")
    
    logger.info(f"[{agent_name}] Calling {model} with {len(messages)} messages")
    
    # Call Compass
    try:
        client = get_client()
        response = client.chat.completions.create(
            model=model,
            messages=messages
        )
        result = response.choices[0].message.content
        logger.info(f"[{agent_name}] Response received successfully")
        return result
        
    except Exception as e:
        logger.error(f"[{agent_name}] Compass call failed: {e}")
        raise