"""
Local test script for the music visualizer.
Simulates the Lambda function environment for testing.
"""
import json
import sys
from lambda_function import lambda_handler

class MockContext:
    """Mock AWS Lambda context object."""
    def __init__(self):
        self.request_id = "test-request-123"
        self.function_name = "music-visualizer"
        self.memory_limit_in_mb = 3008
        self.invoked_function_arn = "arn:aws:lambda:us-east-1:123456789012:function:music-visualizer"

def test_with_file(file_path):
    """
    Test the Lambda function with a local MP3 file.
    
    Args:
        file_path: Path to the MP3 file to test
    """
    print(f"Testing with file: {file_path}")
    
    # Read the audio file
    try:
        with open(file_path, 'rb') as f:
            audio_data = f.read()
    except FileNotFoundError:
        print(f"Error: File '{file_path}' not found.")
        return
    except Exception as e:
        print(f"Error reading file: {e}")
        return
    
    # Check file size
    file_size_mb = len(audio_data) / (1024 * 1024)
    print(f"File size: {file_size_mb:.2f} MB")
    
    if len(audio_data) > 25 * 1024 * 1024:
        print("Warning: File exceeds 25MB limit")
    
    # Encode to base64
    import base64
    audio_base64 = base64.b64encode(audio_data).decode('utf-8')
    
    # Create mock event
    event = {
        'body': json.dumps({
            'audio_data': audio_base64
        })
    }
    
    # Create mock context
    context = MockContext()
    
    # Call Lambda handler
    print("\nProcessing audio file...")
    try:
        result = lambda_handler(event, context)
        
        # Parse response
        if isinstance(result['body'], str):
            response_body = json.loads(result['body'])
        else:
            response_body = result['body']
        
        if result['statusCode'] == 200:
            print("\n✓ Success! Visualizer created.")
            
            # Save video if returned as base64
            if 'video_data' in response_body:
                video_base64 = response_body['video_data']
                video_data = base64.b64decode(video_base64)
                
                output_path = 'test_output.mp4'
                with open(output_path, 'wb') as f:
                    f.write(video_data)
                print(f"✓ Video saved to: {output_path}")
            
            if 'video_url' in response_body:
                print(f"✓ Video URL: {response_body['video_url']}")
        else:
            print(f"\n✗ Error: {response_body.get('error', 'Unknown error')}")
    
    except Exception as e:
        print(f"\n✗ Exception occurred: {e}")
        import traceback
        traceback.print_exc()

def test_with_s3_simulation(bucket, key):
    """
    Test with S3 simulation (requires boto3 and actual S3 access).
    For local testing, you can use a local file path instead.
    """
    print("S3 simulation test - use test_with_file() for local testing")
    # This would require actual S3 setup, so we'll skip it for local testing

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python test_local.py <path_to_mp3_file>")
        print("\nExample:")
        print("  python test_local.py test_audio.mp3")
        sys.exit(1)
    
    file_path = sys.argv[1]
    test_with_file(file_path)

