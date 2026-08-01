from dotenv import load_dotenv
load_dotenv()

import os
import tweepy

X_CONSUMER_KEY = os.environ["X_CONSUMER_KEY"]
X_CONSUMER_SECRET = os.environ["X_CONSUMER_SECRET"]
X_ACCESS_TOKEN = os.environ["X_ACCESS_TOKEN"]
X_ACCESS_TOKEN_SECRET = os.environ["X_ACCESS_TOKEN_SECRET"]

client = tweepy.Client(
    consumer_key=X_CONSUMER_KEY,
    consumer_secret=X_CONSUMER_SECRET,
    access_token=X_ACCESS_TOKEN,
    access_token_secret=X_ACCESS_TOKEN_SECRET,
)

response = client.create_tweet(text="Testing my build-in-public bot's X API connection 🤖")
print("Success! Tweet posted.")
print("Tweet ID:", response.data["id"])
print(f"View it at: https://x.com/i/web/status/{response.data['id']}")
