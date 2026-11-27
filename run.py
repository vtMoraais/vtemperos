import os
from app import create_app

# Define o ambiente lendo do .env (padrão: development)
env_name = os.getenv("FLASK_ENV", "development")
app = create_app(env_name)

if __name__ == "__main__":
    # Roda o servidor local na porta 5000
    app.run(host="0.0.0.0", port=5000)