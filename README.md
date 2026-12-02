# Alexa-LLM-Chat

An Alexa skill that lets you have a spoken conversation with a GPT model hosted on Azure OpenAI.
The code runs as an AWS Lambda function.

It was made to be silly and amuse my kids, which is why it greets you with a vampire growl, speaks
in randomly shifting pitches, and defaults to a snarky attitude.

It was never published for others to use. Every conversation is paid for through my own Azure
account, so offering it publicly would have meant charging a usage fee large enough to cover
however much each person might talk to it.

This project is retired and no longer running.

## What it does

- **Chat:** whatever you say is sent to the model, and Alexa reads the answer aloud. The last few
  messages are sent along each time, so the model remembers the conversation.
- **Change attitude:** tell it how to behave (e.g. "snarky", the default) and the model takes on
  that attitude from then on.
- **Change voice:** pick from 15 Amazon Polly voices (Justin is the default). Ask for one it
  doesn't know and it lists the voices it can use, each spoken in its own voice.
- **Shifting pitch:** each answer is read in groups of five words, each group at a random pitch.

## Files

- `lambda_function.py`: the skill. One handler for each thing you can say to it.
- `redeploy.ps1`: a PowerShell script that packs `lambda_function.py` into a zip and uploads it to the Lambda function in
  one step.
- `requirements.txt`: lists the Amazon library the skill is built on (`ask-sdk-core`). That library
  was uploaded to AWS once, on its own, so `redeploy.ps1` only needs to upload `lambda_function.py`.

## Setting it up

You need an Azure account, an AWS account and an Amazon developer account.

1. **The AI model (Azure).** Create an Azure OpenAI resource and deploy a chat model. Note its chat completions address and its key.

2. **The libraries.** The skill uses Amazon's Alexa library, listed in `requirements.txt`. Lambda
   expects extra libraries in a separate zip with a top-level `python` folder. Build this zip with Python
   3.12, in PowerShell:
   ```
   pip install -r requirements.txt -t python
   Compress-Archive python deps.zip
   ```

3. **Sign in to AWS.** To upload the code to AWS (first time and after each change), sign in
   to AWS from PowerShell.
   - Install the AWS CLI (AWS's command line tool) from https://aws.amazon.com/cli/.
   - Once, run `aws configure sso`. It asks for your AWS sign-in address, region, account and role,
     then a name for this setup (a "profile"). Choose a name, e.g. `alexa-dev`.
   - Tell the AWS CLI to use that profile: `$env:AWS_PROFILE = "alexa-dev"` (this lasts until you
     close the PowerShell window).
   - Sign in: `aws sso login`. This opens your browser to confirm.

   The sign-in expires after a few hours. Run `aws sso login` again when it does.

4. **The code (AWS Lambda).** In the AWS console:
   - Create a Python 3.12 Lambda function named `python-chat-lambda`. Its handler is
     `lambda_function.lambda_handler`.
   - Add `deps.zip` as a layer and attach it to the function.
   - Add two environment variables:

     | Name                    | What it holds                             |
     |-------------------------|-------------------------------------------|
     | `AZURE_OPENAI_ENDPOINT` | The Azure OpenAI chat completions address |
     | `AZURE_OPENAI_KEY`      | The Azure OpenAI key                      |

   - Upload the code by running `redeploy.ps1`.

5. **The skill (Alexa developer console).** Create a custom skill and set its endpoint to the
   Lambda function. Then, in the Lambda function, add an Alexa Skills Kit trigger with the skill's
   ID. The skill's spoken phrases are not in this repo; create these intents:
   - `ChatIntent` with a slot named `prompt` that takes whatever the user says
   - `ChangeAttitude` with a slot named `attitude`
   - `ChangeVoiceIntent` with a slot named `voice`. Give it a custom slot type and list the voice
     names from `VALID_POLLY_VOICES` in `lambda_function.py` as its values.

6. **Try it.** Test it in the developer console, or on any Alexa device signed in to the same
   Amazon account.

After changing `lambda_function.py`, run `redeploy.ps1` again to upload it.
