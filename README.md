# Music Visualizer on AWS Lambda

A serverless music visualizer that generates low-quality, short MP4 videos from uploaded MP3 files.

## Quick Start - Local Testing

Before deploying to AWS, you can test the visualizer locally:

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Test with command line:**
   ```bash
   python test_local.py your_audio.mp3
   ```

3. **Test with web interface:**
   ```bash
   python test_local_server.py
   ```
   Then open `http://localhost:8001` in your browser.
   
   **Note:** Default port is 8001 to avoid conflicts. Use `python test_local_server.py <port>` to specify a different port.

See [TESTING.md](TESTING.md) for detailed local testing instructions.

## Features

- Upload MP3 files (max 25MB) via web interface
- Automatic audio file cleanup after processing
- Low-quality, optimized video output to minimize Lambda resources
- S3-hosted frontend with drag-and-drop support

## Architecture

- **Frontend**: HTML/JavaScript page hosted on S3
- **Backend**: Python Lambda function for audio processing and video generation
- **Storage**: S3 buckets for file uploads and video outputs

## Setup Instructions

### 1. Create S3 Buckets

Create two S3 buckets:
- One for hosting the static website (HTML file)
- One for storing output videos (optional, can return base64)

```bash
aws s3 mb s3://your-music-visualizer-bucket
aws s3 mb s3://your-output-bucket
```

### 2. Upload HTML to S3

```bash
aws s3 cp index.html s3://your-music-visualizer-bucket/index.html
aws s3 website s3://your-music-visualizer-bucket --index-document index.html
```

### 3. Create Lambda Function

1. Package the Lambda function:
   ```bash
   pip install -r requirements.txt -t .
   zip -r lambda-deployment.zip . -x "*.git*" "*.md" "*.zip"
   ```

2. Create Lambda function via AWS Console or CLI:
   ```bash
   aws lambda create-function \
     --function-name music-visualizer \
     --runtime python3.11 \
     --role arn:aws:iam::YOUR_ACCOUNT:role/lambda-execution-role \
     --handler lambda_function.lambda_handler \
     --zip-file fileb://lambda-deployment.zip \
     --timeout 300 \
     --memory-size 3008
   ```

3. Set environment variable (optional):
   ```bash
   aws lambda update-function-configuration \
     --function-name music-visualizer \
     --environment Variables="{OUTPUT_BUCKET=your-output-bucket}"
   ```

### 4. Create API Gateway

1. Create a new REST API in API Gateway
2. Create a POST method pointing to your Lambda function
3. Enable CORS for the endpoint
4. Deploy the API
5. Update `LAMBDA_ENDPOINT` in `index.html` with your API Gateway URL

### 5. Configure IAM Permissions

Your Lambda execution role needs:
- `s3:GetObject` - to read uploaded files
- `s3:PutObject` - to write output videos
- `s3:DeleteObject` - to delete uploaded files after processing

### 6. Update HTML with API Endpoint

Edit `index.html` and replace `YOUR_API_GATEWAY_ENDPOINT_URL` with your actual API Gateway endpoint.

## Alternative: Direct S3 Upload Flow

For better scalability, you can modify the flow to:
1. Upload directly to S3 from the frontend
2. Pass S3 bucket/key to Lambda
3. Lambda processes and returns video

This approach is recommended for larger files and better resource management.

## Lambda Configuration

- **Runtime**: Python 3.11
- **Memory**: 3008 MB (recommended for audio processing)
- **Timeout**: 300 seconds (5 minutes)
- **Layers**: None required (all dependencies bundled)

## File Limits

- Input: MP3 files only, max 25MB
- Output: Low-quality MP4, typically 1-5MB depending on audio length
- Processing: Limited to 30 seconds of audio

## Cost Optimization

- Low FPS (10 fps) for smaller video files
- Low resolution (640x360)
- Limited audio duration (30 seconds max)
- Automatic cleanup of uploaded files

## Troubleshooting

### Lambda timeout
- Increase timeout or reduce audio processing duration
- Check CloudWatch logs for errors

### Large deployment package
- Consider using Lambda Layers for dependencies
- Remove unnecessary files from deployment

### CORS errors
- Ensure API Gateway has CORS enabled
- Check that Lambda returns proper CORS headers

## License

MIT

