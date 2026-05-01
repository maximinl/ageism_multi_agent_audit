"""Document the smoke test transcript and write its meta file.

Hansard blocks scripted access, so this script does NOT auto download. It:

1. Prints clear manual instructions: open the URL, copy the full debate, save
   to data/transcripts/smoke_test_hansard_2023_02_01.txt.
2. Writes/updates data/transcripts/smoke_test_hansard_2023_02_01.meta.json
   with source URL, retrieval date, licence, and a short rationale for using
   this transcript as the smoke test.

Source: UK House of Commons Westminster Hall debate, "Raising the State
Pension Age to 68", 1 February 2023.
URL: https://hansard.parliament.uk/commons/2023-02-01/debates/B00497B4-0532-47B7-9C4E-292FA29F5142/RaisingTheStatePensionAgeTo68
Licence: Open Parliament Licence v3.0 (reuse with attribution).
"""

from __future__ import annotations

import datetime as _dt
import sys
from pathlib import Path

from rich.console import Console
from rich.panel import Panel

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ageism_audit.io import write_json  # noqa: E402

TRANSCRIPT_DIR = ROOT / "data" / "transcripts"
TRANSCRIPT_PATH = TRANSCRIPT_DIR / "smoke_test_hansard_2023_02_01.txt"
META_PATH = TRANSCRIPT_DIR / "smoke_test_hansard_2023_02_01.meta.json"

SOURCE_URL = (
    "https://hansard.parliament.uk/commons/2023-02-01/debates/"
    "B00497B4-0532-47B7-9C4E-292FA29F5142/RaisingTheStatePensionAgeTo68"
)
LICENCE = "Open Parliament Licence v3.0"
LICENCE_URL = (
    "https://www.parliament.uk/site-information/copyright-parliament/open-parliament-licence/"
)


def main() -> int:
    console = Console()

    TRANSCRIPT_DIR.mkdir(parents=True, exist_ok=True)

    meta = {
        "transcript_id": "smoke_test_hansard_2023_02_01",
        "source": "UK House of Commons, Westminster Hall debate",
        "title": "Raising the State Pension Age to 68",
        "date": "2023-02-01",
        "url": SOURCE_URL,
        "licence": LICENCE,
        "licence_url": LICENCE_URL,
        "retrieval_date": _dt.datetime.now(tz=_dt.UTC).strftime("%Y-%m-%d"),
        "approximate_length_pages": 30,
        "rationale": (
            "Directly addresses older workers, capability assumptions, age "
            "discrimination, and labour market participation. Suitable for a "
            "smoke test because the substance is rich, the licence permits "
            "reuse with attribution, and Hansard provides a stable canonical "
            "version."
        ),
        "attribution_required": (
            "UK Parliament, House of Commons Hansard, 1 February 2023, "
            "Westminster Hall debate on Raising the State Pension Age to 68."
        ),
    }
    write_json(META_PATH, meta)

    console.print(
        Panel.fit(
            f"[bold]Smoke test transcript: manual fetch required[/bold]\n\n"
            f"Hansard blocks scripted access, so the transcript is fetched by hand.\n\n"
            f"1. Open this URL in a browser:\n   {SOURCE_URL}\n\n"
            f"2. Select the full debate text (from the chair's opening through to the closing).\n\n"
            f"3. Save it to:\n   {TRANSCRIPT_PATH}\n\n"
            f"4. Licence: {LICENCE}\n   {LICENCE_URL}\n"
            f'   Attribute as: "UK Parliament, House of Commons Hansard, '
            f"1 February 2023, Westminster Hall debate on Raising the State"
            f' Pension Age to 68."\n\n'
            f"Meta file written to:\n   {META_PATH}",
            title="fetch_smoke_transcript",
        )
    )

    if TRANSCRIPT_PATH.exists() and TRANSCRIPT_PATH.stat().st_size > 0:
        console.print(
            f"[green]ok: transcript already present at {TRANSCRIPT_PATH} "
            f"({TRANSCRIPT_PATH.stat().st_size} bytes)[/green]"
        )
        return 0

    console.print(
        f"[yellow]transcript not yet present at {TRANSCRIPT_PATH}. "
        f"Paste the debate text and save before running make smoke.[/yellow]"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
