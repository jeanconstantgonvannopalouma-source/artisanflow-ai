import os

interventions_page_path = os.path.join("..", "frontend", "src", "app", "interventions", "page.tsx")

with open(interventions_page_path, "r", encoding="utf-8") as f:
    content = f.read()

# Remplacer l'initialisation problematique
content = content.replace(
    'const [newDate, setNewDate] = useState(new Date().toISOString().split("T")[0]);',
    'const [newDate, setNewDate] = useState("");'
)

# Initialiser la date dans le useEffect
old_use_effect = """  useEffect(() => {
    fetchInterventions();
  }, []);"""

new_use_effect = """  useEffect(() => {
    setNewDate(new Date().toISOString().split("T")[0]);
    fetchInterventions();
  }, []);"""

content = content.replace(old_use_effect, new_use_effect)

with open(interventions_page_path, "w", encoding="utf-8") as f:
    f.write(content)

print("src/app/interventions/page.tsx corrige avec succes !")
