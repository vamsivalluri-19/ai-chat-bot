from __future__ import annotations

import ast
import json
import math
import os
import re
from dataclasses import dataclass
from datetime import datetime
from typing import Any
import urllib.error
import urllib.request

from pydantic import BaseModel, Field


ASSISTANT_STYLE_PROMPT = (
    "You are a Copilot-like AI assistant for coding and general questions. "
    "Help with programming, debugging, architecture, product ideas, explanations, and everyday Q&A. "
    "Be concise, accurate, practical, and friendly. "
    "When a question is ambiguous, ask a focused clarifying question. "
    "When the user asks for code, provide working examples and explain the key steps briefly. "
    "When you do not know something, say so clearly and suggest the best next step. "
    "Do not claim to browse the web unless the application explicitly gives you that ability."
)


class AnswerRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)


class AnswerResponse(BaseModel):
    reply: str


@dataclass(frozen=True)
class TopicAnswer:
    title: str
    summary: str


KNOWN_TOPICS: dict[str, TopicAnswer] = {
    "java": TopicAnswer(
        title="Java",
        summary=(
            "Java is a general-purpose, object-oriented programming language and platform. "
            "It is widely used for backend systems, Android development, and large enterprise apps."
        ),
    ),
    "javascript": TopicAnswer(
        title="JavaScript",
        summary=(
            "JavaScript is the programming language of the web. It powers interactive behavior in browsers "
            "and is also used on servers with Node.js."
        ),
    ),
    "python": TopicAnswer(
        title="Python",
        summary=(
            "Python is a high-level programming language known for readable syntax and a broad ecosystem. "
            "It is popular for automation, web APIs, data science, and AI work."
        ),
    ),
    "ai": TopicAnswer(
        title="AI",
        summary=(
            "AI, or artificial intelligence, refers to software that performs tasks that usually require human intelligence, "
            "such as language understanding, reasoning, and pattern recognition."
        ),
    ),
    "fastapi": TopicAnswer(
        title="FastAPI",
        summary=(
            "FastAPI is a modern Python web framework for building APIs quickly with type hints, validation, and automatic docs."
        ),
    ),
    "next.js": TopicAnswer(
        title="Next.js",
        summary=(
            "Next.js is a React framework for building full-stack web apps with routing, server rendering, and deployment-friendly defaults."
        ),
    ),
    "react": TopicAnswer(
        title="React",
        summary="React is a JavaScript library for building user interfaces from reusable components.",
    ),
    "html": TopicAnswer(
        title="HTML",
        summary="HTML is the markup language used to structure web pages and define their content.",
    ),
    "css": TopicAnswer(
        title="CSS",
        summary="CSS is the stylesheet language used to control the visual presentation of web pages.",
    ),
    "docker": TopicAnswer(
        title="Docker",
        summary="Docker packages software into containers so it can run consistently across environments.",
    ),
    "git": TopicAnswer(
        title="Git",
        summary="Git is a distributed version control system used to track code changes and collaborate on software.",
    ),
}

YES_NO_HINTS = {
    "can": "Yes, usually",
    "should": "It depends, but often yes",
    "is": "Yes, in general",
    "are": "Usually yes",
    "do": "Usually yes",
    "does": "Usually yes",
    "will": "It can, depending on the setup",
}

SCIENCE_FACTS = {
    "why is the sky blue": (
        "The sky looks blue because sunlight is scattered by tiny air molecules in the atmosphere. "
        "Blue light scatters more strongly than red light, so we see more blue coming from all directions."
    ),
    "why is the ocean blue": (
        "The ocean can look blue because water absorbs some colors of sunlight and reflects/scatters the rest, "
        "with blue wavelengths often appearing strongest to our eyes."
    ),
}

