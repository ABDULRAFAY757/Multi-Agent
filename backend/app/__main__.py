# import os

# import uvicorn


# def main():
#     """Run the FastAPI app via uvicorn."""
#     host = os.getenv("HOST", "0.0.0.0")
#     port = int(os.getenv("PORT", "8000"))
#     uvicorn.run("backend.app.main:app", host=host, port=port, reload=os.getenv("RELOAD", "0") == "1")


# if __name__ == "__main__":
#     main()

import os
import uvicorn


def main():
    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "8000"))
    reload = os.getenv("RELOAD", "0") == "1"
    
    # Use "app.main:app" for Docker (when running from /app directory)
    # The module path is relative to PYTHONPATH which is /app in Docker
    uvicorn.run("app.main:app", host=host, port=port, reload=reload)


if __name__ == "__main__":
    main()