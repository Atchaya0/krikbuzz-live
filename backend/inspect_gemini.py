"""List Gemini's generateContent models; never print credentials or raw error bodies."""
import argparse
import asyncio
import os
from pathlib import Path
import httpx
from dotenv import load_dotenv


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--generate", action="store_true", help="Use one request from your confirmed free-tier quota to check structured generation")
    args = parser.parse_args()
    load_dotenv(Path(__file__).resolve().parents[1]/".env")
    key=os.getenv("AI_API_KEY")
    if not key:
        raise SystemExit("AI_API_KEY is required in ignored .env")
    async with httpx.AsyncClient(timeout=10) as client:
        response=await client.get("https://generativelanguage.googleapis.com/v1beta/models",
                                  headers={"x-goog-api-key":key},params={"pageSize":100})
        print("Model list HTTP status:",response.status_code)
        if response.status_code != 200:
            return 1
        while True:
            result = response.json()
            for model in result.get("models", []):
                if "generateContent" in model.get("supportedGenerationMethods", []):
                    print(model.get("name", "").removeprefix("models/"))
            token = result.get("nextPageToken")
            if not token:
                break
            response = await client.get("https://generativelanguage.googleapis.com/v1beta/models",
                headers={"x-goog-api-key": key}, params={"pageSize": 100, "pageToken": token})
            if response.status_code != 200:
                print("Next model page HTTP status:", response.status_code)
                return 1
        print("Confirm free-tier availability and RPM/RPD in AI Studio; model listing alone does not prove eligibility.")
    if args.generate:
        from app.ai import QuestionTool, structured
        try:
            result = await structured("Select only the supplied read-only cricket statistics tool.", {"question": "What is the current run rate?"}, QuestionTool)
            if result.tool != "run rate":
                print("Structured generation returned an unexpected tool selection.")
                return 1
            print("Gemini structured generation passed.")
        except httpx.HTTPStatusError as exc:
            print("Generation HTTP status:", exc.response.status_code)
            return 1
        except (RuntimeError, ValueError, httpx.HTTPError, KeyError, IndexError, TypeError) as exc:
            print("Generation failed:", type(exc).__name__)
            return 1
    return 0


if __name__=="__main__":
    raise SystemExit(asyncio.run(main()))