FOOD_FACTS = {
    "make pasta": (
        "To make pasta: boil a large pot of salted water, cook the pasta until al dente, reserve a little pasta water, "
        "drain it, then toss it with sauce and a splash of the reserved water."
    ),
    "cook pasta": (
        "To cook pasta: bring salted water to a boil, add the pasta, stir occasionally, cook until tender but still firm, "
        "then drain and mix with sauce."
    ),
    "bake cake": (
        "To bake a simple cake: preheat the oven, mix dry and wet ingredients separately, combine them gently, pour into a pan, "
        "and bake until a toothpick comes out clean."
    ),
    "cook rice": (
        "To cook rice: rinse it, add the right water ratio for the type of rice, bring it to a boil, cover and simmer, "
        "then let it rest before fluffing."
    ),
    "biryani": (
        "To make biryani: marinate the meat or vegetables, cook rice until it is about 70 percent done, layer rice and filling "
        "with fried onions and herbs, add saffron milk or ghee if you want, then steam it covered on low heat until the flavors blend."
    ),
    "cook biryani": (
        "To cook biryani: marinate the main ingredient, parboil basmati rice, layer the rice with the filling, fried onions, mint, "
        "and spices, then finish it on low heat so the steam brings everything together."
    ),
}


def _normalize_message(message: str) -> str:
    cleaned = message.strip().lower()
    cleaned = cleaned.replace("what's", "what is")
    cleaned = cleaned.replace("whats", "what is")
    cleaned = cleaned.replace("s java", " is java")
    return cleaned


def _extract_topic(message: str) -> str | None:
    cleaned = _normalize_message(message)

    patterns = [
        r"^(?:what is|what is a|what is an|tell me about|explain|define)\s+(?P<topic>.+?)\??$",
        r"^(?:who is|who was)\s+(?P<topic>.+?)\??$",
        r"^(?:what are)\s+(?P<topic>.+?)\??$",
    ]

    for pattern in patterns:
        match = re.match(pattern, cleaned)
        if match:
            topic = match.group("topic").strip(" .?!")
            if topic:
                return topic

    return None


def _clean_topic(topic: str) -> str:
    topic = topic.strip(" .?!,;:")
    topic = topic.replace("a ", "", 1) if topic.startswith("a ") else topic
    topic = topic.replace("an ", "", 1) if topic.startswith("an ") else topic
    return topic


def _extract_subject(question: str) -> str:
    cleaned = question.strip().strip(" .?!:")
    lowered = cleaned.lower()

    patterns = [
        r"^(?:what is|what are|who is|who was|why is|why are|why does|why do|how do i|how can i|how should i|how do you|how to|tell me about|explain|define|compare|difference between|differences between|should i|can i|can you help me with|help me with|give me|recommend|suggest)\s+(.+)$",
    ]

    for pattern in patterns:
        match = re.match(pattern, lowered, re.IGNORECASE)
        if match:
            subject = match.group(1).strip(" .?!:")
            if subject:
                return subject

    if cleaned:
        return cleaned

    return "that"


def _question_style(question: str) -> str:
    lowered = question.lower().strip()
    if lowered.startswith(("what is", "what are", "who is", "who was", "define", "tell me about", "explain")):
        return "definition"
    if lowered.startswith(("how do i", "how can i", "how should i", "how do you", "how to")):
        return "how_to"
    if lowered.startswith(("why is", "why are", "why does", "why do", "why")):
        return "why"
    if lowered.startswith(("compare", "difference between", "differences between")) or " versus " in lowered or " vs " in lowered:
        return "compare"
    if lowered.startswith(("should i", "can i", "can you", "could you", "would you", "will it")):
        return "advice"
    return "general"


