"""List Gemini's generateContent models; never print credentials or raw error bodies."""
import asyncio
import os
from pathlib import Path
import httpx
from dotenv import load_dotenv


async def main():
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
        models=response.json().get("models",[])
        for model in models:
            if "generateContent" in model.get("supportedGenerationMethods",[]):
                print(model.get("name","").removeprefix("models/"))
        print("Confirm free-tier availability and RPM/RPD in AI Studio; model listing alone does not prove eligibility.")
    return 0


if __name__=="__main__":
    raise SystemExit(asyncio.run(main()))
