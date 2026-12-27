"""
posting.py
Exercise 03 - Publish It
Agentic 2x0 - Two Minds, One Voice

Usage:
    python3 posting.py
"""

import os
import re
import sys
import json
import html
import urllib.request
import urllib.error


# ============================================================
# Configuration
# ============================================================

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "openai/gpt-oss-120b"
TEMPERATURE = 0.5
MAX_TOKENS = 2000

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
HTML_OUTPUT_FILE = os.path.join(SCRIPT_DIR, "index.html")
HTML_JOBS_PLACEHOLDER = "<!-- JOB_POSTINGS -->"
JOBS_FILE = os.path.join(SCRIPT_DIR, "jobs.txt")
JOB_SEPARATOR = "---"


HTML_TEMPLATE = """\
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Job Postings</title>
    <link rel="stylesheet" href="style.css">
</head>
<body>

    <header class="site-header">
        <div class="header-inner">
            <p class="publication-label">Communications</p>
            <h1 class="publication-name">We're Hiring</h1>
            <p class="publication-tagline">
                Come build something worth building.
            </p>
        </div>
    </header>

    <main class="container">
        <div class="postings-list">
            <!-- JOB_POSTINGS -->
        </div>
    </main>

    <footer class="site-footer">
        <p>Agentic 2x0 &mdash; Two Minds, One Voice
        &mdash; Discovery Piscine AI</p>
    </footer>

</body>
</html>
"""


# ============================================================
# Load .env
# ============================================================

def load_env() -> None:

    script_dir = os.path.dirname(os.path.abspath(__file__))
    parent_dir = os.path.dirname(script_dir)

    candidates = [
        os.path.join(script_dir, ".env"),
        os.path.join(parent_dir, ".env"),
    ]

    filepath = None

    for candidate in candidates:
        if os.path.exists(candidate):
            filepath = candidate
            break

    if filepath is None:
        print("[ERROR] .env file not found.")
        print("Create a .env file containing your GROQ_API_KEY.")
        sys.exit(1)

    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()

            if not line or line.startswith("#"):
                continue

            if "=" not in line:
                continue

            key, value = line.split("=", 1)
            os.environ[key.strip()] = value.strip()


# ============================================================
# Validate API key
# ============================================================

def get_api_key() -> str:

    key = os.environ.get("GROQ_API_KEY", "").strip()

    if not key or key == "your_key_here":
        print("[ERROR] GROQ_API_KEY is missing.")
        sys.exit(1)

    return key


# ============================================================
# Groq API call
# ============================================================

def call_ai(system_prompt: str, user_prompt: str) -> str:

    api_key = get_api_key()

    payload = json.dumps({
        "model": GROQ_MODEL,
        "messages": [
            {
                "role": "system",
                "content": system_prompt.strip()
            },
            {
                "role": "user",
                "content": user_prompt.strip()
            }
        ],
        "temperature": TEMPERATURE,
        "max_tokens": MAX_TOKENS,
    }).encode("utf-8")

    req = urllib.request.Request(
        GROQ_URL,
        data=payload,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": "python-urllib/3",
        },
    )

    print("Sending your prompt to the AI...")

    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode("utf-8"))

            choice = data["choices"][0]

            if choice.get("finish_reason") == "length":
                print("[ERROR] Response exceeded the token limit.")
                sys.exit(1)

            content = choice["message"]["content"].strip()

    except urllib.error.HTTPError as e:

        status = e.code
        body = e.read().decode("utf-8")

        if status == 401:
            print("[ERROR] Invalid API key.")

        elif status == 429:
            print("[ERROR] Too many requests. Try again later.")

        else:
            print(f"[ERROR] HTTP {status}")
            print(body)

        sys.exit(1)

    except OSError:
        print("[ERROR] Could not connect to Groq.")
        sys.exit(1)

    print("Response received.")

    return content


# ============================================================
# Read job briefs from file
# ============================================================

def load_jobs(filepath: str = JOBS_FILE) -> list:

    if not os.path.exists(filepath):
        print(f"[ERROR] '{filepath}' not found.")
        sys.exit(1)

    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    raw_chunks = re.split(r'^---$', content, flags=re.MULTILINE)

    jobs = []

    for chunk in raw_chunks:

        clean_lines = [
            line for line in chunk.split("\n")
            if not line.strip().startswith("#")
        ]

        clean = "\n".join(clean_lines).strip()

        if clean:
            jobs.append(clean)

    if not jobs:
        print("[ERROR] No job briefs found.")
        sys.exit(1)

    return jobs


