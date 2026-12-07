from fastapi import FastAPI, UploadFile, File, HTTPException
from typing import List
import os
import shutil
from agents.graph import workflow
from agents.ocr import extract_text_from_image
from pydantic import BaseModel

app = FastAPI(title="DocuVerify API", description="Offline Document Verification Agent")

UPLOAD_DIR = "./temp_uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

class VerificationResponse(BaseModel):
    report: dict
    signature: str

@app.post("/verify", response_model=VerificationResponse)
async def verify_documents(files: List[UploadFile] = File(...)):
    if not files:
        raise HTTPException(status_code=400, detail="No files uploaded.")
        
    saved_paths = []
    
    # Save uploaded files temporarily
    for file in files:
        file_path = os.path.join(UPLOAD_DIR, file.filename)
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        saved_paths.append(file_path)
        
    try:
        # Initialize state
        initial_state = {
            "document_images": saved_paths,
            "documents": [],
            "cross_check_status": "pending",
            "cross_check_details": [],
            "anomaly_flags": [],
            "final_report": None,
            "cryptographic_signature": None
        }
        
        # Run graph
        final_state = workflow.invoke(initial_state)
        
        # Cleanup temporary files
        for path in saved_paths:
            if os.path.exists(path):
                os.remove(path)
                
        return VerificationResponse(
            report=final_state.get("final_report", {}),
            signature=final_state.get("cryptographic_signature", "")
        )
        
    except Exception as e:
        # Cleanup on error
        for path in saved_paths:
            if os.path.exists(path):
                os.remove(path)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/debug/ocr")
async def debug_ocr(file: UploadFile = File(...)):
    """
    Debug endpoint: returns the raw OCR text for an uploaded image,
    split into numbered lines. Use this to diagnose name extraction failures.
    """
    file_path = os.path.join(UPLOAD_DIR, file.filename)
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    try:
        raw_text = extract_text_from_image(file_path)
        lines = raw_text.split('\n')
        return {
            "raw_text": raw_text,
            "lines": [{"index": i, "content": ln} for i, ln in enumerate(lines)]
        }
    finally:
        if os.path.exists(file_path):
            os.remove(file_path)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, port=8000)

