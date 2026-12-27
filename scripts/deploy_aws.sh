#!/usr/bin/env bash
# Deploy ServerPulse Cloud to AWS Elastic Beanstalk (PaaS) + Amazon Aurora PostgreSQL (Serverless v2 Express)
set -euo pipefail

REGION="${AWS_REGION:-ap-southeast-2}"
APP_NAME="serverpulse-cloud"
ENV_NAME="serverpulse-prod-env"
CLUSTER_ID="serverpulse-aurora-cluster"
INSTANCE_ID="${CLUSTER_ID}-instance-1"
DB_NAME="postgres"
DB_USER="postgres"

echo "=== 1. Verifying AWS CLI identity in region ${REGION} ==="
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
echo "Authenticated AWS Account: ${ACCOUNT_ID}"

echo "=== 2. Provisioning Amazon Aurora PostgreSQL Serverless v2 (Express Configuration) ==="
if ! aws rds describe-db-clusters --region "${REGION}" --db-cluster-identifier "${CLUSTER_ID}" >/dev/null 2>&1; then
  echo "Creating Aurora PostgreSQL Express Configuration cluster (Serverless v2, 0.0-4.0 ACU, IAM DB Auth)..."
  aws rds create-db-cluster --region "${REGION}" \
    --db-cluster-identifier "${CLUSTER_ID}" \
    --engine aurora-postgresql \
    --with-express-configuration >/dev/null
else
  echo "Aurora cluster ${CLUSTER_ID} already exists."
fi

echo "Waiting for Aurora writer instance (${INSTANCE_ID}) to become available..."
aws rds wait db-instance-available --region "${REGION}" --db-instance-identifier "${INSTANCE_ID}"

AURORA_ENDPOINT=$(aws rds describe-db-clusters --region "${REGION}" \
  --db-cluster-identifier "${CLUSTER_ID}" --query "DBClusters[0].Endpoint" --output text)
AURORA_RESOURCE_ID=$(aws rds describe-db-clusters --region "${REGION}" \
  --db-cluster-identifier "${CLUSTER_ID}" --query "DBClusters[0].DbClusterResourceId" --output text)
echo "Aurora Writer Endpoint: ${AURORA_ENDPOINT}"
echo "Aurora Resource ID:     ${AURORA_RESOURCE_ID}"

echo "=== 3. Ensuring Elastic Beanstalk IAM Roles & Least-Privilege Aurora IAM DB Auth Policy ==="
if ! aws iam get-role --role-name aws-elasticbeanstalk-ec2-role >/dev/null 2>&1; then
  aws iam create-role --role-name aws-elasticbeanstalk-ec2-role \
    --assume-role-policy-document '{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Principal":{"Service":"ec2.amazonaws.com"},"Action":"sts:AssumeRole"}]}' >/dev/null
  aws iam attach-role-policy --role-name aws-elasticbeanstalk-ec2-role \
    --policy-arn arn:aws:iam::aws:policy/AWSElasticBeanstalkWebTier
  aws iam create-instance-profile --instance-profile-name aws-elasticbeanstalk-ec2-role >/dev/null || true
  aws iam add-role-to-instance-profile --instance-profile-name aws-elasticbeanstalk-ec2-role --role-name aws-elasticbeanstalk-ec2-role || true
  sleep 10
fi

# Grant EC2 instance role least-privilege rds-db:connect strictly for this Aurora cluster & user
AURORA_IAM_POLICY=$(cat <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "rds-db:connect",
      "Resource": "arn:aws:rds-db:${REGION}:${ACCOUNT_ID}:dbuser:${AURORA_RESOURCE_ID}/${DB_USER}"
    }
  ]
}
EOF
)
aws iam put-role-policy \
  --role-name aws-elasticbeanstalk-ec2-role \
  --policy-name ServerPulseAuroraIAMAuth \
  --policy-document "${AURORA_IAM_POLICY}"

if ! aws iam get-role --role-name aws-elasticbeanstalk-service-role >/dev/null 2>&1; then
  aws iam create-role --role-name aws-elasticbeanstalk-service-role \
    --assume-role-policy-document '{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Principal":{"Service":"elasticbeanstalk.amazonaws.com"},"Action":"sts:AssumeRole"}]}' >/dev/null
  aws iam attach-role-policy --role-name aws-elasticbeanstalk-service-role \
    --policy-arn arn:aws:iam::aws:policy/service-role/AWSElasticBeanstalkEnhancedHealth
  aws iam attach-role-policy --role-name aws-elasticbeanstalk-service-role \
    --policy-arn arn:aws:iam::aws:policy/service-role/AWSElasticBeanstalkManagedUpdatesCustomerRolePolicy
fi

echo "=== 4. Packaging Application Bundle and Uploading to Amazon S3 ==="
S3_BUCKET="elasticbeanstalk-${REGION}-${ACCOUNT_ID}"
if ! aws s3api head-bucket --bucket "${S3_BUCKET}" 2>/dev/null; then
  aws s3api create-bucket --region "${REGION}" --bucket "${S3_BUCKET}" \
    --create-bucket-configuration LocationConstraint="${REGION}" >/dev/null
fi

