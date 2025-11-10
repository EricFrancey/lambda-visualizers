import json
import os
import tempfile
import base64

# Audio processing
import numpy as np
import librosa

# Video generation
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend
import matplotlib.pyplot as plt
import imageio
from moviepy.editor import ImageSequenceClip, AudioFileClip

# S3 client (only if boto3 is available)
try:
    import boto3
    s3_client = boto3.client('s3')
    S3_AVAILABLE = True
except ImportError:
    S3_AVAILABLE = False
    s3_client = None

def lambda_handler(event, context):
    """
    AWS Lambda handler for music visualization.
    Expects event with 'audio_data' (base64 encoded) or S3 bucket/key.
    """
    try:
        # Parse input
        if 'body' in event:
            body = json.loads(event['body']) if isinstance(event['body'], str) else event['body']
        else:
            body = event
        
        # Get audio file from S3 or direct upload
        if 's3_bucket' in body and 's3_key' in body:
            if not S3_AVAILABLE:
                return {
                    'statusCode': 500,
                    'body': json.dumps({'error': 'S3 operations not available in local testing mode'})
                }
            # Download from S3
            bucket = body['s3_bucket']
            key = body['s3_key']
            audio_data = download_from_s3(bucket, key)
            # Delete uploaded file after processing
            s3_client.delete_object(Bucket=bucket, Key=key)
        elif 'audio_data' in body:
            # Direct base64 upload
            audio_data = base64.b64decode(body['audio_data'])
        else:
            return {
                'statusCode': 400,
                'body': json.dumps({'error': 'Missing audio_data or s3_bucket/s3_key'})
            }
        
        # Validate file size (25MB limit)
        if len(audio_data) > 25 * 1024 * 1024:
            return {
                'statusCode': 400,
                'body': json.dumps({'error': 'File size exceeds 25MB limit'})
            }
        
        # Create visualizer video
        video_data = create_visualizer(audio_data)
        
        # Upload video to S3 (temporary storage) if available
        output_bucket = os.environ.get('OUTPUT_BUCKET', '')
        if output_bucket and S3_AVAILABLE:
            video_key = f"outputs/{context.request_id}.mp4"
            s3_client.put_object(
                Bucket=output_bucket,
                Key=video_key,
                Body=video_data,
                ContentType='video/mp4'
            )
            # Generate presigned URL (valid for 1 hour)
            video_url = s3_client.generate_presigned_url(
                'get_object',
                Params={'Bucket': output_bucket, 'Key': video_key},
                ExpiresIn=3600
            )
            return {
                'statusCode': 200,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
                },
                'body': json.dumps({
                    'video_url': video_url,
                    'message': 'Visualization created successfully'
                })
            }
        else:
            # Return video as base64 (for local testing or when S3 not configured)
            video_base64 = base64.b64encode(video_data).decode('utf-8')
            return {
                'statusCode': 200,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
                },
                'body': json.dumps({
                    'video_data': video_base64,
                    'message': 'Visualization created successfully'
                })
            }
    
    except Exception as e:
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({'error': str(e)})
        }

def download_from_s3(bucket, key):
    """Download file from S3."""
    if not S3_AVAILABLE:
        raise Exception('S3 operations not available')
    response = s3_client.get_object(Bucket=bucket, Key=key)
    return response['Body'].read()

