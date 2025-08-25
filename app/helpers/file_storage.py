import os
import uuid
from pathlib import Path
from typing import Optional
from fastapi import UploadFile, HTTPException
import shutil

try:
    from PIL import Image
    PILLOW_AVAILABLE = True
except ImportError:
    PILLOW_AVAILABLE = False

class FileStorage:
    """
    File storage helper for handling avatar uploads.
    """
    
    def __init__(self, base_dir: str = "uploads") -> None:
        self.base_dir = Path(base_dir)
        self.avatar_dir = self.base_dir / "avatars"
        
        # Tạo thư mục nếu chưa tồn tại
        self.avatar_dir.mkdir(parents=True, exist_ok=True)
    
    def save_avatar(self, file: UploadFile, user_id: int) -> str:
        """
        Save uploaded avatar file.
        
        Args:
            file: UploadFile object
            user_id: User ID for filename
            
        Returns:
            Relative file path
        """
        # Validate file type
        if not file.content_type or not file.content_type.startswith('image/'):
            raise HTTPException(status_code=400, detail="File must be an image")
        
        # Validate file size (max 5MB)
        if file.size and file.size > 5 * 1024 * 1024:
            raise HTTPException(status_code=400, detail="File size too large (max 5MB)")
        
        # Generate unique filename
        file_extension = self._get_file_extension(file.filename)
        filename = f"user_{user_id}_{uuid.uuid4().hex[:8]}{file_extension}"
        file_path = self.avatar_dir / filename
        
        try:
            # Save file
            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
            
            # Resize image if needed
            self._resize_image(file_path, max_size=(300, 300))
            
            # Return relative path from project root
            relative_path = os.path.join("uploads", "avatars", filename)
            return relative_path.replace("\\", "/")  # Use forward slashes for URLs
            
        except Exception as e:
            # Clean up file if error occurred
            if file_path.exists():
                file_path.unlink()
            raise HTTPException(status_code=500, detail=f"Failed to save file: {str(e)}")
    
    def delete_avatar(self, file_path: str) -> bool:
        """
        Delete avatar file.
        
        Args:
            file_path: Relative path to file (e.g., "uploads/avatars/filename.jpg")
            
        Returns:
            True if deleted successfully
        """
        try:
            # Convert relative path to absolute path
            if file_path.startswith("uploads/"):
                # Remove "uploads/" prefix and build full path
                filename = file_path.replace("uploads/avatars/", "")
                full_path = self.avatar_dir / filename
            else:
                # Handle legacy paths
                full_path = Path(file_path)
            
            if full_path.exists() and full_path.is_file():
                # Ensure file is within avatar directory for security
                if str(full_path.resolve()).startswith(str(self.avatar_dir.resolve())):
                    full_path.unlink()
                    return True
            return False
        except Exception:
            return False
    
    def _get_file_extension(self, filename: Optional[str]) -> str:
        """Get file extension from filename."""
        if not filename:
            return ".jpg"
        return Path(filename).suffix.lower() or ".jpg"
    
    def _resize_image(self, file_path: Path, max_size: tuple[int, int]) -> None:
        """
        Resize image to fit within max_size while maintaining aspect ratio.
        
        Args:
            file_path: Path to image file
            max_size: (width, height) tuple
        """
        if not PILLOW_AVAILABLE:
            return
            
        try:
            with Image.open(file_path) as img:
                # Convert to RGB if needed
                if img.mode in ('RGBA', 'P'):
                    img = img.convert('RGB')
                
                # Resize về tối đa max_size pixel, giữ tỷ lệ
                img.thumbnail(max_size, Image.Resampling.LANCZOS)
                img.save(file_path, optimize=True)
                
        except Exception as e:
            # Nếu không resize được thì vẫn giữ file gốc
            print(f"Warning: Could not resize image: {e}")

# Global instance
file_storage = FileStorage()
