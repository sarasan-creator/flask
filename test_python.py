print("Python is working!")
print("Testing import modules...")

try:
    import flask
    print("Flask is installed")
except ImportError:
    print("Flask is not installed")

try:
    from dotenv import load_dotenv
    print("python-dotenv is installed")
except ImportError:
    print("python-dotenv is not installed")

print("Script completed!")
