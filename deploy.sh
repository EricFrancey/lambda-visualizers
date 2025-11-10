#!/bin/bash

# Music Visualizer Lambda Deployment Script

echo "Packaging Lambda function..."

# Clean previous builds
rm -rf package lambda-deployment.zip

# Create package directory
mkdir -p package

# Install dependencies
pip install -r requirements.txt -t package/

# Copy Lambda function
cp lambda_function.py package/

# Create deployment package
cd package
zip -r ../lambda-deployment.zip .
cd ..

echo "Deployment package created: lambda-deployment.zip"
echo ""
echo "Next steps:"
echo "1. Upload lambda-deployment.zip to AWS Lambda"
echo "2. Set handler to: lambda_function.lambda_handler"
echo "3. Configure API Gateway endpoint"
echo "4. Update index.html with API Gateway URL"

