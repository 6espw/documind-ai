import uvicorn

from app.main import create_app

if __name__ == "__main__":
    # Keep this on 127.0.0.1: the app has no login and is only for local use.
    uvicorn.run(create_app(), host="127.0.0.1", port=8000)
