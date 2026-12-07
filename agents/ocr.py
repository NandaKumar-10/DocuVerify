import pytesseract
from PIL import Image
import os

def extract_text_from_image(image_path: str) -> str:
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Image not found at {image_path}")

    try:
        img = Image.open(image_path)

        best_text = ""
        best_score = -1

        for psm in [4, 6, 3]:
            config = f'--psm {psm} --oem 3'
            text = pytesseract.image_to_string(img, lang='eng', config=config)
            score = sum(
                1 for line in text.split('\n')
                if line.strip() and any(c.isalpha() for c in line)
            )
            if score > best_score:
                best_score = score
                best_text = text

        return best_text.strip()

    except Exception as e:
        print(f"Error during OCR on {image_path}: {e}")
        return ""
