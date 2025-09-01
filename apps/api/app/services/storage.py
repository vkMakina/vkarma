"""
Storage service for handling file uploads and management
"""
import asyncio
import logging
from typing import Optional, Dict, Any, Union
from urllib.parse import urljoin
from datetime import datetime, timedelta
from pathlib import Path
import os

import aiofiles
import boto3
from minio import Minio
from minio.error import S3Error
from google.cloud import storage as gcs
from google.oauth2 import service_account

from app.core.config import get_settings
from app.core.exceptions import ExternalServiceError

logger = logging.getLogger(__name__)
settings = get_settings()


class StorageService:
    """Service for file storage operations"""
    
    def __init__(self):
        self.storage_type = self._determine_storage_type()
        
        if self.storage_type == 's3':
            self._init_s3()
        elif self.storage_type == 'gcs':
            self._init_gcs()
        else:
            self._init_minio()
    
    def _determine_storage_type(self) -> str:
        """Determine which storage backend to use"""
        if settings.AWS_ACCESS_KEY_ID and settings.S3_BUCKET_NAME:
            return 's3'
        elif hasattr(settings, 'GCS_BUCKET_NAME') and getattr(settings, 'GCS_BUCKET_NAME', None):
            return 'gcs'
        else:
            return 'minio'
    
    def _init_gcs(self):
        """Initialize Google Cloud Storage client"""
        try:
            # Check for service account credentials
            credentials_path = getattr(settings, 'GCS_CREDENTIALS_PATH', None)
            if credentials_path and os.path.exists(credentials_path):
                credentials = service_account.Credentials.from_service_account_file(credentials_path)
                self.gcs_client = gcs.Client(credentials=credentials)
            else:
                # Use default credentials (environment variables, metadata service, etc.)
                self.gcs_client = gcs.Client()
            
            self.bucket_name = getattr(settings, 'GCS_BUCKET_NAME')
            self.bucket = self.gcs_client.bucket(self.bucket_name)
            
            logger.info("Initialized Google Cloud Storage")
        except Exception as e:
            raise ExternalServiceError("Google Cloud Storage", f"Failed to initialize: {str(e)}")
    
    def _init_s3(self):
        """Initialize AWS S3 client"""
        try:
            self.s3_client = boto3.client(
                's3',
                aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
                aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
                region_name=settings.AWS_REGION
            )
            self.bucket_name = settings.S3_BUCKET_NAME
            logger.info("Initialized AWS S3 storage")
        except Exception as e:
            raise ExternalServiceError("AWS S3", f"Failed to initialize: {str(e)}")
    
    def _init_minio(self):
        """Initialize MinIO client for local development"""
        try:
            self.minio_client = Minio(
                settings.MINIO_ENDPOINT,
                access_key=settings.MINIO_ACCESS_KEY,
                secret_key=settings.MINIO_SECRET_KEY,
                secure=settings.MINIO_SECURE
            )
            self.bucket_name = settings.MINIO_BUCKET_NAME
            
            # Create bucket if it doesn't exist
            if not self.minio_client.bucket_exists(self.bucket_name):
                self.minio_client.make_bucket(self.bucket_name)
                logger.info(f"Created MinIO bucket: {self.bucket_name}")
            
            logger.info("Initialized MinIO storage")
        except Exception as e:
            raise ExternalServiceError("MinIO", f"Failed to initialize: {str(e)}")
    
    async def upload_file(
        self, 
        content: bytes, 
        file_path: str, 
        content_type: str,
        metadata: Optional[Dict[str, str]] = None
    ) -> str:
        """Upload file and return public URL"""
        try:
            if self.storage_type == 's3':
                return await self._upload_to_s3(content, file_path, content_type, metadata)
            elif self.storage_type == 'gcs':
                return await self._upload_to_gcs(content, file_path, content_type, metadata)
            else:
                return await self._upload_to_minio(content, file_path, content_type, metadata)
        except Exception as e:
            logger.error(f"File upload failed: {e}", exc_info=True)
            raise ExternalServiceError("Storage", f"Upload failed: {str(e)}")
    
    async def _upload_to_gcs(
        self, 
        content: bytes, 
        file_path: str, 
        content_type: str,
        metadata: Optional[Dict[str, str]] = None
    ) -> str:
        """Upload file to Google Cloud Storage"""
        try:
            from io import BytesIO
            
            blob = self.bucket.blob(file_path)
            
            # Set metadata
            if metadata:
                blob.metadata = metadata
            
            # Upload file
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                None,
                lambda: blob.upload_from_file(
                    BytesIO(content),
                    content_type=content_type
                )
            )
            
            # Make blob publicly accessible if needed
            if not getattr(settings, 'GCS_PRIVATE_BUCKET', False):
                await loop.run_in_executor(
                    None,
                    lambda: blob.make_public()
                )
            
            # Generate public URL
            if settings.CDN_URL:
                return urljoin(settings.CDN_URL, file_path)
            else:
                return blob.public_url
                
        except Exception as e:
            raise ExternalServiceError("Google Cloud Storage", f"Upload failed: {str(e)}")
    
    async def _upload_to_s3(
        self, 
        content: bytes, 
        file_path: str, 
        content_type: str,
        metadata: Optional[Dict[str, str]] = None
    ) -> str:
        """Upload file to AWS S3"""
        try:
            # Upload to S3
            extra_args = {
                'ContentType': content_type,
                'ACL': 'public-read'
            }
            
            if metadata:
                extra_args['Metadata'] = metadata
            
            # Use asyncio to run the synchronous S3 upload
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                None,
                lambda: self.s3_client.put_object(
                    Bucket=self.bucket_name,
                    Key=file_path,
                    Body=content,
                    **extra_args
                )
            )
            
            # Generate public URL
            if settings.CDN_URL:
                return urljoin(settings.CDN_URL, file_path)
            else:
                return f"https://{self.bucket_name}.s3.{settings.AWS_REGION}.amazonaws.com/{file_path}"
                
        except Exception as e:
            raise ExternalServiceError("AWS S3", f"Upload failed: {str(e)}")
    
    async def _upload_to_minio(
        self, 
        content: bytes, 
        file_path: str, 
        content_type: str,
        metadata: Optional[Dict[str, str]] = None
    ) -> str:
        """Upload file to MinIO"""
        try:
            from io import BytesIO
            
            # Upload to MinIO
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                None,
                lambda: self.minio_client.put_object(
                    bucket_name=self.bucket_name,
                    object_name=file_path,
                    data=BytesIO(content),
                    length=len(content),
                    content_type=content_type,
                    metadata=metadata
                )
            )
            
            # Generate public URL
            if settings.CDN_URL:
                return urljoin(settings.CDN_URL, file_path)
            else:
                protocol = "https" if settings.MINIO_SECURE else "http"
                return f"{protocol}://{settings.MINIO_ENDPOINT}/{self.bucket_name}/{file_path}"
                
        except S3Error as e:
            raise ExternalServiceError("MinIO", f"Upload failed: {str(e)}")
    
    async def delete_file(self, file_path: str) -> bool:
        """Delete file from storage"""
        try:
            if self.storage_type == 's3':
                loop = asyncio.get_event_loop()
                await loop.run_in_executor(
                    None,
                    lambda: self.s3_client.delete_object(
                        Bucket=self.bucket_name,
                        Key=file_path
                    )
                )
            elif self.storage_type == 'gcs':
                blob = self.bucket.blob(file_path)
                loop = asyncio.get_event_loop()
                await loop.run_in_executor(
                    None,
                    lambda: blob.delete()
                )
            else:
                loop = asyncio.get_event_loop()
                await loop.run_in_executor(
                    None,
                    lambda: self.minio_client.remove_object(
                        bucket_name=self.bucket_name,
                        object_name=file_path
                    )
                )
            
            return True
            
        except Exception as e:
            logger.error(f"File deletion failed: {e}", exc_info=True)
            raise ExternalServiceError("Storage", f"Deletion failed: {str(e)}")
    
    async def get_file_url(self, file_path: str, expires_in: int = 3600) -> str:
        """Get pre-signed URL for file access"""
        try:
            if self.storage_type == 's3':
                loop = asyncio.get_event_loop()
                url = await loop.run_in_executor(
                    None,
                    lambda: self.s3_client.generate_presigned_url(
                        'get_object',
                        Params={'Bucket': self.bucket_name, 'Key': file_path},
                        ExpiresIn=expires_in
                    )
                )
                return url
            elif self.storage_type == 'gcs':
                blob = self.bucket.blob(file_path)
                expiration = datetime.utcnow() + timedelta(seconds=expires_in)
                loop = asyncio.get_event_loop()
                url = await loop.run_in_executor(
                    None,
                    lambda: blob.generate_signed_url(expiration=expiration)
                )
                return url
            else:
                from datetime import timedelta
                loop = asyncio.get_event_loop()
                url = await loop.run_in_executor(
                    None,
                    lambda: self.minio_client.presigned_get_object(
                        bucket_name=self.bucket_name,
                        object_name=file_path,
                        expires=timedelta(seconds=expires_in)
                    )
                )
                return url
                
        except Exception as e:
            logger.error(f"Failed to generate file URL: {e}", exc_info=True)
            raise ExternalServiceError("Storage", f"URL generation failed: {str(e)}")
    
    async def file_exists(self, file_path: str) -> bool:
        """Check if file exists in storage"""
        try:
            if self.use_s3:
                loop = asyncio.get_event_loop()
                try:
                    await loop.run_in_executor(
                        None,
                        lambda: self.s3_client.head_object(
                            Bucket=self.bucket_name,
                            Key=file_path
                        )
                    )
                    return True
                except self.s3_client.exceptions.NoSuchKey:
                    return False
            else:
                loop = asyncio.get_event_loop()
                try:
                    await loop.run_in_executor(
                        None,
                        lambda: self.minio_client.stat_object(
                            bucket_name=self.bucket_name,
                            object_name=file_path
                        )
                    )
                    return True
                except S3Error as e:
                    if e.code == 'NoSuchKey':
                        return False
                    raise
                    
        except Exception as e:
            logger.error(f"Failed to check file existence: {e}", exc_info=True)
            return False
    
    async def get_file_metadata(self, file_path: str) -> Optional[Dict[str, Any]]:
        """Get file metadata"""
        try:
            if self.use_s3:
                loop = asyncio.get_event_loop()
                response = await loop.run_in_executor(
                    None,
                    lambda: self.s3_client.head_object(
                        Bucket=self.bucket_name,
                        Key=file_path
                    )
                )
                return {
                    'content_type': response.get('ContentType'),
                    'content_length': response.get('ContentLength'),
                    'last_modified': response.get('LastModified'),
                    'etag': response.get('ETag'),
                    'metadata': response.get('Metadata', {})
                }
            else:
                loop = asyncio.get_event_loop()
                stat = await loop.run_in_executor(
                    None,
                    lambda: self.minio_client.stat_object(
                        bucket_name=self.bucket_name,
                        object_name=file_path
                    )
                )
                return {
                    'content_type': stat.content_type,
                    'content_length': stat.size,
                    'last_modified': stat.last_modified,
                    'etag': stat.etag,
                    'metadata': stat.metadata or {}
                }
                
        except Exception as e:
            logger.error(f"Failed to get file metadata: {e}", exc_info=True)
            return None