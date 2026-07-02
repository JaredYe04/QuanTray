"""Run the QuanTray API server via ``python -m quantray``."""

from __future__ import annotations

import uvicorn

from quantray.config import get_settings


def main() -> None:
    settings = get_settings()
    uvicorn.run(
        "quantray.api.server:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=False,
    )


if __name__ == "__main__":
    main()
