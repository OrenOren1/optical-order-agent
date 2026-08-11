#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

: "${AWS_PROFILE:?set AWS_PROFILE to the target account profile}"
: "${ANTHROPIC_API_KEY:?set ANTHROPIC_API_KEY}"
: "${API_SHARED_SECRET:?set API_SHARED_SECRET (callers must send it as x-api-secret)}"

REGION="${AWS_REGION:-us-east-1}"
FUNC="${FUNC_NAME:-optical-order-identify}"
ROLE_NAME="${FUNC}-role"

if [[ ! -f dist/identify.zip ]]; then
  ./build.sh
fi

ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
echo "deploying ${FUNC} to account ${ACCOUNT_ID} region ${REGION}"

if ! aws iam get-role --role-name "$ROLE_NAME" >/dev/null 2>&1; then
  aws iam create-role \
    --role-name "$ROLE_NAME" \
    --assume-role-policy-document '{
      "Version": "2012-10-17",
      "Statement": [{
        "Effect": "Allow",
        "Principal": {"Service": "lambda.amazonaws.com"},
        "Action": "sts:AssumeRole"
      }]
    }' >/dev/null
  aws iam attach-role-policy \
    --role-name "$ROLE_NAME" \
    --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
  echo "created role ${ROLE_NAME}, waiting for propagation"
  sleep 10
fi
ROLE_ARN=$(aws iam get-role --role-name "$ROLE_NAME" --query Role.Arn --output text)

ENV_VARS="Variables={ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY},API_SHARED_SECRET=${API_SHARED_SECRET}}"

if aws lambda get-function --function-name "$FUNC" --region "$REGION" >/dev/null 2>&1; then
  aws lambda update-function-code \
    --function-name "$FUNC" \
    --zip-file fileb://dist/identify.zip \
    --region "$REGION" >/dev/null
  aws lambda wait function-updated --function-name "$FUNC" --region "$REGION"
  aws lambda update-function-configuration \
    --function-name "$FUNC" \
    --timeout 600 \
    --memory-size 512 \
    --environment "$ENV_VARS" \
    --region "$REGION" >/dev/null
  echo "updated function ${FUNC}"
else
  aws lambda create-function \
    --function-name "$FUNC" \
    --runtime python3.12 \
    --architectures arm64 \
    --handler handler.lambda_handler \
    --role "$ROLE_ARN" \
    --timeout 600 \
    --memory-size 512 \
    --environment "$ENV_VARS" \
    --zip-file fileb://dist/identify.zip \
    --region "$REGION" >/dev/null
  echo "created function ${FUNC}"
fi
aws lambda wait function-active --function-name "$FUNC" --region "$REGION"

if ! aws lambda get-function-url-config --function-name "$FUNC" --region "$REGION" >/dev/null 2>&1; then
  aws lambda create-function-url-config \
    --function-name "$FUNC" \
    --auth-type NONE \
    --region "$REGION" >/dev/null
  aws lambda add-permission \
    --function-name "$FUNC" \
    --action lambda:InvokeFunctionUrl \
    --principal "*" \
    --function-url-auth-type NONE \
    --statement-id FunctionURLAllowPublicAccess \
    --region "$REGION" >/dev/null
fi

URL=$(aws lambda get-function-url-config --function-name "$FUNC" --region "$REGION" --query FunctionUrl --output text)
echo "endpoint: ${URL}"
echo "test with:"
echo "  curl -s -X POST ${URL} -H 'x-api-secret: \$API_SHARED_SECRET' -H 'content-type: application/json' -d '{\"images\":[{\"data\":\"'\$(base64 -i photo.jpg)'\",\"media_type\":\"image/jpeg\"}]}'"
