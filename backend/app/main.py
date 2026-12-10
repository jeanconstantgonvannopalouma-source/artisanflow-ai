# backend/app/main.py (extrait CORS)
from fastapi.middleware.cors import CORSMiddleware
from app.routers import payments 

origins = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "https://*.artisanflow.fr",
    "https://artisanflow.fr",
]

app.include_router(payments.router)
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(emails.router)

app.include_router(reminders.router)
