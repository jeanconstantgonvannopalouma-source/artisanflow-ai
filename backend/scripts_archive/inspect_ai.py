import os
import json

# 1. Inspecter la structure de retour dans app/routers/documents.py et app/agents/ceo_agent.py
doc_path = os.path.join("app", "routers", "documents.py")
ceo_path = os.path.join("app", "agents", "ceo_agent.py")

print("--- Inspect app/routers/documents.py ---")
if os.path.exists(doc_path):
    with open(doc_path, "r", encoding="utf-8") as f:
        print(f.read())

print("--- Inspect app/agents/ceo_agent.py ---")
if os.path.exists(ceo_path):
    with open(ceo_path, "r", encoding="utf-8") as f:
        print(f.read())
