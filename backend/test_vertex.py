from google import genai
from google.genai import types
client = genai.Client(
  vertexai=True, api_key="AQ.Ab8RN6IimnrudrVTCZS_rl-3mDSRhmo8LNdsrjOp4lNeBQdJWA"
)
# If your image is stored in Google Cloud Storage, you can use the from_uri class method to create a Part object.
model = "gemini-2.5-flash"
response = client.models.generate_content(
  model=model,
  contents=[
    "Hi! How are you?",
  ],
)
print(response.text, end="")
