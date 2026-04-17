"""QR code generator service for creating QR codes

Generates QR codes that link to video URLs for mobile viewing.
"""

import logging
from pathlib import Path
from typing import Optional
import uuid
import qrcode
from qrcode.image.styledpil import StyledPilImage
from qrcode.image.styles.moduledrawers import RoundedModuleDrawer

logger = logging.getLogger(__name__)


class QRServiceError(Exception):
    """Base exception for QR service errors"""

    pass


class QRGenerationError(QRServiceError):
    """Raised when QR code generation fails"""

    pass


class QRService:
    """Service for generating QR codes"""

    def __init__(self):
        self.qr_codes_dir = Path("backend/data/qr_codes")
        self.qr_codes_dir.mkdir(parents=True, exist_ok=True)
        self._default_size = 10
        self._default_border = 2

    def generate_qr_code(
        self,
        data: str,
        filename: Optional[str] = None,
        size: int = 10,
        border: int = 2,
        error_correction: Optional[int] = None,
    ) -> str:
        """Generate a QR code

        Args:
            data: Data to encode in QR code (URL, text, etc.)
            filename: Optional filename (default: auto-generated UUID)
            size: QR code size (default: 10)
            border: Border size (default: 2)
            error_correction: Error correction level (default: MEDIUM)

        Returns:
            Path to generated QR code file

        Raises:
            QRGenerationError: If generation fails
        """
        try:
            # Generate filename if not provided
            if filename is None:
                filename = f"qr_{uuid.uuid4().hex[:8]}.png"

            # Ensure .png extension
            if not filename.endswith(".png"):
                filename += ".png"

            file_path = self.qr_codes_dir / filename

            # Set error correction level
            if error_correction is None:
                error_correction = qrcode.constants.ERROR_CORRECT_M

            # Create QR code
            qr = qrcode.QRCode(
                version=1,
                error_correction=error_correction,
                box_size=size,
                border=border,
            )
            qr.add_data(data)
            qr.make(fit=True)

            # Generate image
            img = qr.make_image(fill_color="black", back_color="white")

            # Save image
            img.save(str(file_path))

            logger.info(f"QR code generated: {file_path}")
            return str(file_path)

        except Exception as e:
            logger.error(f"Failed to generate QR code: {e}")
            raise QRGenerationError(f"QR code generation failed: {e}")

    def generate_styled_qr_code(
        self,
        data: str,
        filename: Optional[str] = None,
        size: int = 10,
        border: int = 2,
        fill_color: str = "black",
        back_color: str = "white",
        rounded: bool = True,
    ) -> str:
        """Generate a styled QR code

        Args:
            data: Data to encode
            filename: Optional filename
            size: QR code size
            border: Border size
            fill_color: Fill color
            back_color: Background color
            rounded: Use rounded modules

        Returns:
            Path to generated QR code file
        """
        try:
            if filename is None:
                filename = f"qr_{uuid.uuid4().hex[:8]}.png"

            if not filename.endswith(".png"):
                filename += ".png"

            file_path = self.qr_codes_dir / filename

            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_M,
                box_size=size,
                border=border,
            )
            qr.add_data(data)
            qr.make(fit=True)

            if rounded:
                img = qr.make_image(
                    image_factory=StyledPilImage,
                    module_drawer=RoundedModuleDrawer(),
                )
            else:
                img = qr.make_image(fill_color=fill_color, back_color=back_color)

            img.save(str(file_path))

            logger.info(f"Styled QR code generated: {file_path}")
            return str(file_path)

        except Exception as e:
            logger.error(f"Failed to generate styled QR code: {e}")
            raise QRGenerationError(f"QR code generation failed: {e}")

    def generate_for_video_url(self, video_url: str) -> str:
        """Generate QR code for video URL

        Args:
            video_url: Video URL to encode

        Returns:
            Path to generated QR code file
        """
        filename = f"video_{uuid.uuid4().hex[:8]}.png"
        return self.generate_qr_code(
            data=video_url,
            filename=filename,
            size=12,
            error_correction=qrcode.constants.ERROR_CORRECT_H,
        )

    def cleanup_old_qr_codes(self, max_age_hours: int = 24) -> int:
        """Clean up old QR code files

        Args:
            max_age_hours: Maximum age in hours

        Returns:
            Number of files deleted
        """
        import time

        deleted_count = 0
        current_time = time.time()
        max_age_seconds = max_age_hours * 3600

        try:
            for file_path in self.qr_codes_dir.glob("*.png"):
                file_age = current_time - file_path.stat().st_mtime
                if file_age > max_age_seconds:
                    file_path.unlink()
                    deleted_count += 1
                    logger.debug(f"Deleted old QR code: {file_path}")

            logger.info(f"Cleaned up {deleted_count} old QR codes")
            return deleted_count

        except Exception as e:
            logger.error(f"Failed to cleanup QR codes: {e}")
            return 0


# Singleton instance
_qr_service: Optional[QRService] = None


def get_qr_service() -> QRService:
    """Get or create QR service singleton"""
    global _qr_service
    if _qr_service is None:
        _qr_service = QRService()
    return _qr_service