def draw_unified_visualizer(ax, center_x, center_y, max_radius, 
                           sub_bass_norm, bass_norm, mid_norm, treble_norm, frame_num):
    """
    Draw a unified visualizer combining all four frequency bands into one cohesive design.
    
    Args:
        ax: Matplotlib axes
        center_x, center_y: Center coordinates
        max_radius: Maximum radius for the visualizer
        sub_bass_norm, bass_norm, mid_norm, treble_norm: Normalized magnitudes (0-1)
        frame_num: Frame number for animation
    """
    # Color scheme for each band
    sub_bass_color = '#ff3300'  # Red
    bass_color = '#ffaa00'       # Orange
    mid_color = '#00aaff'        # Cyan
    treble_color = '#ff00ff'     # Magenta
    
    # Draw four concentric rings, each representing a frequency band
    # Inner to outer: Sub-bass, Bass, Mid, Treble
    
    # SUB-BASS (innermost ring)
    sub_bass_radius = 20 + sub_bass_norm * 60
    sub_bass_ring = plt.Circle((center_x, center_y), sub_bass_radius,
                               fill=False, edgecolor=sub_bass_color,
                               linewidth=4 + sub_bass_norm * 4,
                               alpha=0.7 + sub_bass_norm * 0.3, zorder=5)
    ax.add_patch(sub_bass_ring)
    # Fill for sub-bass
    sub_bass_fill = plt.Circle((center_x, center_y), sub_bass_radius,
                              facecolor=sub_bass_color,
                              alpha=0.2 + sub_bass_norm * 0.3, zorder=4)
    ax.add_patch(sub_bass_fill)
    
    # BASS (second ring)
    bass_radius = 80 + bass_norm * 50
    bass_ring = plt.Circle((center_x, center_y), bass_radius,
                          fill=False, edgecolor=bass_color,
                          linewidth=4 + bass_norm * 4,
                          alpha=0.7 + bass_norm * 0.3, zorder=7)
    ax.add_patch(bass_ring)
    # Fill for bass
    bass_fill = plt.Circle((center_x, center_y), bass_radius,
                          facecolor=bass_color,
                          alpha=0.15 + bass_norm * 0.25, zorder=6)
    ax.add_patch(bass_fill)
    
    # MID (third ring)
    mid_radius = 140 + mid_norm * 50
    mid_ring = plt.Circle((center_x, center_y), mid_radius,
                         fill=False, edgecolor=mid_color,
                         linewidth=4 + mid_norm * 4,
                         alpha=0.7 + mid_norm * 0.3, zorder=9)
    ax.add_patch(mid_ring)
    # Fill for mid
    mid_fill = plt.Circle((center_x, center_y), mid_radius,
                         facecolor=mid_color,
                         alpha=0.15 + mid_norm * 0.25, zorder=8)
    ax.add_patch(mid_fill)
    
    # TREBLE (outermost ring)
    treble_radius = 200 + treble_norm * 50
    treble_ring = plt.Circle((center_x, center_y), treble_radius,
                            fill=False, edgecolor=treble_color,
                            linewidth=4 + treble_norm * 4,
                            alpha=0.7 + treble_norm * 0.3, zorder=11)
    ax.add_patch(treble_ring)
    # Fill for treble
    treble_fill = plt.Circle((center_x, center_y), treble_radius,
                            facecolor=treble_color,
                            alpha=0.15 + treble_norm * 0.25, zorder=10)
    ax.add_patch(treble_fill)
    
    # Draw radial bars for each frequency band (like a spectrum analyzer)
    n_bars_per_band = 16
    total_bars = n_bars_per_band * 4
    
    for bar_idx in range(total_bars):
        angle = (bar_idx / total_bars) * 2 * np.pi
        cos_a = np.cos(angle)
        sin_a = np.sin(angle)
        
        # Determine which band this bar belongs to
        if bar_idx < n_bars_per_band:
            # Sub-bass bars
            mag = sub_bass_norm
            color = sub_bass_color
            inner_r = 20
            outer_r = 20 + mag * 60
        elif bar_idx < n_bars_per_band * 2:
            # Bass bars
            mag = bass_norm
            color = bass_color
            inner_r = 80
            outer_r = 80 + mag * 50
        elif bar_idx < n_bars_per_band * 3:
            # Mid bars
            mag = mid_norm
            color = mid_color
            inner_r = 140
            outer_r = 140 + mag * 50
        else:
            # Treble bars
            mag = treble_norm
            color = treble_color
            inner_r = 200
            outer_r = 200 + mag * 50
        
        # Add wave animation
        wave_offset = np.sin(frame_num * 0.3 + bar_idx * 0.4) * mag * 10
        outer_r += wave_offset
        
        # Draw bar
        x1 = center_x + inner_r * cos_a
        y1 = center_y + inner_r * sin_a
        x2 = center_x + outer_r * cos_a
        y2 = center_y + outer_r * sin_a
        
        ax.plot([x1, x2], [y1, y2], color=color, linewidth=2 + mag * 3,
               alpha=0.6 + mag * 0.4, zorder=12)
        
        # Add glow for high magnitude
        if mag > 0.6:
            ax.plot([x1, x2], [y1, y2], color=color, linewidth=4 + mag * 4,
                   alpha=0.2, zorder=11)
    
    # Draw central core that pulses with overall energy
    overall_energy = (sub_bass_norm + bass_norm + mid_norm + treble_norm) / 4
    core_radius = 8 + overall_energy * 12
    core = plt.Circle((center_x, center_y), core_radius,
                     facecolor='white', edgecolor='#ffffff',
                     linewidth=2, alpha=0.9, zorder=15)
    ax.add_patch(core)
    
    # Outer glow for core
    glow_radius = core_radius + 5 + overall_energy * 10
    glow = plt.Circle((center_x, center_y), glow_radius,
                     facecolor='white', alpha=0.3 + overall_energy * 0.2, zorder=14)
    ax.add_patch(glow)

