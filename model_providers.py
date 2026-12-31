import boto3
from strands import Agent
from strands.models import BedrockModel
from strands.models.anthropic import AnthropicModel
from strands.models.ollama import OllamaModel
from strands.models.openai import OpenAIModel
import os


# Use AWS CLI profile and Bedrock region explicitly to avoid stale/invalid credentials
bedrock_model = BedrockModel(
    model_id="us.amazon.nova-lite-v1:0",
    boto_session=boto3.Session(profile_name="my-agent", region_name="us-east-1"),
)


# anthropic_model = AnthropicModel(
#     client_args={"api_key": os.environ["ANTHROPIC_API_KEY"]},
#     model_id="claude-sonnet-5",
#     max_tokens=1024,
#     params={"temperature": 0.7},
# )


# openai_model = OpenAIModel(
#     client_args={"api_key": os.environ["OPENAI_API_KEY"]},
#     model_id="gpt-4o",
#     params={"max_tokens": 1000, "temperature": 0.7},
# )

# ollama_model = OllamaModel(
#     host="http://localhost:11434",
#     model_id="gemma4:latest",
# )

agent = Agent(model=bedrock_model)
agent("Explain the agent loop in one paragraph.")