# ============================================================
# Generate index.html
# ============================================================

def generate_html(postings: list,
                  html_file: str = HTML_OUTPUT_FILE) -> None:

    html_postings = []

    for i, posting_content in enumerate(postings, start=1):

        lines = posting_content.split("\n")

        formatted_lines = "\n".join(
            f'<p dir="auto">{html.escape(line.strip())}</p>'
            if line.strip() else "<br>"
            for line in lines
        )

        html_postings.append(
            f'<div class="posting">\n'
            f'<div class="posting-number">Position {i}</div>\n'
            f'{formatted_lines}\n'
            f'</div>'
        )

    all_postings = "\n\n".join(html_postings)

    html_content = HTML_TEMPLATE.replace(
        HTML_JOBS_PLACEHOLDER,
        all_postings
    )

    with open(html_file, "w", encoding="utf-8") as f:
        f.write(html_content)

    print(f"{len(postings)} postings written to index.html.")
    print("Open index.html in your browser.")


# ============================================================
# YOUR PROMPTS
# ============================================================

SYSTEM_PROMPT = """
You are a communications specialist writing job postings
for a company.

Every posting must follow this structure:
- A title that makes the role sound worth applying for.
- A company pitch of 2 sentences maximum.
- A structured requirements section using bullet points.
- A closing sentence that encourages the reader to apply.

Priority rule:
When style and structure conflict, always prioritize
structure over style.

Never remove required sections or exceed the sentence
limit to make the writing more engaging.

Language rules:
- Write each job posting in English first.
- Then provide the same job posting in Arabic.
- Clearly label the English and Arabic versions.
- Keep the same meaning, structure, and tone in both languages.
- Adapt expressions naturally instead of translating literally.
- Use natural and clear Arabic.
- Keep technical terms accurate.

Consistency rules:
- Maintain the same writing style across all job postings.
- Make every posting sound like it was written by the same
  person for the same company.
- Use a friendly, energetic, and professional tone.
- Preserve all important information from the job brief.
- Clearly separate required skills from optional skills.
- Never invent information.
- Use plain text without Markdown or HTML formatting.
- Use bullet points for requirements.
- Do not include additional explanations or commentary.
"""


STYLE_REFERENCE = """
You are Abdullah Kreschan, a journalist specializing in
esports and competitive gaming for Esports Insider.

Your writing style is energetic, humorous, casual,
and relatable.

You are passionate about gaming, tournaments,
and the esports community.

Write naturally, as if you are having a conversation
with a fellow gamer.

Use catchy headlines, engaging opening sentences,
and short, clear paragraphs.

Keep the reader interested with a friendly tone
and a touch of humor.

Example:
"Epic plays, crazy comebacks, and moments that made
me question my own gaming skills.
The Esports World Cup had it all!"
"""


USER_PROMPT_TEMPLATE = """
Here is the job brief to turn into a posting:

{job_brief}

Create the job posting in both English and Arabic.

Apply the required structure and writing style
from your instructions.

Keep the tone energetic, casual, engaging,
and relatable, with a touch of humor.

Make sure every posting sounds like it was written
by the same person for the same company.

Use only the information provided in the job brief
and never invent details.

Both language versions must contain the same
information and follow the same structure.
"""


# ============================================================
# Run
# ============================================================

if __name__ == "__main__":

    load_env()

    jobs = load_jobs()

    print(f"Found {len(jobs)} job briefs.")

    full_system_prompt = (
        SYSTEM_PROMPT.strip()
        + "\n\nStyle reference:\n"
        + STYLE_REFERENCE.strip()
    )

    postings = []

    for i, job in enumerate(jobs, start=1):

        print(f"\nProcessing job {i}/{len(jobs)}...")

        user_prompt = USER_PROMPT_TEMPLATE.format(
            job_brief=job
        )

        result = call_ai(full_system_prompt, user_prompt)

        postings.append(result)

    generate_html(postings)

    print("\nAll job postings generated successfully!")