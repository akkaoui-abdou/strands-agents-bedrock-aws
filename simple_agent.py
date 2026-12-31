import logging

import boto3
from strands import Agent
from strands.models import BedrockModel

# Configure logging
logging.getLogger("strands").setLevel(logging.DEBUG)
logging.basicConfig(
    format="%(levelname)s | %(name)s | %(message)s",
    handlers=[logging.StreamHandler()]
)

# Use AWS CLI profile and Bedrock region explicitly to avoid stale/invalid credentials
model = BedrockModel(
    model_id="us.amazon.nova-lite-v1:0",
    boto_session=boto3.Session(profile_name="my-agent", region_name="us-east-1"),
)

agent = Agent(
    model=model,
    system_prompt="You are a game master for a Dungeons & Dragons game.",
)

response = agent("Hi, I am an adventurer ready for adventure!")
print("The response", response)