import os
import uuid
from pathlib import Path
from typing import Optional
from fastapi import UploadFile, HTTPException
import shutil
from app.core.config import settings

try:
    from PIL import Image
    PILLOW_AVAILABLE = True
except ImportError:
    PILLOW_AVAILABLE = False

try:
    import boto3
    from botocore.exceptions import ClientError
    BOTO3_AVAILABLE = True
except ImportError:
    BOTO3_AVAILABLE = False

class FileStorage:
    """
    File storage helper for handling avatar uploads.
    """
    
    def __init__(self, base_dir: str = "uploads") -> None:
        self.base_dir = Path(base_dir)
        self.avatar_dir = self.base_dir / "avatars"
        self.storage_type = settings.STORAGE_TYPE
        self.r2_client = None
        
        # Setup storage client
        if self.storage_type == "cloudflare" and BOTO3_AVAILABLE:
            self._setup_cloudflare_client()
        
        # Tạo thư mục local nếu cần (fallback hoặc local storage)
        if self.storage_type == "local":
            self.avatar_dir.mkdir(parents=True, exist_ok=True)
    
    def _setup_cloudflare_client(self) -> None:
        """Setup Cloudflare R2 client."""
        if not all([settings.R2_ACCOUNT_ID, settings.R2_ACCESS_KEY_ID, 
                   settings.R2_SECRET_ACCESS_KEY, settings.R2_BUCKET_NAME]):
            raise ValueError("Missing Cloudflare R2 configuration")
            
        self.r2_client = boto3.client(
            's3',
            endpoint_url=f'https://{settings.R2_ACCOUNT_ID}.r2.cloudflarestorage.com',
            aws_access_key_id=settings.R2_ACCESS_KEY_ID,
            aws_secret_access_key=settings.R2_SECRET_ACCESS_KEY,
            region_name='auto'
        )
    
    def save_avatar(self, file: UploadFile, user_id: int) -> str:
        """
        Save uploaded avatar file.
        
        Args:
            file: UploadFile object
            user_id: User ID for filename
            
        Returns:
            Avatar URL or relative path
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
        
        if self.storage_type == "cloudflare":
            return self._save_to_cloudflare(file, filename)
        else:
            return self._save_local(file, filename)
    
    def _save_local(self, file: UploadFile, filename: str) -> str:
        """Save file to local storage."""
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
    
    def _save_to_cloudflare(self, file: UploadFile, filename: str) -> str:
        """Save file to Cloudflare R2."""
        try:
            # Reset file pointer
            file.file.seek(0)
            file_content = file.file.read()
            
            # Process image if needed
            if PILLOW_AVAILABLE:
                file_content = self._process_image_bytes(file_content)
            
            # Upload to R2
            key = f"avatars/{filename}"
            self.r2_client.put_object(
                Bucket=settings.R2_BUCKET_NAME,
                Key=key,
                Body=file_content,
                ContentType=file.content_type or 'image/jpeg',
                CacheControl='public, max-age=31536000'  # Cache for 1 year
            )
            
            # Return public URL
            if settings.R2_PUBLIC_URL:
                return f"{settings.R2_PUBLIC_URL}/{key}"
            else:
                return f"https://{settings.R2_BUCKET_NAME}.{settings.R2_ACCOUNT_ID}.r2.dev/{key}"
            
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to upload to cloud: {str(e)}")
    
    def delete_avatar(self, file_path: str) -> bool:
        """
        Delete avatar file.
        
        Args:
            file_path: File path or URL to delete
            
        Returns:
            True if deleted successfully
        """
        if self.storage_type == "cloudflare" and file_path.startswith("http"):
            return self._delete_from_cloudflare(file_path)
        else:
            return self._delete_local(file_path)
    
    def _delete_local(self, file_path: str) -> bool:
        """Delete file from local storage."""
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
    
    def generate_presigned_avatar_upload_url(self, user_id: int, content_type: str) -> dict:
        """
        Generate a presigned URL for uploading an avatar to Cloudflare R2.

        Args:
            user_id: The ID of the user.
            content_type: The content type of the file to be uploaded.

        Returns:
            A dictionary containing the presigned URL and the final public URL.
        """
        if self.storage_type != "cloudflare" or not self.r2_client:
            print(self.storage_type)
            print(self.r2_client)
            raise HTTPException(
                status_code=400,
                detail="Presigned URL is only available for cloudflare storage."
            )

        if not content_type.startswith('image/'):
            raise HTTPException(status_code=400, detail="File must be an image.")

        if not settings.R2_PUBLIC_URL:
            raise ValueError("R2_PUBLIC_URL must be configured for presigned URLs.")

        # Generate a unique filename
        file_extension = self._get_file_extension_from_content_type(content_type)
        filename = f"user_{user_id}_{uuid.uuid4().hex[:8]}{file_extension}"
        key = f"avatars/{filename}"

        try:
            presigned_url = self.r2_client.generate_presigned_url(
                'put_object',
                Params={
                    'Bucket': settings.R2_BUCKET_NAME,
                    'Key': key,
                    'ContentType': content_type,
                },
                ExpiresIn=3600  # URL expires in 1 hour
            )

            public_url = f"{settings.R2_PUBLIC_URL}/{key}"

            return {"upload_url": presigned_url, "public_url": public_url}

        except ClientError as e:
            raise HTTPException(status_code=500, detail=f"Failed to generate presigned URL: {str(e)}")

    def _delete_from_cloudflare(self, file_url: str) -> bool:
        """Delete file from Cloudflare R2."""
        try:
            # Extract key from URL
            # URL format: https://bucket.account.r2.dev/avatars/filename
            if "/avatars/" in file_url:
                key = file_url.split("/avatars/", 1)[1]
                key = f"avatars/{key}"
            else:
                return False
            
            self.r2_client.delete_object(
                Bucket=settings.R2_BUCKET_NAME,
                Key=key
            )
            return True
        except Exception:
            return False
    
    def _get_file_extension(self, filename: Optional[str]) -> str:
        """Get file extension from filename."""
        if not filename:
            return ".jpg"
        return Path(filename).suffix.lower() or ".jpg"

    def _get_file_extension_from_content_type(self, content_type: str) -> str:
        """Get file extension from MIME type."""
        mapping = {
            'image/jpeg': '.jpg',
            'image/png': '.png',
            'image/gif': '.gif',
            'image/webp': '.webp',
        }
        return mapping.get(content_type.lower(), ".jpg")
    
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
    
    def _process_image_bytes(self, image_bytes: bytes, max_size: tuple[int, int] = (300, 300)) -> bytes:
        """
        Process image bytes (resize and optimize).
        
        Args:
            image_bytes: Raw image bytes
            max_size: Maximum dimensions
            
        Returns:
            Processed image bytes
        """
        if not PILLOW_AVAILABLE:
            return image_bytes
            
        try:
            from io import BytesIO
            
            # Open image from bytes
            with Image.open(BytesIO(image_bytes)) as img:
                # Convert to RGB if needed
                if img.mode in ('RGBA', 'P'):
                    img = img.convert('RGB')
                
                # Resize
                img.thumbnail(max_size, Image.Resampling.LANCZOS)
                
                # Save to bytes
                output = BytesIO()
                img.save(output, format='JPEG', optimize=True, quality=85)
                return output.getvalue()
                
        except Exception as e:
            print(f"Warning: Could not process image bytes: {e}")
            return image_bytes

# Global instance
file_storage = FileStorage()


