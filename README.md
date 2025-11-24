🚀 Installation

# 1. Clone the repository (requires SSH key access)
git clone git@github.com:shles123/DRG.git
cd DRG

# 2. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 3. Install all required dependencies
pip install -r requirements.txt

🔐 Configuration

- Copy `.env.example` to `.env` (this file is gitignored) and fill in your secrets, **or** export the environment variables directly/through your secret manager:
  - `OPENAI_API_KEY`
  - `TAVILY_API_KEY`
  - `LANGSMITH_API_KEY` *(optional, used for LangSmith tracing)*
- Keys are now validated at startup; missing values will raise a descriptive error so misconfigurations are caught early.
- Never commit real credentials—`.env` is intentionally excluded from version control.
