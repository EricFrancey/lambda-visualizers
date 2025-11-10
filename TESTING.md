# Local Testing Guide

You can test the music visualizer locally before deploying to AWS Lambda. This guide shows you how.

## Prerequisites

1. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Have an MP3 file ready for testing (under 25MB)

## Method 1: Command Line Testing

Test the Lambda function directly with a local MP3 file:

```bash
python test_local.py path/to/your/audio.mp3
```

This will:
- Process the audio file
- Generate a visualizer video
- Save it as `test_output.mp4` in the current directory

**Example:**
```bash
python test_local.py my_song.mp3
```

## Method 2: Full Web Interface Testing

Run a local web server to test the complete application with the HTML interface:

```bash
python test_local_server.py
```

Then open your browser and navigate to:
```
http://localhost:8001
```

**Note:** The default port is 8001 to avoid conflicts with other projects. If port 8001 is also in use, you can specify a different port.

The server will:
- Serve the HTML interface
- Handle file uploads
- Process audio files locally
- Return the video for download

### Custom Port

You can specify a custom port:
```bash
python test_local_server.py 8080
```

Then access it at `http://localhost:8080`

## What Gets Tested

- ✅ MP3 file validation
- ✅ File size checking (25MB limit)
- ✅ Audio processing with librosa
- ✅ Video generation with matplotlib and imageio
- ✅ Base64 encoding/decoding
- ✅ Error handling

## Troubleshooting

### Missing Dependencies

If you get import errors, install missing packages:
```bash
pip install boto3 numpy scipy librosa matplotlib Pillow imageio imageio-ffmpeg
```

### FFmpeg Not Found

`imageio-ffmpeg` should handle FFmpeg automatically, but if you get errors:
- On Windows: FFmpeg should be bundled with imageio-ffmpeg
- On Linux/Mac: You may need to install FFmpeg system-wide:
  ```bash
  # Ubuntu/Debian
  sudo apt-get install ffmpeg
  
  # macOS
  brew install ffmpeg
  ```

### Large File Processing

If processing takes a long time or uses too much memory:
- The script limits audio to 30 seconds
- Consider using shorter test files
- Processing time depends on your CPU

### Video Codec Issues

If video generation fails:
- Ensure `imageio-ffmpeg` is installed
- Check that FFmpeg is available
- Try updating imageio: `pip install --upgrade imageio imageio-ffmpeg`

### Port Conflicts and Service Workers

If you see a different project when accessing the local server (especially if it's a PWA with service workers):

1. **Port Conflict:** The default port is 8001, but if you need a different port:
   ```bash
   python test_local_server.py 9000
   ```

2. **Service Worker Cache:** If an old PWA project is still showing up even after stopping the server:
   - **Chrome/Edge:** 
     - Open DevTools (F12)
     - Go to Application tab → Service Workers
     - Click "Unregister" for any registered workers
     - Go to Application tab → Storage → Clear site data
   - **Firefox:**
     - Open DevTools (F12)
     - Go to Application tab → Service Workers
     - Click "Unregister" for any registered workers
     - Go to Storage tab → Clear All
   - **Safari:**
     - Safari → Preferences → Advanced → Show Develop menu
     - Develop → Empty Caches
   
3. **Hard Refresh:** After clearing cache, do a hard refresh:
   - Windows/Linux: `Ctrl + Shift + R` or `Ctrl + F5`
   - Mac: `Cmd + Shift + R`

4. **Incognito/Private Window:** Test in a fresh incognito/private window to avoid cached service workers

## Differences from Lambda

When testing locally:
- No S3 integration (files are processed directly)
- No Lambda timeout limits
- Uses your local system resources
- Video is saved locally instead of S3

The core processing logic is identical, so if it works locally, it should work on Lambda (assuming package size limits are met).

