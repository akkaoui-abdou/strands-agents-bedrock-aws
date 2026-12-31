# Create Agent Setup

This project sets up a local Python environment for an agent and includes AWS configuration guidance.

## 1. Create a Conda environment

```bash
source ~/miniforge3/bin/activate
conda create -n create-agent python=3.14 -y
conda activate create-agent
```

## 2. Install required packages

```bash
conda install numpy
conda install pandas
conda install requests
conda install strands-agents-tools
```

If you want to install a package in the active environment explicitly:

```bash
conda install -n create-agent <package-name>
```

### Model providers

See the [Strands model providers documentation](https://strandsagents.com/docs/user-guide/sdk/model-providers/) for setup details.

| Provider | Install | Auth |
| --- | --- | --- |
| Bedrock (default) | `pip install strands-agents` | AWS credentials configured |
| Anthropic | `pip install "strands-agents[anthropic]"` | `ANTHROPIC_API_KEY` |
| OpenAI | `pip install "strands-agents[openai]"` | `OPENAI_API_KEY` |
| Ollama (local) | `pip install "strands-agents[ollama]"` | None, runs on your machine |

To install all of them at once:

```bash
pip install -r requirements.txt
```

## 3. Install AWS CLI

Official docs:
https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html

Video reference:
https://www.youtube.com/watch?v=BjBEbaO9Od4

```bash
curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o "awscliv2.zip"
unzip awscliv2.zip
sudo ./aws/install
```

Verify installation:

```bash
aws --version
```

## 4. Configure AWS credentials for the agent

Use an AWS profile instead of hardcoding keys in source code.

### Option A: AWS CLI profile (recommended)

```bash
aws configure --profile my-agent
aws configure set region us-east-1 --profile my-agent
aws sts get-caller-identity --profile my-agent
```

Enter:
- AWS Access Key ID
- AWS Secret Access Key
- Default region, for example: `us-east-1`
- Output format: `json`

This confirms your AWS credentials and profile are valid before running the agent.

Then use it in Python:

```python
import boto3

session = boto3.Session(profile_name="my-agent")
client = session.client("s3")
```

### Option B: Manual credentials file

If you are using temporary session credentials, add them to `~/.aws/credentials`:

```ini
[my-agent]
aws_access_key_id = YOUR_ACCESS_KEY
aws_secret_access_key = YOUR_SECRET_KEY
aws_session_token = YOUR_SESSION_TOKEN
region = us-east-1
```

### Option C: Environment variables

```bash
export AWS_ACCESS_KEY_ID=YOUR_ACCESS_KEY
export AWS_SECRET_ACCESS_KEY=YOUR_SECRET_KEY
export AWS_SESSION_TOKEN=YOUR_SESSION_TOKEN
export AWS_DEFAULT_REGION=us-east-1
```

Then:

```python
import boto3

client = boto3.client("s3")
```

### Option D: Amazon Bedrock API key (bearer token)

Amazon Bedrock API keys let you authenticate without configuring an AWS credentials
profile for the agent. The environment variable Boto3 recognizes is
`AWS_BEARER_TOKEN_BEDROCK` (not `AWS_BEARER_TOKEN`).

Use an AWS CLI profile for an administrator identity that is allowed to create IAM
users, attach policies, and create service-specific credentials. For example:

```bash
aws configure --profile admin
```

Create a dedicated IAM user for the agent and attach the AWS-managed
`AmazonBedrockLimitedAccess` policy:

```bash
aws iam create-user --user-name bedrock-api-user --profile admin
aws iam attach-user-policy \
  --user-name bedrock-api-user \
  --policy-arn arn:aws:iam::aws:policy/AmazonBedrockLimitedAccess \
  --profile admin
```

Generate a 30-day Bedrock API key for that user:

```bash
aws iam create-service-specific-credential \
  --user-name bedrock-api-user \
  --service-name bedrock.amazonaws.com \
  --credential-age-days 30 \
  --profile admin
```

Copy the `ServiceSpecificCredential.ServiceApiKeyValue` from the response and
store it securely. The key is shown only when generated. In the shell where you
will run the agent, enter it without echoing it or adding it to shell history:

```bash
read -rsp "Bedrock API key: " AWS_BEARER_TOKEN_BEDROCK
echo
export AWS_BEARER_TOKEN_BEDROCK
export AWS_DEFAULT_REGION=us-east-1
```

When using this key, omit `profile_name` from `BedrockModel`; otherwise Boto3
will still try to load that AWS profile:

```python
model = BedrockModel(
    model_id="us.amazon.nova-lite-v1:0",
    region_name="us-east-1",
)
```

Long-term Bedrock API keys are for development and expire after the configured
period. Use short-term API keys or an IAM role for production workloads. See the
[Amazon Bedrock API keys guide](https://docs.aws.amazon.com/bedrock/latest/userguide/api-keys.html)
for details.

## 5. Security best practices

Avoid storing AWS keys directly in code, such as:

```python
aws_access_key_id=ACCESS_KEY
aws_secret_access_key=SECRET_KEY
```

This is risky because the credentials can be exposed in source control or logs.

Prefer one of these methods instead:
- AWS CLI profiles
- environment variables
- IAM roles attached to the runtime environment

## 6. FastAPI streaming

Start the server from the project folder:

```bash
pip install -r requirements.txt
uvicorn fastapi_streaming:app --reload
```

Then, in a second terminal, send a prompt to `/stream`:

```bash
curl -N -X POST http://localhost:8000/stream -H "Content-Type: application/json" -d '{"prompt": "What is 1024 * 768?"}'
```

`-N` turns off curl's buffering, so the response prints as it arrives.

## 7. Next steps

Once the environment and AWS credentials are configured, you can run your agent and connect it to AWS services such as S3.