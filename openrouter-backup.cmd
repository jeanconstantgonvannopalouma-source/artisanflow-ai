@echo off
setlocal
set /p ANTHROPIC_AUTH_TOKEN=Cle OpenRouter : 
set ANTHROPIC_BASE_URL=https://openrouter.ai/api
set ANTHROPIC_API_KEY=
set ANTHROPIC_MODEL=openrouter/free
set ANTHROPIC_DEFAULT_OPUS_MODEL=openrouter/free
set ANTHROPIC_DEFAULT_SONNET_MODEL=openrouter/free
set ANTHROPIC_DEFAULT_HAIKU_MODEL=openrouter/free
set CLAUDE_CODE_SUBAGENT_MODEL=openrouter/free
claude --setting-sources project,local
