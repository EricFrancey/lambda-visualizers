"""
Local test server for the HTML frontend.
Allows you to test the full application locally before deploying.
"""
from http.server import HTTPServer, BaseHTTPRequestHandler
import json
import base64
import os
from lambda_function import lambda_handler

class MockContext:
    """Mock AWS Lambda context object."""
    def __init__(self):
        self.request_id = "local-test-123"
        self.function_name = "music-visualizer"
        self.memory_limit_in_mb = 3008
        self.invoked_function_arn = "arn:aws:lambda:us-east-1:123456789012:function:music-visualizer"

class LocalHandler(BaseHTTPRequestHandler):
    """HTTP handler for local testing."""
    
    def do_OPTIONS(self):
        """Handle CORS preflight requests."""
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
    
    def do_GET(self):
        """Serve the HTML file."""
        if self.path == '/' or self.path == '/index.html':
            self.path = '/index.html'
        
        try:
            # Try to serve the file
            if self.path.endswith('.html'):
                with open('index.html', 'rb') as f:
                    content = f.read()
                
                self.send_response(200)
                self.send_header('Content-type', 'text/html')
                self.end_headers()
                self.wfile.write(content)
            else:
                self.send_response(404)
                self.end_headers()
        except FileNotFoundError:
            self.send_response(404)
            self.end_headers()
        except Exception as e:
            self.send_response(500)
            self.end_headers()
            self.wfile.write(f"Error: {e}".encode())
    
    def do_POST(self):
        """Handle POST requests to simulate Lambda function."""
        if self.path == '/process' or self.path == '/':
            try:
                # Read request body
                content_length = int(self.headers['Content-Length'])
                post_data = self.rfile.read(content_length)
                
                # Parse JSON
                event = {
                    'body': post_data.decode('utf-8')
                }
                
                # Create mock context
                context = MockContext()
                
                # Call Lambda handler
                result = lambda_handler(event, context)
                
                # Send response
                self.send_response(result['statusCode'])
                for header, value in result.get('headers', {}).items():
                    self.send_header(header, value)
                self.end_headers()
                self.wfile.write(result['body'].encode('utf-8'))
            
            except Exception as e:
                self.send_response(500)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                error_response = json.dumps({'error': str(e)})
                self.wfile.write(error_response.encode('utf-8'))
        else:
            self.send_response(404)
            self.end_headers()
    
    def log_message(self, format, *args):
        """Override to customize logging."""
        print(f"[{self.address_string()}] {format % args}")

def run_server(port=8001):
    """Run the local test server."""
    server_address = ('', port)
    httpd = HTTPServer(server_address, LocalHandler)
    print(f"\n{'='*60}")
    print(f"Local Music Visualizer Test Server")
    print(f"{'='*60}")
    print(f"Server running at: http://localhost:{port}")
    print(f"Open your browser and navigate to: http://localhost:{port}")
    print(f"\nPress Ctrl+C to stop the server")
    print(f"{'='*60}\n")
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n\nShutting down server...")
        httpd.server_close()
        print("Server stopped.")

if __name__ == "__main__":
    import sys
    
    port = 8001
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except ValueError:
            print(f"Invalid port: {sys.argv[1]}. Using default port 8001.")
    
    run_server(port)

