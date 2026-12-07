from typing import TypedDict, List, Optional, Dict, Any

class DocumentInfo(TypedDict):
    file_path: str
    raw_text: str
    document_type: str # 'aadhaar', 'pan', 'unknown'
    extracted_data: Dict[str, Any] # keys like 'name', 'dob', 'id_number'

class VerificationState(TypedDict):
    document_images: List[str] # incoming file paths
    documents: List[DocumentInfo] # processed documents
    
    cross_check_status: str # 'pending', 'verified', 'failed'
    cross_check_details: List[str] # explanations
    
    anomaly_flags: List[str]
    
    final_report: Optional[Dict[str, Any]]
    cryptographic_signature: Optional[str]