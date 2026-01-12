import os
import logging
import frontmatter
from pathlib import Path
from langfuse import Langfuse
from dotenv import load_dotenv
from utils.logger import LOG_FORMAT

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format=LOG_FORMAT,
    handlers=[logging.StreamHandler()]
)

logger = logging.getLogger("langfuse_sync")

langfuse = Langfuse(
    public_key=os.getenv("LANGFUSE_PUBLIC_KEY"),
    secret_key=os.getenv("LANGFUSE_SECRET_KEY"),
    host=os.getenv("LANGFUSE_BASE_URL")
)

BASE_DIR = Path(__file__).resolve().parent.parent / "src" / "prompts"

def push_prompts():
    """Recursively finds .md files and pushes them to Langfuse."""
    
    for file_path in BASE_DIR.rglob("*.md"):
        relative_path = file_path.relative_to(BASE_DIR)
        prompt_name = relative_path.with_suffix("")
        
        with open(file_path, 'r', encoding='utf-8') as f:
            post = frontmatter.load(f)
            
            content = post.content
            config = post.metadata
            
            try:
                langfuse.create_prompt(
                    name=prompt_name,
                    type="text",
                    prompt=content,
                    config=config,
                    labels=["production"]
                )
                logger.info(f"✅ Pushed: {prompt_name}")
            except Exception as e:
                logger.error(f"❌ Failed to push {prompt_name}: {e}")

if __name__ == "__main__":
    push_prompts()