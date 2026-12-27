#!/usr/bin/env bash
# Deploy ServerPulse Cloud to AWS Elastic Beanstalk (PaaS) + Amazon Aurora PostgreSQL (Serverless v2)
set -euo pipefail

REGION="${AWS_REGION:-ap-southeast-2}"
APP_NAME="serverpulse-cloud"
ENV_NAME="serverpulse-prod-env"
CLUSTER_ID="serverpulse-aurora-cluster"
INSTANCE_ID="serverpulse-aurora-writer"
DB_NAME="serverpulse"
DB_USER="spadmin"
SG_AURORA_NAME="serverpulse-aurora-sg"
SG_EB_NAME="serverpulse-eb-sg"
SECRETS_FILE=".deploy-secrets.env"

echo "=== 1. Verifying AWS CLI identity in region ${REGION} ==="
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
echo "Authenticated AWS Account: ${ACCOUNT_ID}"

# Persist generated database password locally (gitignored) for idempotent reruns
if [[ -f "${SECRETS_FILE}" ]]; then
  source "${SECRETS_FILE}"
else
  DB_PASSWORD=$(openssl rand -base64 24 | tr -dc 'A-Za-z0-9' | head -c 20)
  cat > "${SECRETS_FILE}" <<EOF
DB_PASSWORD=${DB_PASSWORD}
EOF
  chmod 600 "${SECRETS_FILE}"
  echo "Generated Aurora master password in ${SECRETS_FILE} (gitignored)"
fi

echo "=== 2. Resolving Default VPC and Subnets ==="
VPC_ID=$(aws ec2 describe-vpcs --region "${REGION}" --filters Name=isDefault,Values=true --query "Vpcs[0].VpcId" --output text)
SUBNET_IDS=$(aws ec2 describe-subnets --region "${REGION}" --filters Name=vpc-id,Values="${VPC_ID}" --query "Subnets[].SubnetId" --output text)
echo "VPC: ${VPC_ID}"

ensure_sg() {
  local sg_name="$1"
  local sg_desc="$2"
  local sg_id
  sg_id=$(aws ec2 describe-security-groups --region "${REGION}" \
    --filters Name=vpc-id,Values="${VPC_ID}" Name=group-name,Values="${sg_name}" \
    --query "SecurityGroups[0].GroupId" --output text 2>/dev/null || true)
  if [[ -z "${sg_id}" || "${sg_id}" == "None" ]]; then
    sg_id=$(aws ec2 create-security-group --region "${REGION}" \
      --group-name "${sg_name}" --description "${sg_desc}" --vpc-id "${VPC_ID}" \
      --query GroupId --output text)
  fi
  echo "${sg_id}"
}

echo "=== 3. Configuring VPC Security Groups (Least Privilege for Port 5432) ==="
EB_SG_ID=$(ensure_sg "${SG_EB_NAME}" "ServerPulse Elastic Beanstalk EC2 Security Group")
AURORA_SG_ID=$(ensure_sg "${SG_AURORA_NAME}" "ServerPulse Amazon Aurora PostgreSQL Security Group")
aws ec2 authorize-security-group-ingress --region "${REGION}" \
  --group-id "${AURORA_SG_ID}" --protocol tcp --port 5432 --source-group "${EB_SG_ID}" 2>/dev/null || true
echo "EB SG: ${EB_SG_ID} -> Aurora SG: ${AURORA_SG_ID} (TCP 5432)"

echo "=== 4. Provisioning Amazon Aurora PostgreSQL Serverless v2 Cluster ==="
if ! aws rds describe-db-clusters --region "${REGION}" --db-cluster-identifier "${CLUSTER_ID}" >/dev/null 2>&1; then
  # Pick latest standard Aurora PostgreSQL 16 engine supporting Serverless v2 auto-pause (min 0 ACU)
  ENGINE_VERSION=$(aws rds describe-db-engine-versions --region "${REGION}" \
    --engine aurora-postgresql \
    --query "DBEngineVersions[?starts_with(EngineVersion, '16.') && !contains(EngineVersion, 'limitless')].EngineVersion | [-1]" \
    --output text)
  echo "Creating Aurora PostgreSQL cluster (${ENGINE_VERSION}, Serverless v2 0.0-2.0 ACU)..."
  aws rds create-db-cluster --region "${REGION}" \
    --db-cluster-identifier "${CLUSTER_ID}" \
    --engine aurora-postgresql \
    --engine-version "${ENGINE_VERSION}" \
    --master-username "${DB_USER}" \
    --master-user-password "${DB_PASSWORD}" \
    --database-name "${DB_NAME}" \
    --vpc-security-group-ids "${AURORA_SG_ID}" \
    --serverless-v2-scaling-configuration MinCapacity=0,MaxCapacity=2,SecondsUntilAutoPause=300 \
    --storage-encrypted \
    --no-deletion-protection >/dev/null
else
  echo "Aurora cluster ${CLUSTER_ID} already exists."
fi

if ! aws rds describe-db-instances --region "${REGION}" --db-instance-identifier "${INSTANCE_ID}" >/dev/null 2>&1; then
  echo "Creating Aurora Serverless v2 writer instance ${INSTANCE_ID}..."
  aws rds create-db-instance --region "${REGION}" \
    --db-instance-identifier "${INSTANCE_ID}" \
    --db-cluster-identifier "${CLUSTER_ID}" \
    --engine aurora-postgresql \
    --db-instance-class db.serverless >/dev/null