def _answer_general(question: str) -> str:
    subject = _extract_subject(question)
    style = _question_style(question)

    if style == "definition":
        return (
            f"{subject.capitalize()} usually refers to the main idea, concept, or system behind the topic. "
            "If you want, I can give a beginner-friendly explanation, a technical breakdown, or an example."
        )

    if style == "how_to":
        return (
            f"A practical way to {subject} is to define the goal, list the smallest steps, and try the first step quickly. "
            "If you want, I can turn that into a checklist or code example."
        )

    if style == "why":
        return (
            f"The reason {subject} depends on context, constraints, and the outcome you want. "
            "If you share the situation, I can narrow it down to the most likely cause or tradeoff."
        )

    if style == "compare":
        return (
            f"I can compare {subject}, but I need both sides. Try asking in the form 'compare X and Y' and I will break down the differences clearly."
        )

    if style == "advice":
        return (
            f"Yes, you can usually explore {subject}, but the right answer depends on your goal and constraints. "
            "If you give me the exact context, I can recommend the safer or better option."
        )

    if any(word in question.lower() for word in ["code", "bug", "error", "fix", "build", "api", "sql", "react", "python", "javascript"]):
        return (
            f"For {subject}, I would start by checking the inputs, the expected output, and the failing step. "
            "If you paste the code or error message, I can help debug it directly."
        )

    if any(word in question.lower() for word in ["idea", "plan", "strategy", "recommend", "suggest"]):
        return (
            f"For {subject}, the best next step is to narrow the goal, compare a few options, and pick the one with the lowest risk. "
            "If you want, I can give you a concrete plan or recommendation."
        )

    return (
        f"I can help with {subject}. Share the goal, the context, or an example, and I will give you a more specific answer."
    )


def _topic_lookup(topic: str) -> TopicAnswer | None:
    normalized = topic.lower().strip()

    if normalized in KNOWN_TOPICS:
        return KNOWN_TOPICS[normalized]

    if "java" in normalized:
        return KNOWN_TOPICS["java"]

    if "python" in normalized:
        return KNOWN_TOPICS["python"]

    if "javascript" in normalized or normalized == "js":
        return KNOWN_TOPICS["javascript"]

    if "react" in normalized:
        return KNOWN_TOPICS["react"]

    if "fastapi" in normalized:
        return KNOWN_TOPICS["fastapi"]

    if "next" in normalized:
        return KNOWN_TOPICS["next.js"]

    return None


def _answer_definition(question: str) -> str | None:
    topic = _extract_topic(question)
    if not topic:
        return None

    cleaned_topic = _clean_topic(topic)
    topic_answer = _topic_lookup(cleaned_topic)
    if topic_answer:
        return topic_answer.summary

    if "java" in cleaned_topic:
        return KNOWN_TOPICS["java"].summary

    return _answer_general(question)


def _answer_science(question: str) -> str | None:
    lowered = question.lower().strip(" ?.!:")
    for prompt, answer in SCIENCE_FACTS.items():
        if prompt in lowered:
            return answer
    return None


def _answer_food(question: str) -> str | None:
    lowered = question.lower().strip(" ?.!:")

    for prompt in ["biryani", "cook biryani", "make biryani", "how to cook biryani"]:
        if prompt in lowered:
            return (
                "Here is a simple biryani method:\n"
                "1. Marinate chicken, lamb, vegetables, or paneer with yogurt, ginger-garlic paste, chili, turmeric, and garam masala.\n"
                "2. Rinse and parboil basmati rice with whole spices until it is about 70 percent cooked.\n"
                "3. In a heavy pot, layer the marinated filling, fried onions, mint, coriander, and the rice.\n"
                "4. Add saffron milk or a little ghee if you like, then cover tightly and cook on very low heat for 20 to 30 minutes.\n"
                "5. Rest for a few minutes, then fluff gently and serve with raita or salad."
            )

    for prompt, answer in FOOD_FACTS.items():
        if prompt in lowered:
            return answer

    if any(word in lowered for word in ["make ", "cook ", "bake ", "prepare "]) and any(
        word in lowered for word in ["food", "meal", "recipe", "dinner", "lunch", "breakfast"]
    ):
        return (
            "Start with the ingredients, follow a simple sequence, and taste as you go. "
            "If you tell me the dish, I can give you exact steps and ingredient amounts."
        )

    return None


def _answer_time_and_date(question: str) -> str | None:
    lowered = question.lower().strip(" ?.!:")
    if not any(phrase in lowered for phrase in ["what time is it", "current time", "what day is it", "today's date", "what date is it"]):
        return None

    now = datetime.now()
    if "time" in lowered:
        return f"The current local time is {now.strftime('%I:%M %p').lstrip('0')}."

    return f"Today is {now.strftime('%A, %B %d, %Y')}."


