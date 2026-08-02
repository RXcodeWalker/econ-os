"""Legacy entrypoint — prefer: python -m app.eval.harness"""

import asyncio
from app.eval.harness import main

if __name__ == "__main__":
    asyncio.run(main())