fi

echo "Waiting for Aurora writer instance to become available (this can take 5-10 minutes on first creation)..."
aws rds wait db-instance-available --region "${REGION}" --db-instance-identifier "${INSTANCE_ID}"
AURORA_ENDPOINT=$(aws rds describe-db-clusters --region "${REGION}" \
  --db-cluster-identifier "${CLUSTER_ID}" --query "DBClusters[0].Endpoint" --output text)
echo "Aurora Writer Endpoint: ${AURORA_ENDPOINT}"

echo "=== 5. Ensuring Elastic Beanstalk IAM Roles ==="
if ! aws iam get-role --role-name aws-elasticbeanstalk-ec2-role >/dev/null 2>&1; then
  aws iam create-role --role-name aws-elasticbeanstalk-ec2-role \
    --assume-role-policy-document '{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Principal":{"Service":"ec2.amazonaws.com"},"Action":"sts:AssumeRole"}]}' >/dev/null
  aws iam attach-role-policy --role-name aws-elasticbeanstalk-ec2-role \
    --policy-arn arn:aws:iam::aws:policy/AWSElasticBeanstalkWebTier
  aws iam create-instance-profile --instance-profile-name aws-elasticbeanstalk-ec2-role >/dev/null || true
  aws iam add-role-to-instance-profile --instance-profile-name aws-elasticbeanstalk-ec2-role --role-name aws-elasticbeanstalk-ec2-role || true
  sleep 10
fi

if ! aws iam get-role --role-name aws-elasticbeanstalk-service-role >/dev/null 2>&1; then
  aws iam create-role --role-name aws-elasticbeanstalk-service-role \
    --assume-role-policy-document '{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Principal":{"Service":"elasticbeanstalk.amazonaws.com"},"Action":"sts:AssumeRole"}]}' >/dev/null
  aws iam attach-role-policy --role-name aws-elasticbeanstalk-service-role \
    --policy-arn arn:aws:iam::aws:policy/service-role/AWSElasticBeanstalkEnhancedHealth
  aws iam attach-role-policy --role-name aws-elasticbeanstalk-service-role \
    --policy-arn arn:aws:iam::aws:policy/service-role/AWSElasticBeanstalkManagedUpdatesCustomerRolePolicy
fi

echo "=== 6. Packaging Application Bundle and Uploading to S3 ==="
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

echo "=== 7. Deploying to AWS Elastic Beanstalk (Python 3.12 on Amazon Linux 2023) ==="
aws elasticbeanstalk create-application --region "${REGION}" --application-name "${APP_NAME}" \
  --description "ServerPulse Cloud — Server Fleet Monitoring & SLA Service" >/dev/null 2>&1 || true

aws elasticbeanstalk create-application-version --region "${REGION}" \
  --application-name "${APP_NAME}" \
  --version-label "${VERSION_LABEL}" \
  --source-bundle S3Bucket="${S3_BUCKET}",S3Key="${APP_NAME}/${VERSION_LABEL}.zip" >/dev/null

SOLUTION_STACK=$(aws elasticbeanstalk list-available-solution-stacks --region "${REGION}" \
  --query "SolutionStacks[?contains(@, 'Python 3.12 running on 64bit Amazon Linux 2023')] | [0]" --output text)
echo "Solution Stack: ${SOLUTION_STACK}"

OPTION_SETTINGS=$(cat <<EOF
[
  {"Namespace":"aws:autoscaling:launchconfiguration","OptionName":"IamInstanceProfile","Value":"aws-elasticbeanstalk-ec2-role"},
  {"Namespace":"aws:autoscaling:launchconfiguration","OptionName":"InstanceType","Value":"t3.micro"},
  {"Namespace":"aws:autoscaling:launchconfiguration","OptionName":"SecurityGroups","Value":"${EB_SG_ID}"},
  {"Namespace":"aws:elasticbeanstalk:environment","OptionName":"EnvironmentType","Value":"SingleInstance"},
  {"Namespace":"aws:elasticbeanstalk:environment","OptionName":"ServiceRole","Value":"aws-elasticbeanstalk-service-role"},
  {"Namespace":"aws:elasticbeanstalk:healthreporting:system","OptionName":"SystemType","Value":"enhanced"},
  {"Namespace":"aws:elasticbeanstalk:application:environment","OptionName":"ENVIRONMENT","Value":"production"},
  {"Namespace":"aws:elasticbeanstalk:application:environment","OptionName":"AURORA_HOST","Value":"${AURORA_ENDPOINT}"},
  {"Namespace":"aws:elasticbeanstalk:application:environment","OptionName":"AURORA_PORT","Value":"5432"},
  {"Namespace":"aws:elasticbeanstalk:application:environment","OptionName":"AURORA_DB","Value":"${DB_NAME}"},
  {"Namespace":"aws:elasticbeanstalk:application:environment","OptionName":"AURORA_USER","Value":"${DB_USER}"},
  {"Namespace":"aws:elasticbeanstalk:application:environment","OptionName":"AURORA_PASSWORD","Value":"${DB_PASSWORD}"},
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
echo "Live URL:       http://${CNAME}"
echo "Swagger Docs:   http://${CNAME}/docs"
echo "Health Endpoint: http://${CNAME}/api/v1/health"
echo "Aurora Cluster: ${CLUSTER_ID} (${AURORA_ENDPOINT})"
echo "=================================================================="
curl -sS "http://${CNAME}/api/v1/health" | python3 -m json.tool || true
