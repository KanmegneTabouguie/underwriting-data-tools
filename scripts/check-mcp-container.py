"""Integration check for the hardened Compose profile. Run with the project Python."""

import asyncio
import subprocess
from pathlib import Path

from mcp import Client, StdioServerParameters

PROJECT = Path(__file__).resolve().parents[1]
RUN = ["compose", "--profile", "mcp", "run", "--rm", "--no-deps", "-T"]
CHECK_MOUNT = """
import errno, os, sqlite3
from pathlib import Path
path = Path('/app/var/gdelt.sqlite3')
assert os.geteuid() != 0
with sqlite3.connect(path.as_uri() + '?mode=ro', uri=True) as db:
    count, = db.execute('SELECT count(*) FROM slots').fetchone()
    assert count > 0, 'populate the GDELT index first'
assert os.statvfs(path).f_flag & os.ST_RDONLY
try:
    fd = os.open(path, os.O_WRONLY)  # No truncation or modification.
except OSError as exc:
    assert exc.errno in (errno.EROFS, errno.EACCES), exc
else:
    os.close(fd)
    raise RuntimeError('index opened for writing')
print(f'Read-only index: {count} completed slots')
"""


async def main() -> None:
    subprocess.run(["docker", *RUN, "mcp", "python", "-c", CHECK_MOUNT], cwd=PROJECT, check=True)
    params = StdioServerParameters(
        command="docker",
        cwd=str(PROJECT),
        args=[
            *RUN,
            "-e",
            "SCREENING_ENABLED=true",
            "mcp",
        ],
    )
    async with Client(params) as client:
        fx = await client.call_tool(
            "fx_convert", {"amount": 10, "from_ccy": "EUR", "to_ccy": "EUR"}
        )
        assert (
            not fx.is_error
            and fx.structured_content
            and fx.structured_content["amount_converted"] == 10
        ), fx.content
        print("FX identity conversion passed over stdio")
        screen = await client.call_tool(
            "screen_entity",
            {
                "name": "Vladimir Putin",
                "entity_type": "person",
                "birth_date": "1952-10-07",
            },
        )
        data = screen.structured_content
        assert not screen.is_error and data and data["decision"] == "review", screen.content
        assert any("putin" in hit["caption"].casefold() for hit in data["hits"])
        print("Local yente match passed for dataset", data["dataset_version"])


if __name__ == "__main__":
    asyncio.run(main())
