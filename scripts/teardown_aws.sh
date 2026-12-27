#!/usr/bin/env bash
# Clean teardown of ServerPulse Cloud AWS resources (run AFTER submission confirmation)
set -euo pipefail

REGION="${AWS_REGION:-ap-southeast-2}"
APP_NAME="serverpulse-cloud"
ENV_NAME="serverpulse-prod-env"
CLUSTER_ID="serverpulse-aurora-cluster"
INSTANCE_ID="${CLUSTER_ID}-instance-1"

echo "=== 1. Terminating Elastic Beanstalk environment ${ENV_NAME} ==="
aws elasticbeanstalk terminate-environment --region "${REGION}" --environment-name "${ENV_NAME}" || true
aws elasticbeanstalk wait environment-terminated --region "${REGION}" --environment-names "${ENV_NAME}" || true
aws elasticbeanstalk delete-application --region "${REGION}" --application-name "${APP_NAME}" --terminate-env-by-force || true

echo "=== 2. Deleting Amazon Aurora PostgreSQL Serverless v2 writer and cluster ==="
aws rds delete-db-instance --region "${REGION}" --db-instance-identifier "${INSTANCE_ID}" --skip-final-snapshot || true
aws rds wait db-instance-deleted --region "${REGION}" --db-instance-identifier "${INSTANCE_ID}" || true
aws rds delete-db-cluster --region "${REGION}" --db-cluster-identifier "${CLUSTER_ID}" --skip-final-snapshot || true

echo "=== 3. Removing inline Aurora IAM policy from EC2 role ==="
aws iam delete-role-policy --role-name aws-elasticbeanstalk-ec2-role --policy-name ServerPulseAuroraIAMAuth || true

echo "Teardown initiated cleanly. Verify zero remaining instances in AWS RDS and Elastic Beanstalk consoles."
