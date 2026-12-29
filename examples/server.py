"""Local server for a synthetic demo. Set VIDEOFAQ_DEMO_TOKEN and ingest demo.db first."""

import os
from pathlib import Path

from videofaq.service import create_app

app = create_app(
    {os.environ["VIDEOFAQ_DEMO_TOKEN"]: (Path("demo.db"), ["launch", "training"])}
)
