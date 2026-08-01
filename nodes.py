import os
import tempfile
import requests
import tweepy
import psycopg2
from langgraph.types import interrupt

from state import TweetBotState
from fetch_readme import fetch_readme          # your existing module
from readme_checker import is_readme_ready     # your existing module
from telegram_bot import send_approval_request

import google.generativeai as genai

genai.configure(api_key=os.environ["GEMINI_API_KEY"])
GEMINI_MODEL = genai.GenerativeModel("gemini-3.5-flash")

DATABASE_URL = os.environ["DATABASE_URL"]

# X (Twitter) credentials -- optional for now. If these aren't set yet
# (permissions still stuck read-only), post_tweet() falls back to a
# stub print so the rest of the pipeline stays fully testable.
X_CONSUMER_KEY = os.environ.get("X_CONSUMER_KEY")
X_CONSUMER_SECRET = os.environ.get("X_CONSUMER_SECRET")
X_ACCESS_TOKEN = os.environ.get("X_ACCESS_TOKEN")
X_ACCESS_TOKEN_SECRET = os.environ.get("X_ACCESS_TOKEN_SECRET")


# ---------- Node 1: fetch_repo_data ----------
def fetch_repo_data(state: TweetBotState) -> dict:
    """Fetches the README and runs it through the quality checker."""
    try:
        readme_text = fetch_readme(state["owner"], state["repo"])
        check = is_readme_ready(readme_text)
        return {
            "readme_text": readme_text,
            "readme_check": check,
        }
    except Exception as e:
        return {"error": f"fetch_repo_data failed: {e}"}


# ---------- Conditional gate ----------
def is_ready_router(state: TweetBotState) -> str:
    """Decides whether to continue to extraction or stop the run."""
    if state.get("error"):
        return "end"
    if state.get("readme_check", {}).get("ready"):
        return "continue"
    return "end"


# ---------- Node 2: extract_context ----------
def extract_context(state: TweetBotState) -> dict:
    """Pulls clean image URLs and a demo link out of the README."""
    check = state["readme_check"]

    fixed_images = []
    for url in check.get("image_urls", []):
        raw_url = url.replace("github.com", "raw.githubusercontent.com").replace("/blob/", "/")
        fixed_images.append(raw_url)

    demo_urls = check.get("demo_urls", [])
    demo_link = demo_urls[0] if demo_urls else None

    return {
        "images": fixed_images,
        "demo_link": demo_link,
    }


# ---------- Node 3: generate_tweet ----------
def generate_tweet(state: TweetBotState) -> dict:
    """Calls Gemini to draft a build-in-public tweet from the repo context."""
    readme_snippet = state["readme_text"][:3000]
    demo_line = f"\nDemo link: {state['demo_link']}" if state.get("demo_link") else ""

    prompt = f"""You write short, punchy "build in public" tweets announcing a
finished side project. Given the README content below, write ONE tweet
(under 280 characters) that:
- Opens with a strong hook, not just the project name
- Mentions 2-3 standout features
- Sounds like an excited indie developer, not marketing copy
- Includes the demo link if one is given
- No hashtags, no emojis unless truly natural

Repo: {state['full_name']}{demo_line}

README:
{readme_snippet}

Return ONLY the tweet text, nothing else."""

    response = GEMINI_MODEL.generate_content(prompt)
    draft = response.text.strip()

    return {"draft_tweet": draft}


# ---------- Node 4: request_approval ----------
def request_approval(state: TweetBotState) -> dict:
    """
    Sends the draft to Telegram with Approve/Reject buttons, then pauses
    the graph. Execution only continues once /telegram-webhook (in
    main.py) resumes this exact run after you tap a button.
    """
    send_approval_request(
        full_name=state["full_name"],
        draft_tweet=state["draft_tweet"],
        images=state.get("images", []),
    )

    decision = interrupt({
        "draft_tweet": state["draft_tweet"],
        "images": state.get("images", []),
        "full_name": state["full_name"],
    })
    return {"approval_status": decision}


# ---------- Conditional gate after approval ----------
def approval_router(state: TweetBotState) -> str:
    if state.get("approval_status") == "approved":
        return "post"
    return "skip"


# ---------- Node 5: post_tweet ----------
def _get_tweepy_clients():
    """
    X requires two different client objects for one post-with-image:
    - the v1.1 API for media upload (media upload has no v2 equivalent yet)
    - the v2 Client for actually creating the tweet
    Both use the same OAuth 1.0a credentials.
    """
    auth = tweepy.OAuth1UserHandler(
        X_CONSUMER_KEY, X_CONSUMER_SECRET, X_ACCESS_TOKEN, X_ACCESS_TOKEN_SECRET
    )
    api_v1 = tweepy.API(auth)
    client_v2 = tweepy.Client(
        consumer_key=X_CONSUMER_KEY,
        consumer_secret=X_CONSUMER_SECRET,
        access_token=X_ACCESS_TOKEN,
        access_token_secret=X_ACCESS_TOKEN_SECRET,
    )
    return api_v1, client_v2


def post_tweet(state: TweetBotState) -> dict:
    """
    Posts the approved draft to X, with the first image attached if one
    exists. Falls back to a stub print if credentials aren't set yet
    (e.g. your app's write permissions are still being sorted out) so
    the rest of the pipeline stays testable in the meantime.
    """
    text = state["draft_tweet"]
    images = state.get("images", [])

    creds_present = all([X_CONSUMER_KEY, X_CONSUMER_SECRET, X_ACCESS_TOKEN, X_ACCESS_TOKEN_SECRET])
    if not creds_present:
        print(f"[POST_TWEET STUB] Would post:\n{text}")
        return {"tweet_id": "PENDING_X_API_INTEGRATION"}

    api_v1, client_v2 = _get_tweepy_clients()

    media_ids = []
    if images:
        image_url = images[0]  # keep it simple: one image per tweet
        tmp_path = None
        try:
            img_response = requests.get(image_url, timeout=10)
            img_response.raise_for_status()
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                tmp.write(img_response.content)
                tmp_path = tmp.name
            media = api_v1.media_upload(filename=tmp_path)
            media_ids.append(media.media_id)
        except Exception as e:
            print(f"Image upload failed, posting text-only tweet instead: {e}")
        finally:
            if tmp_path and os.path.exists(tmp_path):
                os.remove(tmp_path)

    try:
        if media_ids:
            response = client_v2.create_tweet(text=text, media_ids=media_ids)
        else:
            response = client_v2.create_tweet(text=text)
        tweet_id = str(response.data["id"])
    except Exception as e:
        print(f"Failed to post tweet: {e}")
        return {"tweet_id": None, "error": f"post_tweet failed: {e}"}

    print(f"Posted tweet {tweet_id}")
    return {"tweet_id": tweet_id}


# ---------- Node 6: log_result ----------
def log_result(state: TweetBotState) -> dict:
    """Writes the final outcome back to your repo_status table."""
    final_status = "posted" if state.get("tweet_id") else "rejected"

    conn = psycopg2.connect(DATABASE_URL)
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO repo_status (full_name, status, tweet_text, tweet_id, last_checked_at)
        VALUES (%s, %s, %s, %s, NOW())
        ON CONFLICT (full_name)
        DO UPDATE SET status = EXCLUDED.status,
                      tweet_text = EXCLUDED.tweet_text,
                      tweet_id = EXCLUDED.tweet_id,
                      last_checked_at = NOW()
        """,
        (state["full_name"], final_status, state.get("draft_tweet"), state.get("tweet_id")),
    )
    conn.commit()
    cur.close()
    conn.close()

    return {}