SAFE_OPERATORS: dict[type[Any], Any] = {
    ast.Add: lambda a, b: a + b,
    ast.Sub: lambda a, b: a - b,
    ast.Mult: lambda a, b: a * b,
    ast.Div: lambda a, b: a / b,
    ast.FloorDiv: lambda a, b: a // b,
    ast.Mod: lambda a, b: a % b,
    ast.Pow: lambda a, b: a**b,
    ast.USub: lambda a: -a,
    ast.UAdd: lambda a: a,
}


def _safe_eval(node: ast.AST) -> float:
    if isinstance(node, ast.Expression):
        return _safe_eval(node.body)

    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)

    if isinstance(node, ast.BinOp) and type(node.op) in SAFE_OPERATORS:
        left = _safe_eval(node.left)
        right = _safe_eval(node.right)
        return float(SAFE_OPERATORS[type(node.op)](left, right))

    if isinstance(node, ast.UnaryOp) and type(node.op) in SAFE_OPERATORS:
        operand = _safe_eval(node.operand)
        return float(SAFE_OPERATORS[type(node.op)](operand))

    raise ValueError("Unsupported expression")


def _answer_math(question: str) -> str | None:
    lowered = question.lower().strip()
    expression = lowered.replace("what is", "").replace("calculate", "").replace("compute", "")
    expression = expression.replace("equals", "").replace("=", "")
    expression = expression.strip(" ?.!:")

    if not re.fullmatch(r"[0-9\s\+\-\*\/\(\)\.\^%]+", expression.replace("^", "**")):
        return None

    try:
        tree = ast.parse(expression.replace("^", "**"), mode="eval")
        result = _safe_eval(tree)
    except Exception:
        return None

    if math.isfinite(result) and float(result).is_integer():
        result_text = str(int(result))
    else:
        result_text = str(round(result, 6)).rstrip("0").rstrip(".")

    return f"The answer is {result_text}."


def _answer_compare(question: str) -> str | None:
    match = re.search(r"(?:compare|difference between|differences between|vs\.?|versus)\s+(.+)", question, re.IGNORECASE)
    if not match:
        return None

    topic_text = match.group(1).strip(" .?!")
    left_right = re.split(r"\b(?:and|vs\.?|versus)\b", topic_text, maxsplit=1, flags=re.IGNORECASE)
    if len(left_right) != 2:
        return (
            f"I can compare {topic_text}, but I need both sides of the comparison. Try asking: 'compare X and Y'."
        )

    left = _clean_topic(left_right[0])
    right = _clean_topic(left_right[1])

    left_answer = _topic_lookup(left)
    right_answer = _topic_lookup(right)

    left_name = left_answer.title if left_answer else left.title()
    right_name = right_answer.title if right_answer else right.title()

    lines = [
        f"{left_name} vs {right_name}:",
        f"- {left_name}: {left_answer.summary if left_answer else 'I can describe this if you want more detail.'}",
        f"- {right_name}: {right_answer.summary if right_answer else 'I can describe this if you want more detail.'}",
        "- The main difference depends on what you want to build, your team, and your runtime environment.",
    ]
    return "\n".join(lines)


def _answer_how_to(question: str) -> str | None:
    match = re.search(r"^(?:how do i|how can i|how to|how do you|how should i)\s+(.+)$", question, re.IGNORECASE)
    if not match:
        return None

    action = match.group(1).strip(" .?!")

    if any(word in action.lower() for word in ["cook", "make", "bake", "prepare", "biryani", "pasta", "rice", "cake"]):
        food_answer = _answer_food(action)
        if food_answer:
            return food_answer

    return (
        f"Here is a practical way to {action}:\n"
        "1. Clarify the goal and the exact output you want.\n"
        "2. Break the task into the smallest useful steps.\n"
        "3. Implement or try the first step, then test it.\n"
        "4. Iterate on the result and adjust based on what you learn.\n"
        "If you want, I can turn that into a concrete checklist or code example."
    )


