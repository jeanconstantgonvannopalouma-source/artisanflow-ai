import os
import json

# 1. Vérifier ce que retourne documents.py / ceo_agent.py
doc_path = os.path.join("app", "routers", "documents.py")
ceo_path = os.path.join("app", "agents", "ceo_agent.py")

print("--- Inspect documents.py ---")
if os.path.exists(doc_path):
    with open(doc_path, "r", encoding="utf-8") as f:
        print(f.read()[:1000])

print("--- Inspect ceo_agent.py ---")
if os.path.exists(ceo_path):
    with open(ceo_path, "r", encoding="utf-8") as f:
        print(f.read()[:1500])
