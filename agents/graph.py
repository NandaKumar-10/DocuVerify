from langgraph.graph import StateGraph, END
from .state import VerificationState, DocumentInfo
from .ocr import extract_text_from_image
from .extractor import extract_information
from crypto_utils import generate_signature
from memory import memory_store

def process_ocr(state: VerificationState):
    images = state.get("document_images", [])
    documents = []
    
    for img_path in images:
        text = extract_text_from_image(img_path)
        documents.append({
            "file_path": img_path,
            "raw_text": text,
            "document_type": "unknown",
            "extracted_data": {}
        })
        
    return {"documents": documents}

def extract_info(state: VerificationState):
    documents = state.get("documents", [])
    updated_documents = []
    
    for doc in documents:
        doc_type, extracted = extract_information(doc["raw_text"])
        updated_doc = doc.copy()
        updated_doc["document_type"] = doc_type
        updated_doc["extracted_data"] = extracted
        updated_documents.append(updated_doc)
        
    return {"documents": updated_documents}

def detect_anomalies(state: VerificationState):
    documents = state.get("documents", [])
    anomalies = list(state.get("anomaly_flags", []))
    
    for doc in documents:
        doc_type = doc["document_type"]
        ext = doc["extracted_data"]
        if doc_type == "aadhaar":
            if "id_number" in ext and len(ext["id_number"]) != 12:
                anomalies.append(f"Aadhaar length anomaly in {doc['file_path']}")
        elif doc_type == "pan":
            if "id_number" in ext and len(ext["id_number"]) != 10:
                anomalies.append(f"PAN length anomaly in {doc['file_path']}")
        elif doc_type == "unknown":
            anomalies.append(f"Could not determine document type for {doc['file_path']}")
            
    return {"anomaly_flags": anomalies}

def cross_verify(state: VerificationState):
    documents = state.get("documents", [])
    status = "verified"
    details = []
    
    if len(documents) > 1:
        names = [d["extracted_data"].get("name") for d in documents if d["extracted_data"].get("name")]
        dobs = [d["extracted_data"].get("dob") for d in documents if d["extracted_data"].get("dob")]
        
        if len(names) > 1 and len(set(names)) > 1:
            status = "failed"
            details.append("Names do not match across documents.")
            
        if len(dobs) > 1 and len(set(dobs)) > 1:
            status = "failed"
            details.append("DOBs do not match across documents.")
            
        if status == "verified":
            details.append("Cross-verification successful.")
    else:
        status = "pending_cross_verification"
        details.append("Only one document provided, cannot cross-verify internally.")

    for doc in documents:
        if doc["document_type"] != "unknown":
            memory_store.store_document(
                doc_type=doc["document_type"],
                extracted_data=doc["extracted_data"],
                text_content=doc["raw_text"]
            )

    return {"cross_check_status": status, "cross_check_details": details}

def generate_report(state: VerificationState):
    report = {
        "documents_processed": len(state.get("documents", [])),
        "results": [
            {
                "file": d["file_path"].split("/")[-1].split("\\")[-1],
                "type": d["document_type"],
                "data": d["extracted_data"]
            } for d in state.get("documents", [])
        ],
        "cross_check": {
            "status": state.get("cross_check_status"),
            "details": state.get("cross_check_details")
        },
        "anomalies": state.get("anomaly_flags", [])
    }
    
    signature = generate_signature(report)
    
    return {"final_report": report, "cryptographic_signature": signature}

builder = StateGraph(VerificationState)

builder.add_node("ocr", process_ocr)
builder.add_node("extract", extract_info)
builder.add_node("anomaly", detect_anomalies)
builder.add_node("verify", cross_verify)
builder.add_node("report", generate_report)

builder.set_entry_point("ocr")
builder.add_edge("ocr", "extract")
builder.add_edge("extract", "anomaly")
builder.add_edge("anomaly", "verify")
builder.add_edge("verify", "report")
builder.add_edge("report", END)

workflow = builder.compile()