VERSION_LABEL="v-$(date +%Y%m%d-%H%M%S)"
ZIP_FILE="/tmp/${APP_NAME}-${VERSION_LABEL}.zip"
rm -f "${ZIP_FILE}"
zip -r -q "${ZIP_FILE}" app templates static requirements.txt Procfile .ebextensions
aws s3 cp "${ZIP_FILE}" "s3://${S3_BUCKET}/${APP_NAME}/${VERSION_LABEL}.zip" --region "${REGION}"

echo "=== 5. Deploying to AWS Elastic Beanstalk (Python 3.12 on Amazon Linux 2023) ==="
aws elasticbeanstalk create-application --region "${REGION}" --application-name "${APP_NAME}" \
  --description "ServerPulse Cloud — Server Fleet Monitoring & SLA Service" >/dev/null 2>&1 || true

aws elasticbeanstalk create-application-version --region "${REGION}" \
  --application-name "${APP_NAME}" \
  --version-label "${VERSION_LABEL}" \
  --source-bundle S3Bucket="${S3_BUCKET}",S3Key="${APP_NAME}/${VERSION_LABEL}.zip" >/dev/null

SOLUTION_STACK=$(aws elasticbeanstalk list-available-solution-stacks --region "${REGION}" \
  --query "SolutionStacks[?contains(@, 'Amazon Linux 2023') && contains(@, 'Python 3.12')] | [0]" --output text)
echo "Solution Stack: ${SOLUTION_STACK}"

OPTION_SETTINGS=$(cat <<EOF
[
  {"Namespace":"aws:autoscaling:launchconfiguration","OptionName":"IamInstanceProfile","Value":"aws-elasticbeanstalk-ec2-role"},
  {"Namespace":"aws:autoscaling:launchconfiguration","OptionName":"InstanceType","Value":"t3.micro"},
  {"Namespace":"aws:elasticbeanstalk:environment","OptionName":"EnvironmentType","Value":"SingleInstance"},
  {"Namespace":"aws:elasticbeanstalk:environment","OptionName":"ServiceRole","Value":"aws-elasticbeanstalk-service-role"},
  {"Namespace":"aws:elasticbeanstalk:healthreporting:system","OptionName":"SystemType","Value":"enhanced"},
  {"Namespace":"aws:elasticbeanstalk:application:environment","OptionName":"ENVIRONMENT","Value":"production"},
  {"Namespace":"aws:elasticbeanstalk:application:environment","OptionName":"AWS_REGION","Value":"${REGION}"},
  {"Namespace":"aws:elasticbeanstalk:application:environment","OptionName":"AURORA_AUTH_MODE","Value":"iam"},
  {"Namespace":"aws:elasticbeanstalk:application:environment","OptionName":"AURORA_HOST","Value":"${AURORA_ENDPOINT}"},
  {"Namespace":"aws:elasticbeanstalk:application:environment","OptionName":"AURORA_PORT","Value":"5432"},
  {"Namespace":"aws:elasticbeanstalk:application:environment","OptionName":"AURORA_DB","Value":"${DB_NAME}"},
  {"Namespace":"aws:elasticbeanstalk:application:environment","OptionName":"AURORA_USER","Value":"${DB_USER}"},
  {"Namespace":"aws:elasticbeanstalk:application:environment","OptionName":"AURORA_SSLMODE","Value":"require"}
]
EOF
)

ENV_STATUS=$(aws elasticbeanstalk describe-environments --region "${REGION}" \
  --application-name "${APP_NAME}" --environment-names "${ENV_NAME}" --no-include-deleted \
  --query "Environments[0].Status" --output text 2>/dev/null || echo "None")

if [[ "${ENV_STATUS}" == "None" || "${ENV_STATUS}" == "Terminated" ]]; then
  echo "Creating Elastic Beanstalk environment ${ENV_NAME}..."
  aws elasticbeanstalk create-environment --region "${REGION}" \
    --application-name "${APP_NAME}" \
    --environment-name "${ENV_NAME}" \
    --version-label "${VERSION_LABEL}" \
    --solution-stack-name "${SOLUTION_STACK}" \
    --option-settings "${OPTION_SETTINGS}" >/dev/null
else
  echo "Updating existing Elastic Beanstalk environment ${ENV_NAME} to ${VERSION_LABEL}..."
  aws elasticbeanstalk update-environment --region "${REGION}" \
    --environment-name "${ENV_NAME}" \
    --version-label "${VERSION_LABEL}" \
    --option-settings "${OPTION_SETTINGS}" >/dev/null
fi

echo "Waiting for Elastic Beanstalk environment to reach Ready state..."
aws elasticbeanstalk wait environment-updated --region "${REGION}" \
  --application-name "${APP_NAME}" --environment-names "${ENV_NAME}"

CNAME=$(aws elasticbeanstalk describe-environments --region "${REGION}" \
  --application-name "${APP_NAME}" --environment-names "${ENV_NAME}" \
  --query "Environments[0].CNAME" --output text)

echo ""
echo "=================================================================="
echo "Deployment complete!"
echo "Live URL:        http://${CNAME}"
echo "Swagger Docs:    http://${CNAME}/docs"
echo "Health Endpoint: http://${CNAME}/api/v1/health"
echo "Aurora Cluster:  ${CLUSTER_ID} (${AURORA_ENDPOINT})"
echo "=================================================================="
curl -sS "http://${CNAME}/api/v1/health" | python3 -m json.tool || true
