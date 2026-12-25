import uvicorn

from .config import Settings
from .main import app

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=Settings().app_port, workers=1)
