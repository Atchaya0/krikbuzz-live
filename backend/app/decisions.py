"""Closed-set Gemini Decisions integration; no generated text is trusted."""
import json
from itertools import combinations
from typing import get_args

import httpx

from .ai import CommentaryBatch, HighlightSelection, Moderation, QuestionTool, provider_cooldown


def choice_answer(answer, choices):
    if answer.get("type") != "choice" or answer.get("choice") not in choices:
        raise ValueError("Invalid decision choice")
    confidence = probability(answer.get("confidence"))
    return answer["choice"], confidence


def probability(value):
    if type(value) not in (int, float) or not 0 <= value <= 1:
        raise ValueError("Invalid decision probability")
    return value


def choice(instructions, criteria):
    return {"type": "choice", "instructions": instructions, "criteria": criteria}


def build_decision_request(prompt, data, schema, model):
    candidates = {}
    if schema is Moderation:
        questions = {"safe": {"type": "noul", "instructions": prompt + " Answer yes only when the message is safe for a public sports chat and contains no threats, harassment, hate, abuse or explicit harm."}}
    elif schema is QuestionTool:
        candidates = {f"tool_{i}": tool for i, tool in enumerate(get_args(QuestionTool.model_fields['tool'].annotation))}
        questions = {"tool": choice(prompt + " Select the requested statistic, or unsupported if unrelated, unavailable or asking for secrets.", candidates)}
    elif schema is CommentaryBatch:
        candidates = {str(seq): {f"line_{i}": line for i, line in enumerate(lines)} for seq, lines in data["verified_lines"].items()}
        questions = {f"ball_{seq}": choice(f"For delivery {seq}, choose the clearest engaging factual commentary line. Only its supplied three options are valid.", lines) for seq, lines in candidates.items()}
    elif schema is HighlightSelection:
        facts = data["facts"]
        candidates = {f"pair_{a}_{b}": (a,b) for a,b in combinations(range(1,len(facts)),2)}
        questions = {"highlights": choice("Choose the two most informative, distinct cricket highlights to accompany the verified final score.",
            {label: f"{facts[a]} {facts[b]}" for label,(a,b) in candidates.items()})}
    else:
        raise ValueError("Unsupported decision schema")
    return {"model": model, "input": json.dumps(data, separators=(",", ":"), ensure_ascii=False), "questions": questions}, candidates


async def call_decisions(schema, key, prepared):
    request, candidates = prepared
    async with httpx.AsyncClient(timeout=8) as client:
        result = await client.post("https://generativelanguage.googleapis.com/v1beta/decisions", headers={"x-goog-api-key": key}, json=request)
        if result.status_code == 429:
            await provider_cooldown()
        result.raise_for_status()
        payload = result.json()
    answers = payload["answers"]
    if schema is Moderation:
        answer = answers["safe"]
        if answer.get("type") != "noul":
            raise ValueError("Invalid moderation decision")
        allowed = probability(answer.get("noul")) >= .8
        parsed = schema(allowed=allowed, reason="AI safety decision" if allowed else "AI safety decision rejected or uncertain")
    elif schema is QuestionTool:
        selected, confidence = choice_answer(answers["tool"], candidates)
        parsed = schema(tool=candidates[selected] if confidence >= .55 else "unsupported")
    elif schema is CommentaryBatch:
        lines = []
        for seq, options in candidates.items():
            selected, _ = choice_answer(answers[f"ball_{seq}"], options)
            lines.append({"seq": int(seq), "commentary": options[selected]})
        parsed = schema(lines=lines)
    else:
        selected, _ = choice_answer(answers["highlights"], candidates)
        parsed = schema(indices=[0,*candidates[selected]])
    usage = payload.get("usage", {})
    return parsed, usage.get("total_input_tokens",0), usage.get("total_output_tokens",0)
