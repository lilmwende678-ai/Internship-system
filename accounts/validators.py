from django.core.exceptions import ValidationError

ALLOWED_DOCUMENT_EXTENSIONS = ('.pdf', '.doc', '.docx')
MAX_UPLOAD_SIZE = 5 * 1024 * 1024  # 5 MB


def validate_document(file):
    if file.size > MAX_UPLOAD_SIZE:
        raise ValidationError('File is too large. Maximum size is 5 MB.')
    if not file.name.lower().endswith(ALLOWED_DOCUMENT_EXTENSIONS):
        raise ValidationError('Only PDF, DOC and DOCX files are allowed.')
    