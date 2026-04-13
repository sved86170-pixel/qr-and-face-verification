import requests
import os
import time

url = "https://github.com/serengil/deepface_models/releases/download/v1.0/facenet_weights.h5"
output_dir = r"C:\Users\vedsi\.deepface\weights"
output_path = os.path.join(output_dir, "facenet_weights.h5")

os.makedirs(output_dir, exist_ok=True)

def download_with_retries(url, path, max_retries=10):
    for attempt in range(max_retries):
        try:
            print(f"Attempt {attempt+1}/{max_retries} to download {url}...")
            # Check if file exists to resume
            headers = {}
            if os.path.exists(path):
                file_size = os.path.getsize(path)
                headers['Range'] = f'bytes={file_size}-'
                print(f"Resuming from {file_size} bytes...")
            else:
                file_size = 0
                
            response = requests.get(url, stream=True, headers=headers, timeout=30)
            
            if response.status_code in [200, 206]:
                mode = 'ab' if response.status_code == 206 else 'wb'
                with open(path, mode) as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)
                print("Download completed successfully!")
                return True
            elif response.status_code == 416: # Range not satisfiable (already downloaded)
                print("File already completely downloaded.")
                return True
            else:
                print(f"Failed with status code: {response.status_code}")
        except Exception as e:
            print(f"Error during download: {e}")
            time.sleep(2)
            
    return False

download_with_retries(url, output_path)
