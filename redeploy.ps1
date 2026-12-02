# Packs lambda_function.py into a zip and uploads it as the new code for the Lambda function.
# Uses the AWS profile named in the AWS_PROFILE setting on this computer.
# If the login expired, run: aws sso login
Set-Location $PSScriptRoot
Compress-Archive .\lambda_function.py .\lambda_function.zip -Update
aws lambda update-function-code --function-name python-chat-lambda --zip-file fileb://.\lambda_function.zip
