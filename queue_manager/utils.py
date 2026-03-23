import qrcode
from io import BytesIO
import base64
from django.core.files.base import ContentFile


def generate_qr_code(data):
    """
    Generate QR code for provided data
    Returns base64 encoded PNG image
    """
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(data)
    qr.make(fit=True)
    
    img = qr.make_image(fill_color="black", back_color="white")
    
    # Convert to base64 for embedding in HTML
    buffer = BytesIO()
    img.save(buffer, format="PNG")
    img_str = base64.b64encode(buffer.getvalue()).decode()
    
    return f"data:image/png;base64,{img_str}"


def generate_qr_for_patient(patient):
    """
    Generate QR code URL for patient ticket
    Format: ticket_number|queue_number
    """
    qr_data = f"{patient.ticket_number}|{patient.queue_number}|{patient.id}"
    return generate_qr_code(qr_data)