def create_visualizer(audio_data):
    """
    Create a low-quality, short music visualizer video from audio data.
    Unified circular visualizer combining all four frequency bands into one cohesive design.
    """
    # Save audio to temporary file
    with tempfile.NamedTemporaryFile(suffix='.mp3', delete=False) as tmp_audio:
        tmp_audio.write(audio_data)
        tmp_audio_path = tmp_audio.name
    
    try:
        # Load audio file
        y, sr = librosa.load(tmp_audio_path, sr=22050, duration=30)  # Limit to 30 seconds, lower sample rate
        
        # Calculate duration and limit to 30 seconds max
        duration = min(len(y) / sr, 30)
        y = y[:int(duration * sr)]
        
        # Calculate spectrogram
        hop_length = 512
        n_fft = 2048
        D = librosa.stft(y, hop_length=hop_length, n_fft=n_fft)
        magnitude = np.abs(D)
        
        # Get frequency bins
        frequencies = librosa.fft_frequencies(sr=sr, n_fft=n_fft)
        
        # Define four frequency bands
        # Sub-bass: 20-60 Hz, Bass: 60-250 Hz, Mid: 250-4000 Hz, Treble: 4000-20000 Hz
        sub_bass_end = np.argmax(frequencies >= 60) if np.any(frequencies >= 60) else len(frequencies) // 4
        bass_end = np.argmax(frequencies >= 250) if np.any(frequencies >= 250) else len(frequencies) // 2
        mid_end = np.argmax(frequencies >= 4000) if np.any(frequencies >= 4000) else len(frequencies) * 3 // 4
        
        # Calculate frame rate (lower for smaller file)
        fps = 10  # Low FPS for smaller file size
        n_frames = int(duration * fps)
        
        # Create frames
        frames = []
        frame_width = 640
        frame_height = 360  # Low resolution
        
        # Pre-calculate max magnitudes for each frequency band independently
        # This ensures each section scales properly based on its own range
        sub_bass_max = np.max([np.mean(magnitude[:sub_bass_end, t]) if sub_bass_end > 0 else 0 
                               for t in range(magnitude.shape[1])])
        bass_max = np.max([np.mean(magnitude[sub_bass_end:bass_end, t]) if bass_end > sub_bass_end else 0 
                           for t in range(magnitude.shape[1])])
        mid_max = np.max([np.mean(magnitude[bass_end:mid_end, t]) if mid_end > bass_end else 0 
                         for t in range(magnitude.shape[1])])
        treble_max = np.max([np.mean(magnitude[mid_end:, t]) if len(magnitude) > mid_end else 0 
                            for t in range(magnitude.shape[1])])
        
        for i in range(n_frames):
            # Get time index
            time_idx = int((i / n_frames) * magnitude.shape[1])
            if time_idx >= magnitude.shape[1]:
                time_idx = magnitude.shape[1] - 1
            
            # Get magnitude at this time
            mag_slice = magnitude[:, time_idx]
            
            # Calculate average magnitude for each frequency band
            sub_bass_mag = np.mean(mag_slice[:sub_bass_end]) if sub_bass_end > 0 else 0
            bass_mag = np.mean(mag_slice[sub_bass_end:bass_end]) if bass_end > sub_bass_end else 0
            mid_mag = np.mean(mag_slice[bass_end:mid_end]) if mid_end > bass_end else 0
            treble_mag = np.mean(mag_slice[mid_end:]) if len(mag_slice) > mid_end else 0
            
            # Normalize each section independently based on its own maximum
            # This ensures all sections are equally visible and responsive
            sub_bass_norm = sub_bass_mag / (sub_bass_max + 1e-10)
            bass_norm = bass_mag / (bass_max + 1e-10)
            mid_norm = mid_mag / (mid_max + 1e-10)
            treble_norm = treble_mag / (treble_max + 1e-10)
            
            # Apply a boost to mid and treble for better visibility (optional enhancement)
            # This helps compensate for the natural lower amplitude of higher frequencies
            mid_norm = min(1.0, mid_norm * 1.5)  # Boost mid by 50%
            treble_norm = min(1.0, treble_norm * 2.0)  # Boost treble by 100%
            
            # Create figure
            fig, ax = plt.subplots(figsize=(6.4, 3.6), dpi=100)
            ax.set_facecolor('#000000')  # Black background
            fig.patch.set_facecolor('#000000')
            ax.set_xlim(0, frame_width)
            ax.set_ylim(0, frame_height)
            ax.axis('off')
            
            # Draw unified visualizer in the center
            center_x = frame_width / 2
            center_y = frame_height / 2
            max_radius = min(frame_width, frame_height) / 2 - 20
            
            draw_unified_visualizer(ax, center_x, center_y, max_radius,
                                  sub_bass_norm, bass_norm, mid_norm, treble_norm, i)
            
            # Convert to image
            fig.canvas.draw()
            buf = np.frombuffer(fig.canvas.tostring_rgb(), dtype=np.uint8)
            buf = buf.reshape(fig.canvas.get_width_height()[::-1] + (3,))
            frames.append(buf)
            
            plt.close(fig)
        
        # Create video with audio track
        output_path = tempfile.mktemp(suffix='.mp4')
        try:
            # Create video clip directly from frames
            video_clip = ImageSequenceClip(frames, fps=fps)
            
            # Load audio and trim to match video duration (first 30 seconds)
            audio_clip = AudioFileClip(tmp_audio_path)
            audio_clip = audio_clip.subclip(0, min(duration, audio_clip.duration))
            
            # Set audio to video
            final_clip = video_clip.set_audio(audio_clip)
            
            # Write final video with audio
            final_clip.write_videofile(
                output_path, 
                codec='libx264',
                audio_codec='aac',
                bitrate='500k',  # Low bitrate for smaller file
                fps=fps,
                logger=None  # Suppress verbose output
            )
            
            # Cleanup clips
            video_clip.close()
            audio_clip.close()
            final_clip.close()
        except Exception as e:
            # If moviepy fails, fall back to imageio without audio
            import warnings
            warnings.warn(f"Failed to add audio with moviepy: {e}. Creating video without audio.")
            imageio.mimwrite(
                output_path,
                frames,
                fps=fps,
                codec='libx264',
                quality=3,
                pixelformat='yuv420p'
            )
        
        # Read video file
        with open(output_path, 'rb') as f:
            video_data = f.read()
        
        # Cleanup
        os.unlink(output_path)
        return video_data
    
    finally:
        # Cleanup audio file
        if os.path.exists(tmp_audio_path):
            os.unlink(tmp_audio_path)

