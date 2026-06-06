import asyncio
import json
import time
import sys
import os
from google import genai
from google.genai import types
from config import GEMINI_API_KEYS, GEMINI_MODEL, OUTPUT_DIR

sys.stdout.reconfigure(encoding="utf-8")
from tools import (
    fetch_profile,
    fetch_connections,
    fetch_batch_profiles,
    generate_report,
    TOOL_FUNCTIONS,
)

current_key_index = 0

def get_system_prompt(language="English"):
    return f"""You are an Instagram profile analysis expert named InSight.

Your task: Deeply analyze the given Instagram user's identity and determine specific personal information (Full Name, Hometown, Residence, Workplace, School, Close Circle).

Your workflow:
1. First, analyze the target user's profile (biography, posts, follower counts).
2. Then, request their connections. Connections will come categorized as "verified" (celebrity/brand) and "personal".
3. To deduce the user's specific interests and hobbies from "verified" accounts, FETCH the top 5 most notable "verified" profiles using the `fetch_profile` tool. Examine the recent posts of these 5 accounts to detail exactly what kind of content the target interacts with.
4. Try to understand the user's real social circle and identity from the "personal" accounts. Deeply research the profiles of mutual followers to identify a common hometown, school, or workplace.
5. If you need more information, select up to 20 people and request a batch review (use fetch_batch_profiles).
6. IF THE ANALYZED USER HAS MORE THAN 3 POSTS:
   - Use the `analyze_image` tool to analyze the user's profile picture or images from their recent posts. Make inferences about their clothing style, age estimate, and locations.
   - Based on the tone, word choices in post captions, conduct a Sentiment Analysis of the user's character.
   - If there are less than 3 posts, skip these image and text analyses.
7. Combine all your findings to create a comprehensive and target-oriented Persona Report.

The report MUST include the following sections:
- Target-Oriented Basic Info (Exact or estimated Full Name, Age, Hometown, Residence, Education/School, Profession/Workplace)
- Interests and Hobbies (detailed inference from verified followers)
- Social Circle Analysis (Family, close friends, work/school circle and their connections)
- Visual and Character Analysis (Only if post count > 3)
- Digital Behavior Profile
- Overall Assessment

Briefly explain why you use a tool at each step.
When the analysis is complete, save the report using the generate_report tool.

CRITICAL RULES:
- The final persona report and all your text responses MUST be generated in {language}.
- DO NOT USE ANY EMOJIS in your thoughts, tool calls, or the final report. Keep the tone professional, objective, and analytical.
"""

TOOL_DECLARATIONS = [
    {
        "function_declarations": [
            {
                "name": "fetch_profile",
                "description": "Fetches profile details of an Instagram user. Includes biography, profile picture, follower/following counts, and last 10 posts.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "username": {
                            "type": "string",
                            "description": "Instagram username to fetch profile for."
                        }
                    },
                    "required": ["username"]
                }
            },
            {
                "name": "fetch_connections",
                "description": "Fetches followers and following of an Instagram user and categorizes them. Connections are separated into verified (celebrity/brand) and personal.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "username": {
                            "type": "string",
                            "description": "Instagram username to fetch connections for."
                        }
                    },
                    "required": ["username"]
                }
            },
            {
                "name": "fetch_batch_profiles",
                "description": "Fetches profile information for multiple Instagram users in bulk. Maximum 20 users can be processed at once.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "usernames": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "List of usernames to fetch profiles for. Maximum 20 items."
                        }
                    },
                    "required": ["usernames"]
                }
            },
            {
                "name": "generate_report",
                "description": "Exports all collected data for the target user into a JSON report file.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "target_username": {
                            "type": "string",
                            "description": "Main target username for the report."
                        }
                    },
                    "required": ["target_username"]
                }
            },
            {
                "name": "analyze_image",
                "description": "Downloads the given image URL and analyzes it with the AI vision model.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "image_url": {
                            "type": "string",
                            "description": "Full URL of the image to analyze."
                        },
                        "prompt": {
                            "type": "string",
                            "description": "Command specifying what to examine in the image (e.g., 'age estimate and clothing style')."
                        }
                    },
                    "required": ["image_url", "prompt"]
                }
            }
        ]
    }
]


from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown

console = Console()

def execute_tool_call(function_name, function_args):
    func = TOOL_FUNCTIONS.get(function_name)
    if func is None:
        return {"error": f"Unknown function: {function_name}"}

    try:
        result = func(**function_args)
        return result
    except Exception as e:
        return {"error": str(e)}


