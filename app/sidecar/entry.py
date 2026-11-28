# PyInstaller needs a script to start from; the CLI itself lives in src/sample_shepherd.
from sample_shepherd.cli import main

raise SystemExit(main())
