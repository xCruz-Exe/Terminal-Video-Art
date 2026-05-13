import cv2
import os
import time
import sys
import numpy as np
import shutil
from colorama import init, Fore, Back, Style

# Initialize colorama
init()

def get_color_escape(r, g, b, background=False):
    """Returns ANSI escape code for 24-bit color with error handling."""
    code = 48 if background else 38
    return f"\033[{code};2;{r};{g};{b}m"

def convert_frame_to_ultra_res(frame, width):
    """
    Highly optimized frame to half-block conversion.
    Shows the full frame with maximum detail.
    """
    height, original_width = frame.shape[:2]
    aspect_ratio = height / original_width
    
    # Each char cell is 2 vertical pixels
    new_height_pixels = int(width * aspect_ratio)
    if new_height_pixels % 2 != 0:
        new_height_pixels += 1
        
    # Using INTER_AREA for better downscaling quality
    resized_color = cv2.resize(frame, (width, new_height_pixels), interpolation=cv2.INTER_AREA)
    
    # Enhance brightness and contrast for terminal visibility
    resized_color = cv2.convertScaleAbs(resized_color, alpha=1.1, beta=15)
    
    output = []
    last_bg = None
    last_fg = None
    HALF_BLOCK = "▄"
    
    for y in range(0, new_height_pixels, 2):
        line = ""
        for x in range(width):
            b1, g1, r1 = resized_color[y, x]
            b2, g2, r2 = resized_color[y+1, x]
            
            bg_color = (r1, g1, b1)
            fg_color = (r2, g2, b2)
            
            if bg_color != last_bg:
                line += get_color_escape(r1, g1, b1, background=True)
                last_bg = bg_color
            
            if fg_color != last_fg:
                line += get_color_escape(r2, g2, b2, background=False)
                last_fg = fg_color
                
            line += HALF_BLOCK
            
        line += Style.RESET_ALL + "\n"
        
        # Add horizontal centering padding
        columns, _ = shutil.get_terminal_size()
        padding = " " * max(0, (columns - width) // 2)
        output.append(padding + line)
        
        last_bg = None
        last_fg = None
    
    return "".join(output)

def play_video_auto(video_path):
    """Main function to display video with auto-resizing."""
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(f"Error: Could not open video file {video_path}")
        return

    # Cap FPS for terminal stability
    fps = 20
    frame_duration = 1.0 / fps

    # Hide cursor
    sys.stdout.write("\033[?25l")
    sys.stdout.flush()

    os.system('cls' if os.name == 'nt' else 'clear') 

    frame_count = 0
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    start_play_time = time.time()
    
    try:
        while True:
            # Dynamic terminal size detection
            columns, lines = shutil.get_terminal_size()
            target_width = columns
            target_height_chars = lines - 2
            
            # Calculate optimal width to fit the screen without scrolling
            h, w = (int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)), int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)))
            aspect_ratio = h / w
            
            # Width that would fit the available height
            max_w_by_h = int((target_height_chars * 2) / aspect_ratio)
            final_width = min(target_width, max_w_by_h)
            
            # Ensure width is reasonable
            if final_width < 10: final_width = 10

            # Calculate what the current frame should be based on elapsed time
            elapsed_play_time = time.time() - start_play_time
            target_frame = int(elapsed_play_time * fps)
            
            # Skip frames to catch up to real-time
            while frame_count < target_frame:
                ret = cap.grab() # grab() is faster than read() for skipping
                if not ret: break
                frame_count += 1
                
            ret, frame = cap.read()
            if not ret: break
            frame_count += 1
                
            ultra_frame = convert_frame_to_ultra_res(frame, final_width)
            
            # Use ANSI home cursor for smoother updates
            sys.stdout.write("\033[H" + ultra_frame)
            status_line = f"{Style.RESET_ALL}Frame: {frame_count}/{total_frames} | {Fore.CYAN}TT : Pamuda.Yehansith{Style.RESET_ALL}"
            
            # Center the status line too
            columns, _ = shutil.get_terminal_size()
            status_padding = " " * max(0, (columns - 40) // 2)
            sys.stdout.write(status_padding + status_line)
            sys.stdout.flush()
            
            # Small adaptive sleep if we are ahead
            elapsed_now = time.time() - start_play_time
            next_frame_time = (frame_count + 1) / fps
            sleep_time = max(0, next_frame_time - elapsed_now)
            time.sleep(sleep_time)
            
    except KeyboardInterrupt:
        pass
    finally:
        # Restore cursor
        sys.stdout.write("\033[?25h" + Style.RESET_ALL)
        sys.stdout.flush()
        cap.release()
        print("\nPlayback stopped.")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        video_file = sys.argv[1]
        if os.path.exists(video_file):
            play_video_auto(video_file)
        else:
            print(f"File not found: {video_file}")
    else:
        script_name = os.path.basename(sys.argv[0])
        print(f"Usage: py \"{script_name}\" <video_path>")