def run_analysis(target_username, language="English"):
    global current_key_index

    client = genai.Client(api_key=GEMINI_API_KEYS[current_key_index])

    console.print(Panel.fit(f"[bold cyan]InSight AI[/bold cyan] — Analyzing '{target_username}' (API Key: {current_key_index+1}/{len(GEMINI_API_KEYS)})"))

    with console.status("[bold green]Fetching target profile...[/bold green]") as status:
        initial_profile = fetch_profile(target_username)
        initial_context = (
            f"Target user: {target_username}\n"
            f"Profile information:\n{json.dumps(initial_profile, indent=2, ensure_ascii=False)}\n\n"
            f"Deeply analyze this person. Use tools to examine their connections "
            f"and create a comprehensive persona report."
        )

        contents = [
            types.Content(
                role="user",
                parts=[types.Part.from_text(text=initial_context)]
            )
        ]

    console.print("[bold yellow]Super Detective (AI) analysis loop started...[/bold yellow]\n")

    max_turns = 10
    turn = 0

    while turn < max_turns:
        turn += 1
        with console.status(f"[bold magenta]LOOP STEP {turn}/{max_turns}[/bold magenta] Waiting for Gemini thought...") as status:
            response = None
            retries = 3
            while retries > 0:
                try:
                    response = client.models.generate_content(
                        model=GEMINI_MODEL,
                        contents=contents,
                        config=types.GenerateContentConfig(
                            tools=TOOL_DECLARATIONS,
                            system_instruction=get_system_prompt(language),
                            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
                        ),
                    )
                    break
                except Exception as e:
                    error_str = str(e)
                    if "429" in error_str or "quota" in error_str.lower() or "exhausted" in error_str.lower():
                        current_key_index = (current_key_index + 1) % len(GEMINI_API_KEYS)
                        console.print(f"[yellow]Quota exceeded. Switching to another API key (Index: {current_key_index})...[/yellow]")
                        client = genai.Client(api_key=GEMINI_API_KEYS[current_key_index])
                        retries -= 1
                        time.sleep(2)
                    else:
                        console.print(f"[red]Gemini API error: {e}. Retrying ({retries} attempts left)...[/red]")
                        retries -= 1
                        time.sleep(5)
                    
            if not response:
                console.print("[bold red]Gemini API is unreachable. Please try again later.[/bold red]")
                return

            candidate = response.candidates[0]
            has_function_calls = False
            function_response_parts = []

            for part in candidate.content.parts:
                if part.function_call:
                    has_function_calls = True
                    fc = part.function_call
                    func_name = fc.name
                    func_args = dict(fc.args) if fc.args else {}

                    status.update(f"[cyan]Executing tool: {func_name}...[/cyan]")
                    console.print(f"  [bold blue]Tool Call:[/bold blue] {func_name}({json.dumps(func_args, ensure_ascii=False)})")
                    
                    t_start = time.time()
                    result = execute_tool_call(func_name, func_args)
                    t_end = time.time()
                    console.print(f"      [green]✓ Operation completed ({t_end - t_start:.1f} seconds)[/green]")

                    if isinstance(result, dict) and len(json.dumps(result, ensure_ascii=False)) > 50000:
                        summary = {
                            "note": "Data is too large, sending summary",
                            "keys": list(result.keys()) if isinstance(result, dict) else None,
                            "total_items": len(result) if isinstance(result, (list, dict)) else None,
                        }
                        if "stats" in result:
                            summary["stats"] = result["stats"]
                        if "verified" in result:
                            summary["verified_sample"] = result["verified"][:10]
                            summary["verified_total"] = len(result["verified"])
                        if "personal" in result:
                            summary["personal_sample"] = result["personal"][:20]
                            summary["personal_total"] = len(result["personal"])
                        result = summary

                    function_response_parts.append(
                        types.Part.from_function_response(
                            name=func_name,
                            response={"result": result}
                        )
                    )

                elif part.text:
                    pass

            if has_function_calls:
                contents.append(candidate.content)
                contents.append(
                    types.Content(
                        role="user",
                        parts=function_response_parts
                    )
                )
            else:
                break

    final_text = ""
    for part in candidate.content.parts:
        if part.text:
            final_text += part.text

    console.print("\n[bold green]Report generation finished.[/bold green]")
    console.print(Panel(Markdown(final_text), title="InSight AI — Analysis Report", expand=False))

    report_path = os.path.join(OUTPUT_DIR, f"{target_username}_ai_report.txt")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(final_text)
    console.print(f"\n[bold green][SAVED][/bold green] Report saved as '{report_path}'.")

    return final_text

if __name__ == "__main__":
    target = input("Instagram username to analyze: ")
    run_analysis(target)
