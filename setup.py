import os
import subprocess
import sys
from pathlib import Path

def create_virtual_environment():
    print("Creating virtual environment..")
    subprocess.run([sys.executable, "-m", "venv", "resume_env"])

    if os.name == 'nt': # for windows
        activate_script = "resume_env\\Scripts\\activate"
    else: # for linux
        activate_script = "resume_env/bin/activate"

    print(f"Virtual environment is created. Activate it using")
    print(activate_script)

def install_requirements():
    print("Installing requirements..")
    subprocess.run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
    print("Requirements installed successfully!!")

def create_env_file():
    env_file = Path(".env")
    if not env_file.exists():
        print("Creating .env file..")
        env_content = """
API_KEY = your_api_key_here
MODEL_NAME = "qwen/qwen3.8-27b"
TEMPERATURE = 0.5
"""
        with open(env_file, 'w') as file:
            file.write(env_content)
        print(".env file was created successfully! Please update the API_KEY with your actual key.")
    else:
        print(".env file already exists.")

def main():
    print("Initiating project setup..")

    create_virtual_environment()

    install_requirements()

    create_env_file()

    print("\nSetup completed\nTo run the project:")
    print("1. Activate the virtual environment")
    print("2. Update the API key in .env file")
    print("3. In terminal run: streamlit run app.py")

if __name__ == "__main__":
    main()