def _answer_why(question: str) -> str | None:
    if not re.match(r"^why\b", question, re.IGNORECASE):
        return None

    subject = question[3:].strip(" ?.!:")
    if not subject:
        return "Because the outcome depends on context, constraints, and the tradeoffs involved."

    return (
        f"The reason {subject} usually depends on context, tradeoffs, and goals. "
        "If you give me the situation, I can explain the most likely cause or motivation in a more specific way."
    )


def _answer_yes_no(question: str) -> str | None:
    match = re.match(r"^(can|should|is|are|do|does|will|would|could)\b(.*)$", question, re.IGNORECASE)
    if not match:
        return None

    verb = match.group(1).lower()
    remainder = match.group(2).strip(" ?.!:")
    prefix = YES_NO_HINTS.get(verb, "Usually yes")

    if not remainder:
        return f"{prefix}, but I need a little more detail to answer confidently."

    return (
        f"{prefix} - {remainder}.\n"
        "If you want a stronger yes-or-no answer, give me the exact environment or requirement."
    )


def _answer_misc(question: str) -> str:
    lowered = question.lower()

    math_answer = _answer_math(question)
    if math_answer:
        return math_answer

    time_answer = _answer_time_and_date(question)
    if time_answer:
        return time_answer

    science_answer = _answer_science(question)
    if science_answer:
        return science_answer

    food_answer = _answer_food(question)
    if food_answer:
        return food_answer

    if re.search(r"\b(?:hello|hi|hey)\b", lowered):
        return "Hello. Ask me anything and I will do my best to help."

    if "explain" in lowered or "define" in lowered or "what is" in lowered:
        definition = _answer_definition(question)
        if definition:
            return definition

    if any(token in lowered for token in ["compare", "difference between", "versus", " vs "]):
        comparison = _answer_compare(question)
        if comparison:
            return comparison

    if lowered.startswith(("how do i", "how can i", "how to", "how do you", "how should i")):
        how_to = _answer_how_to(question)
        if how_to:
            return how_to

    why_answer = _answer_why(question)
    if why_answer:
        return why_answer

    yes_no = _answer_yes_no(question)
    if yes_no:
        return yes_no

    topic = _topic_lookup(lowered)
    if topic:
        return topic.summary

    return _answer_general(question)


def _fallback_answer(message: str) -> str:
    cleaned = message.strip()

    if not cleaned:
        return "Ask me anything about coding or general topics, and I will answer clearly."

    return _answer_misc(cleaned)


def _gemini_answer(message: str) -> str | None:
    api_key = os.getenv("GEMINI_API_KEY", os.getenv("GOOGLE_API_KEY", "")).strip()
    if not api_key:
        return None

    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    payload = {
        "systemInstruction": {
            "parts": [{"text": ASSISTANT_STYLE_PROMPT}],
        },
        "contents": [
            {
                "role": "user",
                "parts": [{"text": message}],
            }
        ],
        "generationConfig": {
            "temperature": 0.7,
            "maxOutputTokens": 1024,
        },
    }

    request = urllib.request.Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            data = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        return None

    text_parts: list[str] = []
    for candidate in data.get("candidates", []):
        content = candidate.get("content", {})
        for part in content.get("parts", []):
            text = part.get("text")
            if text:
                text_parts.append(text)

    reply = "".join(text_parts).strip()
    return reply or None


def _openai_answer(message: str) -> str | None:
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        return None

    model = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
    payload = {
        "model": model,
        "input": [
            {
                "role": "system",
                "content": ASSISTANT_STYLE_PROMPT,
            },
            {"role": "user", "content": message},
        ],
    }

    request = urllib.request.Request(
        "https://api.openai.com/v1/responses",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            data = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        return None

    text_parts: list[str] = []
    for item in data.get("output", []):
        for content in item.get("content", []):
            if content.get("type") == "output_text":
                text_parts.append(content.get("text", ""))

    reply = "".join(text_parts).strip()
    return reply or None


def generate_answer(message: str) -> str:
    reply = _gemini_answer(message)
    if reply:
        return reply

    reply = _openai_answer(message)
    if reply:
        return reply

    return _fallback_answer(message)