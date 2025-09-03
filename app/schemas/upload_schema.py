from pydantic import BaseModel, Field, HttpUrl

class PresignedURLRequest(BaseModel):
    content_type: str = Field(..., description="The content type of the file to be uploaded (e.g., 'image/jpeg').")

class ConfirmAvatarUploadRequest(BaseModel):
    public_url: str = Field(..., description="The public URL of the successfully uploaded file.")

class PresignedURLResponse(BaseModel):
    upload_url: str = Field(..., description="The presigned URL for uploading the file.")
    public_url: str = Field(..., description="The final public URL of the file after upload.")
