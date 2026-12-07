# Contributing to Discord Music RPC

Thank you for your interest in contributing! Every contribution — bug reports, feature ideas, docs improvements, and pull requests — is welcome.

## Local Development Setup

1. Fork this repository and clone your fork:
   ```bash
   git clone https://github.com/<your-username>/discord-music-rpc.git
   cd discord-music-rpc
   ```
2. Create a virtual environment and install dependencies:
   ```bat
   python -m venv .venv
   .venv\Scripts\pip.exe install -r requirements.txt
   ```
3. Run the test suite:
   ```bat
   .venv\Scripts\python.exe test_app.py
   ```
4. Run the app in CLI mode for easy debugging:
   ```bat
   .venv\Scripts\python.exe main.py --no-tray --open
   ```

## Guidelines

- Keep `config.json` and `artwork_cache.json` untracked (already listed in `.gitignore`).
- Never hardcode personal Discord Client IDs, tokens, or local file paths.
- Keep commits focused and descriptive.
- Make sure `python test_app.py` passes before opening a Pull Request.
