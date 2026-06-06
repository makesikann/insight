import json
import time
import requests
from google import genai
from google.genai import types
from config import MAX_BATCH_PROFILES, GEMINI_API_KEYS, GEMINI_MODEL
from insight import InstagramInSight

_client = None

def _get_client():
    global _client
    if _client is None:
        _client = InstagramInSight()
    return _client


def fetch_profile(username: str) -> dict:
    """Fetches profile details of an Instagram user.
    Includes biography, profile picture, follower/following counts, and last 10 posts.

    Args:
        username: Instagram username to fetch profile for.

    Returns:
        Dictionary containing user profile information.
    """
    client = _get_client()
    return client.get_profile_details(username)


def fetch_connections(username: str) -> dict:
    """Fetches followers and following of an Instagram user and categorizes them.
    Connections are separated into 'verified' (celebrity/brand) and 'personal'.
    Also includes total, verified, personal, and mutual follow statistics.

    Args:
        username: Instagram username to fetch connections for.

    Returns:
        Dictionary containing categorized connection list and statistics.
    """
    client = _get_client()
    return client.get_categorized_connections(username)


def fetch_batch_profiles(usernames: list) -> dict:
    """Fetches basic profile information for multiple Instagram users in bulk.
    Maximum 15 users can be processed at once.
    Post details are not included, only biography and follower info are returned.

    Args:
        usernames: List of usernames to fetch profiles for. Maximum 15 items.

    Returns:
        Dictionary containing profile information for each username.
        Failed ones are indicated with an 'error' key.
    """
    if len(usernames) > MAX_BATCH_PROFILES:
        return {"error": f"Max {MAX_BATCH_PROFILES} profiles can be processed at once. {len(usernames)} provided."}

    client = _get_client()
    results = {}
    total = len(usernames)
    print(f"\n      -> Batch profile analysis started ({total} profiles to process)...")
    for i, uname in enumerate(usernames):
        print(f"      -> [{i+1}/{total}] Analyzing {uname}...")
        try:
            results[uname] = client.get_profile_basic(uname)
        except Exception as e:
            print(f"         [!] Error ({uname}): {str(e)}")
            results[uname] = {"error": str(e)}
        if i < len(usernames) - 1:
            time.sleep(2)

    return results


def generate_report(target_username: str) -> str:
    """Exports all collected data for the target user into a JSON report file.
    The report includes profile information and categorized connections.

    Args:
        target_username: Main target username for the report.

    Returns:
        Name of the generated report file.
    """
    client = _get_client()
    filename = client.export_report(target_username)
    return f"Report saved as '{filename}'."


def analyze_image(image_url: str, prompt: str) -> str:
    """Downloads the given image URL and analyzes it with the AI vision model.
    
    Args:
        image_url: Full URL of the image to analyze.
        prompt: Command specifying what to examine in the image (e.g., 'age estimate and clothing style').
        
    Returns:
        AI's textual analysis result of the image.
    """
    try:
        r = requests.get(image_url, timeout=10)
        if r.status_code != 200:
            return f"Failed to download image. HTTP Status: {r.status_code}"
        
        image_bytes = r.content
        import agent
        genai_client = genai.Client(api_key=GEMINI_API_KEYS[agent.current_key_index])
        response = genai_client.models.generate_content(
            model=GEMINI_MODEL,
            contents=[
                types.Part.from_bytes(data=image_bytes, mime_type="image/jpeg"),
                prompt
            ]
        )
        return response.text
    except Exception as e:
        return f"Image analysis error: {str(e)}"


TOOL_FUNCTIONS = {
    "fetch_profile": fetch_profile,
    "fetch_connections": fetch_connections,
    "fetch_batch_profiles": fetch_batch_profiles,
    "generate_report": generate_report,
    "analyze_image": analyze_image,
}
